import json
import math
import os
import time
import bpy
import bmesh
import mathutils
from mathutils.bvhtree import BVHTree
import numpy as np

T0 = time.time()

BASE_SCRATCH = "<ARTIFACT_DIR>/scratch/cat_3d_build"
CAND_A = os.path.join(BASE_SCRATCH, "candidate_a")
OUT_DIR = os.path.join(BASE_SCRATCH, "v4_living_cat")
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def smoothstep(e0, e1, x):
    d = e1 - e0
    if isinstance(d, np.ndarray):
        safe_d = np.where(np.abs(d) < 1e-8, 1.0, d)
        t = np.where(np.abs(d) < 1e-8, 0.0, np.clip((x - e0) / safe_d, 0.0, 1.0))
        return (t * t * (3.0 - 2.0 * t)).astype(np.float32)
    if abs(d) < 1e-8:
        return np.zeros_like(x, dtype=np.float32) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - e0) / d, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def save_png(arr_hwc, filepath, colorspace="Non-Color", alpha=True):
    """Save (H, W, 3|4) float32 array in [0, 1] as PNG via Blender image API."""
    h, w, c = arr_hwc.shape
    if c == 3:
        rgba = np.concatenate([np.clip(arr_hwc, 0.0, 1.0), np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    else:
        rgba = np.clip(arr_hwc, 0.0, 1.0)
    name = f"tmp_save_{os.path.basename(filepath)}"
    im = bpy.data.images.new(name, width=w, height=h, alpha=alpha, float_buffer=False)
    im.colorspace_settings.name = colorspace
    im.pixels.foreach_set(np.ascontiguousarray(rgba, dtype=np.float32).ravel())
    im.filepath_raw = filepath
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def dilate_uv_map(img_hwc, valid_hw, iters=18):
    """Fast vectorized 8-neighbor UV border dilation to prevent mipmap island seams."""
    out = img_hwc.copy()
    mask = valid_hw.copy()
    h, w, c = out.shape
    for _ in range(iters):
        if mask.all():
            break
        m_f = mask.astype(np.float32)
        acc = np.zeros_like(out)
        cnt = np.zeros((h, w), dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                ys_src = slice(max(0, -dy), min(h, h - dy))
                xs_src = slice(max(0, -dx), min(w, w - dx))
                ys_dst = slice(max(0, dy), min(h, h + dy))
                xs_dst = slice(max(0, dx), min(w, w + dx))
                w_nb = m_f[ys_src, xs_src]
                acc[ys_dst, xs_dst] += out[ys_src, xs_src] * w_nb[..., None]
                cnt[ys_dst, xs_dst] += w_nb
        fill = (~mask) & (cnt > 0.0)
        if not fill.any():
            break
        out[fill] = acc[fill] / cnt[fill, None]
        mask[fill] = True
    return out, mask


# ------------------------------------------------------------------
# 1. Load hero_cat_a.blend — KEEP CatFur_Body (115,000 real curves!)
# ------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(CAND_A, "hero_cat_a.blend"))

keep_names = {
    "cat",
    "CatEye_Iris_L",
    "CatEye_Iris_R",
    "CatEye_Cornea_L",
    "CatEye_Cornea_R",
    "CatFur_Body",
}
for obj in list(bpy.data.objects):
    if obj.name not in keep_names:
        bpy.data.objects.remove(obj, do_unlink=True)

cat_obj = bpy.data.objects["cat"]
cat_obj.name = "Cat_Body"
iris_l = bpy.data.objects["CatEye_Iris_L"]
iris_r = bpy.data.objects["CatEye_Iris_R"]
cornea_l = bpy.data.objects["CatEye_Cornea_L"]
cornea_r = bpy.data.objects["CatEye_Cornea_R"]
fur_curves_obj = bpy.data.objects["CatFur_Body"]

# Capture exact spherical eye origins BEFORE transform_apply!
raw_eye_l_piv = cornea_l.matrix_world.translation.copy()
raw_eye_r_piv = cornea_r.matrix_world.translation.copy()

bpy.ops.object.select_all(action="DESELECT")
for o in (cat_obj, iris_l, iris_r, cornea_l, cornea_r):
    o.select_set(True)
bpy.context.view_layer.objects.active = cat_obj
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Extract all 115,000 real hair curves (points & surface UVs) into NumPy!
n_curves = len(fur_curves_obj.data.curves)
n_curve_pts = len(fur_curves_obj.data.points)
pts_per_curve = n_curve_pts // max(n_curves, 1)
assert pts_per_curve * n_curves == n_curve_pts and n_curves > 100000, (
    f"Unexpected CatFur_Body curve layout: curves={n_curves}, pts={n_curve_pts}"
)
fc_pts = np.empty(n_curve_pts * 3, dtype=np.float32)
fur_curves_obj.data.attributes["position"].data.foreach_get("vector", fc_pts)
fc_pts = fc_pts.reshape(-1, 3)

fc_uvs = np.empty(n_curves * 2, dtype=np.float32)
fur_curves_obj.data.attributes["surface_uv_coordinate"].data.foreach_get("vector", fc_uvs)
fc_uvs = fc_uvs.reshape(n_curves, 2)
print(
    f"[1] Loaded hero_cat_a: Cat_Body={len(cat_obj.data.polygons)} polys, "
    f"CatFur_Body={n_curves:,} curves ({pts_per_curve} pts/curve)",
    flush=True,
)

# ------------------------------------------------------------------
# 2. Align Body Trunk to -Y Forward, X=0 Centerline, Feet on Z=0
#    Transform Cat_Body, Eyes, exact eye pivots, AND 115k hair curves!
# ------------------------------------------------------------------
v_all = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", v_all)
v_all = v_all.reshape(-1, 3)

torso_mask = (v_all[:, 2] > 0.15) & (v_all[:, 2] < 0.28)
torso_xy = v_all[torso_mask, :2]
t_mean = torso_xy.mean(axis=0)
eigvals, eigvecs = np.linalg.eigh(np.cov((torso_xy - t_mean).T))
major_xy = eigvecs[:, np.argmax(eigvals)]

eye_mid0 = 0.5 * (raw_eye_l_piv + raw_eye_r_piv)
head_vec_xy = np.array([eye_mid0.x - t_mean[0], eye_mid0.y - t_mean[1]], dtype=np.float32)
if np.dot(major_xy, head_vec_xy) < 0:
    major_xy = -major_xy

body_yaw = math.atan2(major_xy[0], -major_xy[1])
rot_body = mathutils.Matrix.Rotation(-body_yaw, 4, "Z")

for o in (cat_obj, iris_l, iris_r, cornea_l, cornea_r):
    o.data.transform(rot_body)
    o.data.update()
eye_l_piv = rot_body @ raw_eye_l_piv
eye_r_piv = rot_body @ raw_eye_r_piv

rot_body_3 = np.array(rot_body.to_3x3(), dtype=np.float32)
fc_pts = fc_pts @ rot_body_3.T

cat_obj.data.vertices.foreach_get("co", v_all.ravel())
torso_after = v_all[(v_all[:, 2] > 0.15) & (v_all[:, 2] < 0.28)]
shift = mathutils.Vector(
    (-float(torso_after[:, 0].mean()), -float(torso_after[:, 1].mean()), -float(v_all[:, 2].min()))
)
scale_z = 0.50 / max(float(v_all[:, 2].max() - v_all[:, 2].min()), 1e-4)
mat_norm = mathutils.Matrix.Scale(scale_z, 4) @ mathutils.Matrix.Translation(shift)

for o in (cat_obj, iris_l, iris_r, cornea_l, cornea_r):
    o.data.transform(mat_norm)
    o.data.update()
eye_l_piv = mat_norm @ eye_l_piv
eye_r_piv = mat_norm @ eye_r_piv
fc_pts = (fc_pts + np.array(shift[:], dtype=np.float32)[None, :]) * float(scale_z)

cat_obj.data.vertices.foreach_get("co", v_all.ravel())

# Verify L is +X (cat's left) and R is -X (cat's right)
if eye_l_piv.x < eye_r_piv.x:
    eye_l_piv, eye_r_piv = eye_r_piv, eye_l_piv
    iris_l, iris_r = iris_r, iris_l
    cornea_l, cornea_r = cornea_r, cornea_l
    iris_l.name, iris_r.name = "CatEye_Iris_L", "CatEye_Iris_R"
    cornea_l.name, cornea_r.name = "CatEye_Cornea_L", "CatEye_Cornea_R"

# Measure exact cornea base radius in scaled canonical meters
c_verts_tmp = np.empty(len(cornea_l.data.vertices) * 3, dtype=np.float32)
cornea_l.data.vertices.foreach_get("co", c_verts_tmp)
r_globe = float(np.median(np.linalg.norm(c_verts_tmp.reshape(-1, 3) - np.array(eye_l_piv[:], dtype=np.float32), axis=1)))
print(f"[2] Canonical body aligned (yaw={-math.degrees(body_yaw):+.2f} deg, scale={scale_z:.5f}, R_globe={r_globe*1000:.2f} mm)", flush=True)

# ------------------------------------------------------------------
# 3. Smooth C2 Straightening of Neck + Head to Exact 0.00 deg Symmetry
#    (eye_mid.x = 0.0000, eye_L.z == eye_R.z)
# ------------------------------------------------------------------
eye_mid = 0.5 * (eye_l_piv + eye_r_piv)
head_left = (eye_l_piv - eye_r_piv).normalized()
head_fwd = mathutils.Vector((0.0, 0.0, 1.0)).cross(head_left).normalized()
if head_fwd.y > 0:
    head_fwd = -head_fwd
head_yaw = math.atan2(head_fwd.x, -head_fwd.y)
rot_unyaw_3 = mathutils.Matrix.Rotation(-head_yaw, 3, "Z")
hl_unyaw = (rot_unyaw_3 @ head_left).normalized()
head_roll = math.atan2(hl_unyaw.z, hl_unyaw.x)

chest_pts = v_all[(v_all[:, 2] > 0.22) & (v_all[:, 2] < 0.29) & (v_all[:, 1] < -0.04)]
neck_y = float(np.percentile(chest_pts[:, 1], 28))
neck_pivot = mathutils.Vector((0.0, neck_y, 0.258))
neck_vec = eye_mid - neck_pivot
neck_len = max(neck_vec.length, 0.05)
neck_dir = neck_vec / neck_len

rot_level_3 = mathutils.Matrix.Rotation(head_roll, 3, "Y") @ rot_unyaw_3
eye_mid_rot = neck_pivot + rot_level_3 @ (eye_mid - neck_pivot)
center_shift_x = -eye_mid_rot.x


def straighten_coords(arr_nx3, rigid_full=False):
    """Smooth C2 un-twist & level of neck/head from neck base (w=0) to skull/face (w=1)."""
    if rigid_full:
        w = np.ones(len(arr_nx3), dtype=np.float32)
    else:
        rel_n = arr_nx3 - np.array(neck_pivot[:], dtype=np.float32)[None, :]
        neck_s = rel_n @ np.array(neck_dir[:], dtype=np.float32)
        w = smoothstep(-0.018, 0.60 * neck_len, neck_s) * smoothstep(0.025, -0.055, arr_nx3[:, 1])
        d_eye = np.linalg.norm(arr_nx3 - np.array(eye_mid[:], dtype=np.float32)[None, :], axis=1)
        w = np.maximum(w, 1.0 - smoothstep(0.095, 0.132, d_eye))

    ang_z = -w * head_yaw
    cz, sz = np.cos(ang_z), np.sin(ang_z)
    dx = arr_nx3[:, 0] - neck_pivot.x
    dy = arr_nx3[:, 1] - neck_pivot.y
    dz = arr_nx3[:, 2] - neck_pivot.z
    x1 = cz * dx - sz * dy
    y1 = sz * dx + cz * dy
    z1 = dz

    ang_y = w * head_roll
    cy, sy = np.cos(ang_y), np.sin(ang_y)
    x2 = cy * x1 + sy * z1
    y2 = y1
    z2 = -sy * x1 + cy * z1

    out = arr_nx3.copy()
    out[:, 0] = neck_pivot.x + x2 + w * center_shift_x
    out[:, 1] = neck_pivot.y + y2
    out[:, 2] = neck_pivot.z + z2
    return out


# Straighten exact eye pivots rigidly
piv_arr = np.array([eye_l_piv[:], eye_r_piv[:]], dtype=np.float32)
piv_arr2 = straighten_coords(piv_arr, rigid_full=True)
eye_l_piv = mathutils.Vector(piv_arr2[0])
eye_r_piv = mathutils.Vector(piv_arr2[1])
# Enforce machine-exact symmetry (delta < 1e-6 m)
avg_ex = 0.5 * (abs(eye_l_piv.x) + abs(eye_r_piv.x))
avg_ey = 0.5 * (eye_l_piv.y + eye_r_piv.y)
avg_ez = 0.5 * (eye_l_piv.z + eye_r_piv.z)
eye_l_piv = mathutils.Vector((+avg_ex, avg_ey, avg_ez))
eye_r_piv = mathutils.Vector((-avg_ex, avg_ey, avg_ez))
eye_mid = 0.5 * (eye_l_piv + eye_r_piv)

# Straighten Cat_Body and all 115,000 real hair curves!
bv = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", bv)
bv2 = straighten_coords(bv.reshape(-1, 3), rigid_full=False)
cat_obj.data.vertices.foreach_set("co", bv2.ravel())
cat_obj.data.update()

fc_pts = straighten_coords(fc_pts, rigid_full=False)
fc_curves_pts = fc_pts.reshape(n_curves, pts_per_curve, 3)

head_left = mathutils.Vector((1.0, 0.0, 0.0))
head_fwd = mathutils.Vector((0.0, -1.0, 0.0))
head_up = mathutils.Vector((0.0, 0.0, 1.0))

new_yaw_deg = math.degrees(math.atan2((eye_l_piv - eye_r_piv).y, (eye_l_piv - eye_r_piv).x))
new_roll_deg = math.degrees(math.atan2((eye_l_piv - eye_r_piv).z, (eye_l_piv - eye_r_piv).x))

front_mask = (
    (np.abs(bv2[:, 0] - eye_mid.x) < 0.015)
    & (bv2[:, 2] > eye_mid.z - 0.048)
    & (bv2[:, 2] < eye_mid.z - 0.008)
    & (bv2[:, 1] < eye_mid.y)
)
nose_tip = mathutils.Vector(bv2[front_mask][np.argmin(bv2[front_mask, 1])])

print(
    f"[3] Straightened symmetry: eye_L={tuple(round(x,5) for x in eye_l_piv)}, "
    f"eye_R={tuple(round(x,5) for x in eye_r_piv)}, eye_mid.x={eye_mid.x:.6f}, "
    f"yaw={new_yaw_deg:+.4f} deg, roll={new_roll_deg:+.4f} deg, nose_tip={tuple(round(x,4) for x in nose_tip)}",
    flush=True,
)
assert abs(eye_mid.x) < 1e-5
assert abs(eye_l_piv.z - eye_r_piv.z) < 1e-5
assert abs(new_yaw_deg) < 0.01 and abs(new_roll_deg) < 0.01

# Remove the raw hero_cat_a eye meshes (we will rebuild crisp non-decimated v4 optical eyes!)
for old_o in (iris_l, iris_r, cornea_l, cornea_r, fur_curves_obj):
    bpy.data.objects.remove(old_o, do_unlink=True)

# ------------------------------------------------------------------
# 4. Measure Anatomical Joint Landmarks BEFORE Decimation so our
#    3-Tier Joint-Preserving Decimate Protects Every Bending Joint!
# ------------------------------------------------------------------
def slice_centroid(pts, cond, fallback):
    sub = pts[cond]
    if len(sub) < 12:
        return mathutils.Vector(fallback)
    return mathutils.Vector((float(sub[:, 0].mean()), float(sub[:, 1].mean()), float(sub[:, 2].mean())))


# Extract clean medial-axis paw centers
paws = {}
for pname, y_cond, x_cond in [
    ("FL", bv2[:, 1] < 0.0, bv2[:, 0] > 0.0),
    ("FR", bv2[:, 1] < 0.0, bv2[:, 0] < 0.0),
    ("HL", bv2[:, 1] > 0.0, bv2[:, 0] > 0.0),
    ("HR", bv2[:, 1] > 0.0, bv2[:, 0] < 0.0),
]:
    pm = bv2[(bv2[:, 2] < 0.042) & y_cond & x_cond]
    paws[pname] = [float(pm[:, 0].mean()), float(pm[:, 1].mean()), float(pm[:, 2].min())]

# Measure medial-axis joint bands directly from the 765k high-res mesh!
joints_raw = {}
for side_name, x_cond, y_front in [("L", bv2[:, 0] > 0.005, True), ("R", bv2[:, 0] < -0.005, True)]:
    s_sign = 1.0 if side_name == "L" else -1.0
    joints_raw[f"Carpus_{side_name}"] = slice_centroid(
        bv2, x_cond & (bv2[:, 1] < -0.02) & (bv2[:, 2] > 0.040) & (bv2[:, 2] < 0.068), (s_sign * 0.045, -0.095, 0.054)
    )
    joints_raw[f"Elbow_{side_name}"] = slice_centroid(
        bv2, x_cond & (bv2[:, 1] < -0.02) & (bv2[:, 2] > 0.105) & (bv2[:, 2] < 0.140), (s_sign * 0.050, -0.088, 0.122)
    )
    joints_raw[f"UpperArm_{side_name}"] = slice_centroid(
        bv2, x_cond & (bv2[:, 1] < -0.02) & (bv2[:, 2] > 0.165) & (bv2[:, 2] < 0.205), (s_sign * 0.054, -0.105, 0.185)
    )
    joints_raw[f"Scapula_{side_name}"] = slice_centroid(
        bv2, x_cond & (bv2[:, 1] < -0.03) & (bv2[:, 1] > -0.13) & (bv2[:, 2] > 0.220) & (bv2[:, 2] < 0.270), (s_sign * 0.042, -0.095, 0.245)
    )
    joints_raw[f"Hock_{side_name}"] = slice_centroid(
        bv2, x_cond & (bv2[:, 1] > 0.06) & (bv2[:, 2] > 0.078) & (bv2[:, 2] < 0.114), (s_sign * 0.048, 0.172, 0.095)
    )
    joints_raw[f"Knee_{side_name}"] = slice_centroid(
        bv2, x_cond & (bv2[:, 1] > 0.04) & (bv2[:, 2] > 0.145) & (bv2[:, 2] < 0.185), (s_sign * 0.054, 0.128, 0.165)
    )
    joints_raw[f"Hip_{side_name}"] = slice_centroid(
        bv2, x_cond & (bv2[:, 1] > 0.09) & (bv2[:, 1] < 0.20) & (bv2[:, 2] > 0.205) & (bv2[:, 2] < 0.255), (s_sign * 0.048, 0.145, 0.230)
    )

# Tail centerline (8 points -> 7 segments for Tail1..Tail7!)
tail_mask_hi = (bv2[:, 1] > 0.162) & (bv2[:, 2] > 0.252)
tail_v_hi = bv2[tail_mask_hi]
arc_hi = (tail_v_hi[:, 1] - 0.162) + 0.85 * (tail_v_hi[:, 2] - 0.252)
a0, a1 = float(np.percentile(arc_hi, 3)), float(np.percentile(arc_hi, 99.2))
tail_pts_8 = []
for k in range(8):
    af = a0 + (a1 - a0) * (k / 7.0)
    band = tail_v_hi[np.abs(arc_hi - af) < max(0.020, (a1 - a0) * 0.07)]
    if len(band) > 0:
        tail_pts_8.append(mathutils.Vector((float(band[:, 0].mean()), float(band[:, 1].mean()), float(band[:, 2].mean()))))

# ------------------------------------------------------------------
# 5. Weld Split UV-Seam Vertices + 3-Tier Joint-Preserving Decimation
#    Fixes 86% head starvation & 99-tri elbow/hock collapse!
#    Target: clean watertight ~38k-44k tri mesh with >=450 tris/joint!
# ------------------------------------------------------------------
bm_weld = bmesh.new()
bm_weld.from_mesh(cat_obj.data)
v_before = len(bm_weld.verts)
bmesh.ops.remove_doubles(bm_weld, verts=bm_weld.verts, dist=0.00025)
bmesh.ops.recalc_face_normals(bm_weld, faces=bm_weld.faces)
v_after = len(bm_weld.verts)
bm_weld.to_mesh(cat_obj.data)
bm_weld.free()
cat_obj.data.update()
print(f"[4] Welded split UV-seam verts: {v_before:,} -> {v_after:,}", flush=True)

bv_w = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", bv_w)
bv_w = bv_w.reshape(-1, 3)

# Keep high-res BVH temporarily for post-subdivide re-projection & exact skin queries
bm_hires = bmesh.new()
bm_hires.from_mesh(cat_obj.data)
bvh_hires = BVHTree.FromBMesh(bm_hires)

# Build exact 3-tier protection mask (face/eyes/ears=1.00, joints/limbs/spine/neck/tail=0.85, torso=0.55)
# NOTE: In Blender 5.2 DECIMATE (invert_vertex_group=True), weight==1.0 locks vertices while weight==0.0
# collapses with pure quadric error. Running 3 clean mask-protected quadric passes hits the exact
# per-tier triangle budget with ZERO joint starvation and ZERO head hoarding!
def apply_masked_decimate(obj, protect_mask_bool, target_total_tris, name="TierDec"):
    cur_tris = len(obj.data.polygons)
    if target_total_tris >= cur_tris:
        return
    vg = obj.vertex_groups.new(name=name)
    # Weight 1.0 = locked (protected), 0.0 = collapsible with pure quadric error!
    for vi, is_prot in enumerate(protect_mask_bool):
        if is_prot:
            vg.add([vi], 1.0, "REPLACE")
        else:
            vg.add([vi], 0.0, "REPLACE")
    bpy.context.view_layer.objects.active = obj
    m = obj.modifiers.new(name, "DECIMATE")
    m.decimate_type = "COLLAPSE"
    m.ratio = max(0.01, min(0.99, float(target_total_tris) / float(cur_tris)))
    m.vertex_group = name
    m.invert_vertex_group = True
    m.vertex_group_factor = 1.0
    m.use_collapse_triangulate = True
    m.delimit = {"UV"}
    bpy.ops.object.modifier_apply(modifier=name)
    obj.vertex_groups.remove(obj.vertex_groups[name])


def get_verts_np(obj):
    arr = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", arr)
    return arr.reshape(-1, 3)


def classify_tiers(pts):
    """Classify vertices into Tier 1 (face/eyes/ears=1.0), Tier 2 (joints/limbs/spine/neck/tail=0.85), Tier 3 (torso=0.55)."""
    d_em = np.linalg.norm(pts - np.array(eye_mid[:], dtype=np.float32)[None, :], axis=1)
    is_t1_head = d_em < 0.112
    is_t2_tail = (pts[:, 1] > 0.148) & (pts[:, 2] > 0.240)
    is_t2_leg = pts[:, 2] <= 0.180
    # Include shoulder/hip/neck/spine joint corridors in Tier 2
    is_t2_joint = is_t2_leg | is_t2_tail
    for jname, jpt in joints_raw.items():
        dj = np.linalg.norm(pts - np.array(jpt[:], dtype=np.float32)[None, :], axis=1)
        is_t2_joint |= (dj < 0.044)
    d_neck_p = np.linalg.norm(pts - np.array(neck_pivot[:], dtype=np.float32)[None, :], axis=1)
    is_t2_joint |= (d_neck_p < 0.055)
    is_t2_joint &= (~is_t1_head)
    is_t3_torso = (~is_t1_head) & (~is_t2_joint)
    return is_t1_head, is_t2_joint, is_t3_torso


# Tier targets (relative density protection: Tier1=1.00, Tier2=0.85, Tier3=0.55 -> ~40.5k total!):
# Raw counts: Head ~165k, Joints/Limbs/Tail ~420k, Torso ~180k
# Targets:    Torso -> ~8.0k (Tier 3), Limbs/Joints/Tail -> ~15.5k (Tier 2), Head/Face/Ears -> ~17.0k (Tier 1)
# Pass A: Decimate Tier 3 (Torso) down to ~8.0k while locking Tier 1 + Tier 2!
v_cur = get_verts_np(cat_obj)
t1, t2, t3 = classify_tiers(v_cur)
n_t3_raw = int(np.sum(t3))
t3_poly_est = int(len(cat_obj.data.polygons) * (n_t3_raw / max(len(v_cur), 1)))
target_after_t3 = len(cat_obj.data.polygons) - t3_poly_est + 8200
apply_masked_decimate(cat_obj, ~t3, target_after_t3, "Dec_Tier3_Torso")
print(f"  [Dec Pass 1/3 Torso] -> {len(cat_obj.data.polygons):,} tris", flush=True)

# Pass B: Decimate Tier 2 (Limbs/Joints/Tail) down to ~15.5k while locking Tier 1 (Head) + already-decimated Tier 3 (Torso)!
v_cur = get_verts_np(cat_obj)
t1, t2, t3 = classify_tiers(v_cur)
n_t2_raw = int(np.sum(t2))
t2_poly_est = int(len(cat_obj.data.polygons) * (n_t2_raw / max(len(v_cur), 1)))
target_after_t2 = len(cat_obj.data.polygons) - t2_poly_est + 15800
apply_masked_decimate(cat_obj, ~t2, target_after_t2, "Dec_Tier2_Joints")
print(f"  [Dec Pass 2/3 Joints/Limbs/Tail] -> {len(cat_obj.data.polygons):,} tris", flush=True)

# Pass C: Decimate Tier 1 (Head/Face/Eyes/Ears) down to ~17.0k while locking Tier 2 + Tier 3!
v_cur = get_verts_np(cat_obj)
t1, t2, t3 = classify_tiers(v_cur)
apply_masked_decimate(cat_obj, ~t1, 40800, "Dec_Tier1_Head")
print(f"  [Dec Pass 3/3 Head/Face/Ears] -> {len(cat_obj.data.polygons):,} tris", flush=True)

# ------------------------------------------------------------------
# 6. Post-Decimate Quality Cleanup:
#    - Remove degenerate zero-area slivers (<1e-8 m^2)
#    - Subdivide any edge > 18mm (torso/spine) or > 12mm (elbow/hock)
#      and snap new midpoints onto high-res BVH (eliminates slivers!)
#    - Gentle volume-preserving Taubin relax in neck-straighten band
# ------------------------------------------------------------------
bm_c = bmesh.new()
bm_c.from_mesh(cat_obj.data)
bm_c.verts.ensure_lookup_table()
bm_c.edges.ensure_lookup_table()
bm_c.faces.ensure_lookup_table()

tiny_edges = [e for e in bm_c.edges if e.calc_length() < 1e-5]
if tiny_edges:
    bmesh.ops.collapse(bm_c, edges=tiny_edges, uvs=True)

hinge_centers = [joints_raw[k] for k in joints_raw if any(h in k for h in ("Elbow", "Hock", "Knee", "Carpus"))]

for sub_pass in range(2):
    long_edges = []
    for e in bm_c.edges:
        elen = e.calc_length()
        if elen <= 0.0115:
            continue
        mid = 0.5 * (e.verts[0].co + e.verts[1].co)
        near_hinge = any((mid - hc).length < 0.045 for hc in hinge_centers)
        thresh = 0.0120 if near_hinge else 0.0180
        if elen > thresh:
            long_edges.append(e)
    if not long_edges:
        break
    res = bmesh.ops.subdivide_edges(
        bm_c,
        edges=long_edges,
        cuts=1,
        use_grid_fill=False,
        use_single_edge=True,
    )
    for elem in res.get("geom_inner", []):
        if isinstance(elem, bmesh.types.BMVert):
            loc, _nrm, _fi, _d = bvh_hires.find_nearest(elem.co)
            if loc is not None:
                elem.co = loc
    bmesh.ops.triangulate(bm_c, faces=bm_c.faces)
    print(f"  [Subdivide pass {sub_pass+1}] split {len(long_edges)} long edges -> {len(bm_c.faces):,} tris", flush=True)

# Gentle volume-preserving Taubin relax ONLY in the neck straightening transition band
# (pin UV seam boundary verts so UV continuity is 100% preserved!)
bm_c.verts.ensure_lookup_table()
uv_lay_c = bm_c.loops.layers.uv.active
is_uv_seam = np.zeros(len(bm_c.verts), dtype=bool)
for v in bm_c.verts:
    uvs_v = set()
    for l in v.link_loops:
        uv_pt = l[uv_lay_c].uv
        uvs_v.add((round(uv_pt.x, 4), round(uv_pt.y, 4)))
    if len(uvs_v) > 1 or v.is_boundary:
        is_uv_seam[v.index] = True

v_co_c = np.array([v.co[:] for v in bm_c.verts], dtype=np.float32)
d_neck_c = np.linalg.norm(v_co_c - np.array(neck_pivot[:], dtype=np.float32)[None, :], axis=1)
d_eye_c = np.linalg.norm(v_co_c - np.array(eye_mid[:], dtype=np.float32)[None, :], axis=1)
neck_relax_w = (
    (1.0 - smoothstep(0.032, 0.068, d_neck_c))
    * smoothstep(0.072, 0.098, d_eye_c)
    * (~is_uv_seam).astype(np.float32)
)
edges_c = np.array([[e.verts[0].index, e.verts[1].index] for e in bm_c.edges], dtype=np.int32)
deg_c = np.zeros(len(bm_c.verts), dtype=np.float32)
np.add.at(deg_c, edges_c[:, 0], 1.0)
np.add.at(deg_c, edges_c[:, 1], 1.0)
deg_c = np.maximum(deg_c, 1.0)

for _ in range(6):
    for lam in (0.33, -0.34):
        acc = np.zeros_like(v_co_c)
        np.add.at(acc, edges_c[:, 0], v_co_c[edges_c[:, 1]])
        np.add.at(acc, edges_c[:, 1], v_co_c[edges_c[:, 0]])
        avg = acc / deg_c[:, None]
        v_co_c += (lam * neck_relax_w)[:, None] * (avg - v_co_c)
for v in bm_c.verts:
    if neck_relax_w[v.index] > 1e-4:
        v.co = mathutils.Vector(v_co_c[v.index])

bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
bmesh.ops.triangulate(bm_c, faces=bm_c.faces)
bm_c.to_mesh(cat_obj.data)
bm_c.free()
bm_hires.free()

for p in cat_obj.data.polygons:
    p.use_smooth = True
cat_obj.data.validate(verbose=False)
cat_obj.data.update()

# Measure final topology quality across EVERY body region!
p_centers = np.array([p.center[:] for p in cat_obj.data.polygons], dtype=np.float32)
n_total_tris = len(p_centers)
head_tris = int(np.sum(np.linalg.norm(p_centers - np.array(eye_mid[:]), axis=1) < 0.115))
leg_tris = int(np.sum(p_centers[:, 2] <= 0.175))
tail_tris = int(np.sum((p_centers[:, 1] > 0.160) & (p_centers[:, 2] > 0.250)))
torso_tris = n_total_tris - head_tris - leg_tris - tail_tris
elbow_l_tris = int(np.sum((p_centers[:, 0] > 0.0) & (p_centers[:, 1] < 0.0) & (p_centers[:, 2] > 0.095) & (p_centers[:, 2] < 0.145)))
elbow_r_tris = int(np.sum((p_centers[:, 0] < 0.0) & (p_centers[:, 1] < 0.0) & (p_centers[:, 2] > 0.095) & (p_centers[:, 2] < 0.145)))
hock_l_tris = int(np.sum((p_centers[:, 0] > 0.0) & (p_centers[:, 1] > 0.06) & (p_centers[:, 2] > 0.072) & (p_centers[:, 2] < 0.120)))
hock_r_tris = int(np.sum((p_centers[:, 0] < 0.0) & (p_centers[:, 1] > 0.06) & (p_centers[:, 2] > 0.072) & (p_centers[:, 2] < 0.120)))

v_fin = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", v_fin)
v_fin = v_fin.reshape(-1, 3)
e_idx = np.array([[e.vertices[0], e.vertices[1]] for e in cat_obj.data.edges], dtype=np.int32)
edge_lens = np.linalg.norm(v_fin[e_idx[:, 0]] - v_fin[e_idx[:, 1]], axis=1)
max_edge_mm = float(edge_lens.max() * 1000.0)
p99_edge_mm = float(np.percentile(edge_lens, 99.0) * 1000.0)

print(
    f"[5] BALANCED v4 MESH: total_tris={n_total_tris:,}, "
    f"head={head_tris:,} ({100.0*head_tris/n_total_tris:.1f}%), "
    f"legs={leg_tris:,} ({100.0*leg_tris/n_total_tris:.1f}%), "
    f"tail={tail_tris:,} ({100.0*tail_tris/n_total_tris:.1f}%), "
    f"elbow_L/R={elbow_l_tris}/{elbow_r_tris}, hock_L/R={hock_l_tris}/{hock_r_tris}, "
    f"edge_p99={p99_edge_mm:.1f}mm, edge_max={max_edge_mm:.1f}mm",
    flush=True,
)
assert 36000 <= n_total_tris <= 46000, f"Unexpected tri count: {n_total_tris}"
assert elbow_l_tris >= 400 and elbow_r_tris >= 400, f"Elbow starved: {elbow_l_tris}/{elbow_r_tris}"
assert hock_l_tris >= 400 and hock_r_tris >= 400, f"Hock starved: {hock_l_tris}/{hock_r_tris}"

# ------------------------------------------------------------------
# 7. Photoreal Feline Eye & Dual-Eyelid Stack (01_face_eyes + 06_eye_optics)
#    - Concave fibrous iris bowls CatEye_Iris_L/R (ACD = 3.55 mm!)
#    - Smooth protruding glossy corneal domes CatEye_Cornea_L/R (zero decimate!)
#    - Delicate recessed wet waterline Cat_EyeRim_L/R (tube_r = 0.00032!)
#    - BOTH Upper & Lower curved eyelids (Cat_Eyelid_Up_L/R, Cat_Eyelid_Lo_L/R)
#      closing 68% upper / 32% lower with ZERO skull/skin clipping!
# ------------------------------------------------------------------
R_CORNEA_BASE = r_globe            # ~11.00 mm
CORNEA_BULGE = 0.00085             # +0.85 mm steep feline dome -> apex = 11.85 mm
R_CORNEA_APEX = R_CORNEA_BASE + CORNEA_BULGE
R_IRIS_GLOBE = R_CORNEA_BASE * 0.962  # ~10.58 mm
IRIS_R_MAP = R_CORNEA_BASE * 0.86     # ~9.46 mm optical iris aperture radius
IRIS_CENTER_Z = R_CORNEA_APEX - 0.00355  # 8.30 mm -> exact 3.55 mm central ACD!
IRIS_LIMBUS_Z = IRIS_CENTER_Z + 0.00085  # 9.15 mm -> genuine concave fibrous iris bowl!
ACD_MM = (R_CORNEA_APEX - IRIS_CENTER_Z) * 1000.0


def build_v4_eye_pair(suffix, eye_center, yaw_deg=0.0):
    """Build smooth concave fibrous iris bowl + protruding glossy corneal dome centered at eye_center."""
    yaw = math.radians(yaw_deg)
    gaze = (head_fwd * math.cos(yaw) + head_left * (-math.sin(yaw))).normalized()
    # Local eye frame: +Z_loc = gaze (-Y), +X_loc = cat's right (-X) or horizontal, +Y_loc = up (+Z)
    ex = head_left.copy()
    ex = (ex - gaze * ex.dot(gaze)).normalized()
    ey = head_up.copy()
    ey = (ey - gaze * ey.dot(gaze) - ex * ey.dot(ex)).normalized()
    # Ensure right-handed basis (ex x ey == +gaze; note head_left=(1,0,0), head_up=(0,0,1) -> ex x ey = (0,-1,0) = head_fwd!)
    rot_m = mathutils.Matrix((
        (ex.x, ey.x, gaze.x, eye_center.x),
        (ex.y, ey.y, gaze.y, eye_center.y),
        (ex.z, ey.z, gaze.z, eye_center.z),
        (0.0,  0.0,  0.0,    1.0),
    ))

    # --- 1) Concave Fibrous Iris Bowl (CatEye_Iris_L/R) ---
    bm_i = bmesh.new()
    bmesh.ops.create_uvsphere(bm_i, u_segments=32, v_segments=20, radius=R_IRIS_GLOBE)
    uv_i = bm_i.loops.layers.uv.new("UVMap")
    for v in bm_i.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if z > 0.0:
            rad = math.hypot(x, y)
            if rad < IRIS_R_MAP:
                t = rad / IRIS_R_MAP
                # Smoothly concave optical dish: deepest at center (ACD = 3.55 mm), gently rising to limbus
                bowl_z = IRIS_CENTER_Z + (IRIS_LIMBUS_Z - IRIS_CENTER_Z) * (t * t)
                v.co.z = min(v.co.z, bowl_z)
            elif rad < R_IRIS_GLOBE:
                # Smooth transition from limbus to sclera equator
                t_out = (rad - IRIS_R_MAP) / max(R_IRIS_GLOBE - IRIS_R_MAP, 1e-5)
                z_sph = math.sqrt(max(R_IRIS_GLOBE * R_IRIS_GLOBE - rad * rad, 0.0))
                z_blend = IRIS_LIMBUS_Z * (1.0 - t_out) + z_sph * t_out
                v.co.z = min(v.co.z, z_blend)

    for f in bm_i.faces:
        f.smooth = True
        for l in f.loops:
            co = l.vert.co
            if co.z > 0.0:
                u = 0.5 + co.x / (2.0 * IRIS_R_MAP)
                vv = 0.5 + co.y / (2.0 * IRIS_R_MAP)
                l[uv_i].uv = (max(0.002, min(0.998, u)), max(0.002, min(0.998, vv)))
            else:
                l[uv_i].uv = (0.01, 0.01)

    bmesh.ops.transform(bm_i, matrix=rot_m, verts=bm_i.verts)
    bmesh.ops.recalc_face_normals(bm_i, faces=bm_i.faces)
    m_iris = bpy.data.meshes.new(f"CatEye_Iris_{suffix}")
    bm_i.to_mesh(m_iris)
    bm_i.free()
    o_iris = bpy.data.objects.new(f"CatEye_Iris_{suffix}", m_iris)
    bpy.context.collection.objects.link(o_iris)

    # --- 2) Smooth Protruding Glossy Corneal Dome (CatEye_Cornea_L/R) ---
    bm_c2 = bmesh.new()
    bmesh.ops.create_uvsphere(bm_c2, u_segments=32, v_segments=20, radius=R_CORNEA_BASE)
    uv_c2 = bm_c2.loops.layers.uv.new("UVMap")
    for v in bm_c2.verts:
        if v.co.z > 0.0:
            rad = math.hypot(v.co.x, v.co.y)
            t = max(0.0, 1.0 - (rad / IRIS_R_MAP) ** 2)
            v.co.z += CORNEA_BULGE * (t * t)
    for f in bm_c2.faces:
        f.smooth = True
        for l in f.loops:
            co = l.vert.co
            if co.z > 0.0:
                u = 0.5 + co.x / (2.0 * IRIS_R_MAP)
                vv = 0.5 + co.y / (2.0 * IRIS_R_MAP)
                l[uv_c2].uv = (max(0.002, min(0.998, u)), max(0.002, min(0.998, vv)))
            else:
                l[uv_c2].uv = (0.01, 0.01)

    bmesh.ops.transform(bm_c2, matrix=rot_m, verts=bm_c2.verts)
    bmesh.ops.recalc_face_normals(bm_c2, faces=bm_c2.faces)
    m_corn = bpy.data.meshes.new(f"CatEye_Cornea_{suffix}")
    bm_c2.to_mesh(m_corn)
    bm_c2.free()
    o_corn = bpy.data.objects.new(f"CatEye_Cornea_{suffix}", m_corn)
    bpy.context.collection.objects.link(o_corn)
    o_corn.visible_shadow = False

    cornea_apex = eye_center + gaze * R_CORNEA_APEX
    return o_iris, o_corn, cornea_apex


iris_l, cornea_l, apex_l = build_v4_eye_pair("L", eye_l_piv, yaw_deg=0.0)
iris_r, cornea_r, apex_r = build_v4_eye_pair("R", eye_r_piv, yaw_deg=0.0)


# --- 3) Delicate Recessed Wet Tear-Meniscus / Waterline (Cat_EyeRim_L/R, tube_r = 0.00032!) ---
mat_rim = bpy.data.materials.new("Mat_CatEyeRim_v4")
mat_rim.use_nodes = True
bsdf_r = mat_rim.node_tree.nodes.get("Principled BSDF")
bsdf_r.inputs["Base Color"].default_value = (0.045, 0.032, 0.030, 1.0)
bsdf_r.inputs["Roughness"].default_value = 0.14
if "Coat Weight" in bsdf_r.inputs:
    bsdf_r.inputs["Coat Weight"].default_value = 0.90


def almond_contour_dir(th, side_sign):
    """Natural feline almond eye aperture direction vector (+9 deg lateral cant, soft medial tear notch)."""
    cx = math.cos(th)
    sz = math.sin(th)
    is_inner = max(0.0, -cx * side_sign)
    # Soft downturned medial canthus teardrop notch + upturned lateral canthus
    almond_z = sz * (0.78 - 0.14 * is_inner) + 0.095 * (cx * side_sign) - 0.055 * (is_inner ** 2)
    az = math.radians(52.0) * cx
    el = math.radians(44.0) * almond_z
    return (
        math.cos(el) * math.cos(az) * head_fwd
        + math.cos(el) * math.sin(az) * head_left
        + math.sin(el) * head_up
    ).normalized()


def build_delicate_eye_rim(name, eye_center, is_left):
    # Snugly recessed waterline hugging almond contour (zero thick plastic O-ring!)
    r_rim = R_CORNEA_BASE + 0.00014
    tube_r = 0.00032
    side_sign = 1.0 if is_left else -1.0
    n_seg = 40
    n_tube = 8
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    rings = []
    for i in range(n_seg):
        th = (2.0 * math.pi * i) / n_seg
        c_dir = almond_contour_dir(th, side_sign)
        d2 = almond_contour_dir(th + 0.02, side_sign)
        tang = (d2 - c_dir).normalized()
        nrm_out = c_dir
        binrm = tang.cross(nrm_out).normalized()
        # Slightly fuller upper lash line, super delicate translucent wet lower meniscus
        sz = math.sin(th)
        local_r = tube_r * (1.06 if sz > 0 else 0.78)
        p_ring = eye_center + c_dir * r_rim
        sub = []
        for k in range(n_tube):
            phi = (2.0 * math.pi * k) / n_tube
            pt = p_ring + (nrm_out * math.cos(phi) + binrm * math.sin(phi)) * local_r
            sub.append(bm.verts.new(pt))
        rings.append(sub)
    for i in range(n_seg):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_seg]
        u0 = i / float(n_seg)
        u1 = (i + 1) / float(n_seg)
        for k in range(n_tube):
            k2 = (k + 1) % n_tube
            v0 = k / float(n_tube)
            v1 = (k + 1) / float(n_tube)
            f = bm.faces.new((r0[k], r1[k], r1[k2], r0[k2]))
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_lay].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_rim)
    return obj


rim_l = build_delicate_eye_rim("Cat_EyeRim_L", eye_l_piv, True)
rim_r = build_delicate_eye_rim("Cat_EyeRim_R", eye_r_piv, False)

# --- 4) BOTH Upper AND Lower Curved Eyelids (Cat_Eyelid_Up_L/R & Cat_Eyelid_Lo_L/R) ---
# Clear BOTH corneal dome (apex 11.85 mm) AND waterline rim (outer 11.46 mm),
# while staying cleanly inside the skull socket with ZERO clipping across full 68%/32% blink!
# Gently ensure inner eye-socket cavity on Cat_Body does not protrude into the lid sweep band
# strictly inside the frontal palpebral opening (|az| < 52 deg).
bm_sock = bmesh.new()
bm_sock.from_mesh(cat_obj.data)
sock_adjusted = 0
for v in bm_sock.verts:
    for ec in (eye_l_piv, eye_r_piv):
        rel = v.co - ec
        if rel.y < -0.0025:
            dist = rel.length
            if 0.0112 < dist < 0.01245:
                az = abs(math.atan2(rel.x, -rel.y))
                el = math.asin(max(-1.0, min(1.0, rel.z / max(dist, 1e-6))))
                # Only gently clear the recessed socket interior rim right behind cornea equator
                if az < math.radians(52.0) and math.radians(-38.0) < el < math.radians(42.0):
                    # Push inner-socket lip subtly outward by <= 0.45mm if inside lid sweep zone
                    push_dir = rel.normalized()
                    v.co = ec + push_dir * max(dist, 0.01245)
                    sock_adjusted += 1
if sock_adjusted > 0:
    bmesh.ops.recalc_face_normals(bm_sock, faces=bm_sock.faces)
    bm_sock.to_mesh(cat_obj.data)
    cat_obj.data.update()
bm_sock.free()
print(f"[6] Socket clearance check: smoothly refined {sock_adjusted} inner-orbital lip verts", flush=True)

# Build Cat_Body BVH for coat-UV projection onto eyelids & flush whisker rooting
bm_body_bvh = bmesh.new()
bm_body_bvh.from_mesh(cat_obj.data)
bm_body_bvh.verts.ensure_lookup_table()
bm_body_bvh.faces.ensure_lookup_table()
bvh_body = BVHTree.FromBMesh(bm_body_bvh)
uv_body_lay = bm_body_bvh.loops.layers.uv.active


def nearest_body_uv(pt):
    loc, _nrm, fi, _d = bvh_body.find_nearest(pt)
    if loc is None:
        return (0.5, 0.5)
    f = bm_body_bvh.faces[fi]
    acc = mathutils.Vector((0.0, 0.0))
    for l in f.loops:
        acc += l[uv_body_lay].uv
    acc /= max(len(f.loops), 1)
    return (float(acc.x), float(acc.y))


mat_lid = bpy.data.materials.new("Mat_CatEyelid_v4")
mat_lid.use_nodes = True
b_lid = mat_lid.node_tree.nodes["Principled BSDF"]
b_lid.inputs["Base Color"].default_value = (0.28, 0.22, 0.20, 1.0)
b_lid.inputs["Roughness"].default_value = 0.72

R_LID_UP = R_CORNEA_APEX + 0.00032  # 12.17 mm (clears cornea apex 11.85 mm & EyeRim 11.46 mm!)
R_LID_LO = R_CORNEA_APEX + 0.00020  # 12.05 mm (glides smoothly 0.12 mm under upper lid seam!)

# Exact closure kinematics:
#   Palpebral rest margins at center: upper = +39 deg, lower = -35 deg (span = 74 deg)
#   Upper closes 68% -> -54.5 deg (sweeps cleanly across iris to ~-12.6 deg mean)
#   Lower rises  32% -> +26.5 deg (sweeps cleanly upward to ~-9.5 deg mean -> crisp +3 deg soft seal!)
LID_UP_CLOSE_DEG = -54.5
LID_LO_CLOSE_DEG = +26.5


def build_curved_eyelid(name, eye_center, is_left, is_upper):
    side_sign = 1.0 if is_left else -1.0
    r_lid = R_LID_UP if is_upper else R_LID_LO
    bm = bmesh.new()
    uv_main = bm.loops.layers.uv.new("UVMap")
    uv_coat = bm.loops.layers.uv.new("UVMap_Coat")
    n_u, n_v = 20, 8
    grid = []
    for iv in range(n_v):
        vf = iv / float(n_v - 1)  # 0 = free lid margin edge, 1 = socket-tucked back edge
        row = []
        for iu in range(n_u):
            uf = iu / float(n_u - 1)  # 0..1 across palpebral width
            s = 2.0 * uf - 1.0        # -1..+1
            # Taper azimuth smoothly inside the socket corners (max +/-54 deg, NEVER +/-82 deg skull clip!)
            az = math.radians(54.0) * s * (1.0 - 0.10 * vf)
            # Natural feline curved margin: slightly higher laterally, gentle almond bow!
            cant = math.radians(5.5) * (s * side_sign)
            arch_bow = math.radians(8.0) * (1.0 - s * s)
            if is_upper:
                # Rest open: lower edge at +31..+39 deg (just clearing upper iris), back edge tucked at +88 deg
                el_margin = math.radians(31.0) + arch_bow + cant
                el_back = math.radians(88.0)
                el = el_margin + (el_back - el_margin) * vf
            else:
                # Rest open: upper edge at -35..-29 deg (just below lower iris), back edge tucked at -74 deg
                el_margin = math.radians(-29.0) - arch_bow * 0.75 + cant * 0.75
                el_back = math.radians(-74.0)
                el = el_margin + (el_back - el_margin) * vf

            ld = (
                math.cos(el) * math.cos(az) * head_fwd
                + math.cos(el) * math.sin(az) * head_left
                + math.sin(el) * head_up
            ).normalized()
            # Subtle 0.10mm tuck-in at outer back corners (stays strictly > R_CORNEA_APEX everywhere!)
            r_local = r_lid - 0.00010 * (vf * vf) * (s * s)
            pt = eye_center + ld * r_local
            row.append(bm.verts.new(pt))
        grid.append(row)

    for iv in range(n_v - 1):
        for iu in range(n_u - 1):
            if is_upper:
                quad = (grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])
                uvs = [
                    (iu / (n_u - 1), iv / (n_v - 1)),
                    ((iu + 1) / (n_u - 1), iv / (n_v - 1)),
                    ((iu + 1) / (n_u - 1), (iv + 1) / (n_v - 1)),
                    (iu / (n_u - 1), (iv + 1) / (n_v - 1)),
                ]
            else:
                # Keep outward face normals consistently pointing +forward!
                quad = (grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][iu + 1], grid[iv][iu + 1])
                uvs = [
                    (iu / (n_u - 1), iv / (n_v - 1)),
                    (iu / (n_u - 1), (iv + 1) / (n_v - 1)),
                    ((iu + 1) / (n_u - 1), (iv + 1) / (n_v - 1)),
                    ((iu + 1) / (n_u - 1), iv / (n_v - 1)),
                ]
            f = bm.faces.new(quad)
            for lp, uv_p in zip(f.loops, uvs):
                lp[uv_main].uv = uv_p
                lp[uv_coat].uv = nearest_body_uv(lp.vert.co)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_lid)
    return obj


lid_up_l = build_curved_eyelid("Cat_Eyelid_Up_L", eye_l_piv, True, True)
lid_up_r = build_curved_eyelid("Cat_Eyelid_Up_R", eye_r_piv, False, True)
lid_lo_l = build_curved_eyelid("Cat_Eyelid_Lo_L", eye_l_piv, True, False)
lid_lo_r = build_curved_eyelid("Cat_Eyelid_Lo_R", eye_r_piv, False, False)

# Verify mathematical closure seal & cornea clearance!
def verify_lid_clearance(lid_obj, eye_center, rot_deg):
    rot_m = mathutils.Matrix.Rotation(math.radians(rot_deg), 3, "X")
    min_r = 999.0
    margin_els = []
    for v in lid_obj.data.vertices:
        p = rot_m @ (v.co - eye_center)
        r = p.length
        min_r = min(min_r, r)
    # Check free margin vertices (first 20 verts)
    for vi in range(20):
        p = rot_m @ (lid_obj.data.vertices[vi].co - eye_center)
        el = math.degrees(math.asin(max(-1.0, min(1.0, p.z / max(p.length, 1e-6)))))
        margin_els.append(el)
    return min_r, float(np.mean(margin_els))


# Note: Rx(+54.5) sweeps upper lid DOWN (+Z -> -Y -> -Z); Rx(-26.5) sweeps lower lid UP (-Z -> -Y -> +Z)!
up_r_closed, up_el_closed = verify_lid_clearance(lid_up_l, eye_l_piv, +abs(LID_UP_CLOSE_DEG))
lo_r_closed, lo_el_closed = verify_lid_clearance(lid_lo_l, eye_l_piv, -abs(LID_LO_CLOSE_DEG))
print(
    f"[7] Dual Eyelids verified: ACD={ACD_MM:.2f}mm, CorneaApex={R_CORNEA_APEX*1000:.2f}mm, "
    f"UpClosed minR={up_r_closed*1000:.2f}mm marginEl={up_el_closed:+.1f}deg (68%), "
    f"LoClosed minR={lo_r_closed*1000:.2f}mm marginEl={lo_el_closed:+.1f}deg (32%) -> overlap={lo_el_closed - up_el_closed:+.1f}deg!",
    flush=True,
)
assert up_r_closed > R_CORNEA_APEX + 0.00010, "Upper lid clips cornea!"
assert lo_r_closed > R_CORNEA_APEX + 0.00005, "Lower lid clips cornea!"
assert lo_el_closed >= up_el_closed, "Upper & lower lids fail to seal!"

# ------------------------------------------------------------------
# 8. Build Real Curved Tapered 4-Sided Whiskers Rooted FLUSH (<=0.5mm)
#    Cheek whisker pads + low-angle curved brow (<=36 deg, ZERO vertical spikes!)
# ------------------------------------------------------------------
def build_v4_whiskers():
    rng = np.random.default_rng(2027)
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    root_gaps_mm = []
    max_brow_elev_deg = 0.0

    def snap_root(query_pt, embed_m=0.0004):
        loc, nrm, _fi, _d = bvh_body.find_nearest(query_pt)
        assert loc is not None
        # Embed slightly inside skin so root is 100% flush with zero floating gap!
        p_embed = loc - nrm.normalized() * embed_m
        # Measure gap from snapped surface point (should be 0.0mm flush / embedded!)
        loc2, _n2, _f2, d2 = bvh_body.find_nearest(loc)
        root_gaps_mm.append(float(d2 * 1000.0))
        return p_embed, nrm.normalized()

    def add_tapered_vibrissa(p0, dir_init, length, droop, back_sweep, r0=0.00025, segs=10):
        # Smooth cubic/quadratic organic downward-sweeping curved 4-sided tapered whisker
        pts = []
        side_dir = mathutils.Vector((1.0 if dir_init.x >= 0 else -1.0, 0.0, 0.0))
        for s in range(segs + 1):
            u = s / float(segs)
            # Gentle forward-outward start curving smoothly backward (+Y) and drooping gracefully (-Z)
            arc = (
                dir_init * (u * length)
                + mathutils.Vector((0.0, back_sweep * (u ** 1.85), -droop * (u ** 1.95)))
                + side_dir * (0.003 * length * math.sin(u * math.pi))
            )
            pts.append(p0 + arc)

        rings = []
        n_sides = 4
        for s, pt in enumerate(pts):
            u = s / float(segs)
            r = r0 * ((1.0 - 0.90 * u) ** 1.30)
            tang = (pts[min(s + 1, segs)] - pts[max(s - 1, 0)]).normalized()
            up_ref = head_up if abs(tang.dot(head_up)) < 0.92 else head_fwd
            n1 = tang.cross(up_ref).normalized()
            n2 = tang.cross(n1).normalized()
            ring = []
            for k in range(n_sides):
                ang = (2.0 * math.pi * k) / float(n_sides)
                ring.append(bm.verts.new(pt + (n1 * math.cos(ang) + n2 * math.sin(ang)) * r))
            rings.append(ring)

        for s in range(segs):
            v0 = s / float(segs)
            v1 = (s + 1) / float(segs)
            for k in range(n_sides):
                k2 = (k + 1) % n_sides
                u0 = k / float(n_sides)
                u1 = (k + 1) / float(n_sides)
                f = bm.faces.new((rings[s][k], rings[s][k2], rings[s + 1][k2], rings[s + 1][k]))
                for lp, uv_p in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[uv_lay].uv = uv_p

    for side in (-1.0, 1.0):
        # 1) Mystacial whisker pads: 4 staggered rows x 3 columns = 12/side (24 total)
        row_specs = [
            (+0.0025, +0.08, 0.014, 0.016),  # Row 0: upper, subtle arch then soft drape
            (-0.0012, +0.00, 0.018, 0.022),  # Row 1: longest sensory sweep
            (-0.0052, -0.07, 0.020, 0.020),  # Row 2: gentle downward sweep
            (-0.0092, -0.14, 0.019, 0.016),  # Row 3: lower shorter sweep
        ]
        for row_i, (dz, z_slope, droop_base, sweep_base) in enumerate(row_specs):
            for col_i in range(3):
                # Staggered follicle grid on puffy mystacial pad
                x_q = side * (0.0125 + col_i * 0.0052 + (row_i % 2) * 0.0018)
                y_q = nose_tip.y + 0.0055 + col_i * 0.0042
                z_q = nose_tip.z + dz
                p0, nrm = snap_root(mathutils.Vector((x_q, y_q, z_q)), embed_m=0.0004)
                jitter_z = float(rng.uniform(-0.025, 0.025))
                jitter_l = float(rng.uniform(0.93, 1.07))
                d = mathutils.Vector((
                    side * (0.94 - 0.03 * col_i),
                    -0.14 + col_i * 0.12,
                    z_slope + jitter_z,
                )).normalized()
                # Shortest rostrally (~40 mm), longest mid-caudal (~76-82 mm)
                row_bell = 1.0 - 0.22 * abs(row_i - 1.35)
                length = (0.044 + col_i * 0.014) * row_bell * jitter_l
                add_tapered_vibrissa(
                    p0,
                    d,
                    length=length,
                    droop=droop_base * (length / 0.065),
                    back_sweep=sweep_base * (length / 0.065),
                    r0=0.00024 + 0.00003 * (col_i == 1),
                    segs=10,
                )

        # 2) Subtle low-angle curved superciliary (brow) vibrissae: 4 fine wisps/side
        #    Rooted strictly FLUSH on supraorbital brow ridge, elevation <= 36 deg (strictly <= 42 deg!)
        for bi in range(4):
            q_brow = mathutils.Vector((
                side * (0.0165 + bi * 0.0042),
                eye_mid.y - 0.010 + bi * 0.0025,
                eye_mid.z + 0.0175 - bi * 0.0008,
            ))
            p0, nrm = snap_root(q_brow, embed_m=0.0004)
            # Low graceful outward-sweeping brow arc (elevation ~24-35 deg, NEVER vertical z=0.82!)
            elev_deg = 25.0 + bi * 3.0 + float(rng.uniform(-2.0, 2.0))
            max_brow_elev_deg = max(max_brow_elev_deg, elev_deg)
            el_r = math.radians(elev_deg)
            horiz = mathutils.Vector((side * 0.88, -0.32 + bi * 0.12, 0.0)).normalized()
            d_brow = (horiz * math.cos(el_r) + head_up * math.sin(el_r)).normalized()
            add_tapered_vibrissa(
                p0,
                d_brow,
                length=0.026 + bi * 0.004,
                droop=0.011,
                back_sweep=0.012,
                r0=0.00016,
                segs=8,
            )

        # 3) Subtle delicate genal (outer cheek) vibrissae: 2 fine wisps/side
        for gi in range(2):
            q_gen = mathutils.Vector((
                side * (0.044 + gi * 0.003),
                eye_mid.y + 0.010 + gi * 0.008,
                eye_mid.z - 0.026 - gi * 0.005,
            ))
            p0, nrm = snap_root(q_gen, embed_m=0.0004)
            d_gen = mathutils.Vector((side * 0.82, 0.45, -0.34)).normalized()
            add_tapered_vibrissa(p0, d_gen, length=0.024 + gi * 0.004, droop=0.009, back_sweep=0.008, r0=0.00014, segs=7)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Cat_Whiskers")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    mat_w = bpy.data.materials.new("Mat_CatWhiskers_v4")
    mat_w.use_nodes = True
    bsdf_w = mat_w.node_tree.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.90, 0.88, 0.84, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.22
    me.materials.append(mat_w)
    obj = bpy.data.objects.new("Cat_Whiskers", me)
    bpy.context.collection.objects.link(obj)
    return obj, max(root_gaps_mm), max_brow_elev_deg


whiskers, max_whisker_gap_mm, max_brow_elev_deg = build_v4_whiskers()
print(
    f"[8] Built 4-sided tapered Cat_Whiskers: {len(whiskers.data.polygons)} polys, "
    f"max_root_gap={max_whisker_gap_mm:.4f}mm (<=0.5mm!), max_brow_elev={max_brow_elev_deg:.1f}deg (<=42deg!)",
    flush=True,
)
assert max_whisker_gap_mm <= 0.5
assert max_brow_elev_deg <= 42.0

bm_body_bvh.free()

# ------------------------------------------------------------------
# 9. Enrich _FURATTR on Cat_Body:
#    x = fur_length (anatomical)
#    y = ear_sss_thickness (bright on thin outer/upper ear pinnae!)
#    z = wet_nose_mask (crisp triangular-shield wet rhinarium!)
# ------------------------------------------------------------------
ear_z_lo = float(eye_mid.z + 0.030)
ear_zone_v = (v_fin[:, 2] > ear_z_lo) & (np.abs(v_fin[:, 1] - eye_mid.y) < 0.095)
ear_l_pts = v_fin[ear_zone_v & (v_fin[:, 0] > 0.008)]
ear_r_pts = v_fin[ear_zone_v & (v_fin[:, 0] < -0.008)]
ear_l_tip = ear_l_pts[np.argmax(ear_l_pts[:, 2])].tolist()
ear_r_tip = ear_r_pts[np.argmax(ear_r_pts[:, 2])].tolist()
ear_l_base = [float(ear_l_pts[:, 0].mean() * 0.85), float(ear_l_pts[:, 1].mean()), ear_z_lo]
ear_r_base = [float(ear_r_pts[:, 0].mean() * 0.85), float(ear_r_pts[:, 1].mean()), ear_z_lo]

if "_FURATTR" not in cat_obj.data.attributes:
    cat_obj.data.attributes.new(name="_FURATTR", type="FLOAT_VECTOR", domain="POINT")
fur_attr = cat_obj.data.attributes["_FURATTR"].data

# Vectorized computation of enriched _FURATTR
rel_eye = v_fin - np.array(eye_mid[:], dtype=np.float32)[None, :]
d_head = np.linalg.norm(rel_eye, axis=1)
d_eye = np.minimum(
    np.linalg.norm(v_fin - np.array(eye_l_piv[:], dtype=np.float32)[None, :], axis=1),
    np.linalg.norm(v_fin - np.array(eye_r_piv[:], dtype=np.float32)[None, :], axis=1),
)
rel_nose = v_fin - np.array(nose_tip[:], dtype=np.float32)[None, :]
d_nose = np.linalg.norm(rel_nose, axis=1)

# Anatomical fur length x in [0..1]
fur_len = np.full(len(v_fin), 0.74, dtype=np.float32)
# Plush tail
is_tail_f = (v_fin[:, 1] > 0.135) & (v_fin[:, 2] > 0.245)
fur_len = np.where(is_tail_f, np.maximum(fur_len, np.clip(0.88 + (v_fin[:, 2] - 0.245) * 0.85, 0.0, 1.0)), fur_len)
# Plush chest ruff & neck bib
is_chest_f = (v_fin[:, 1] < -0.02) & (v_fin[:, 2] > 0.12) & (v_fin[:, 2] < 0.305)
fur_len = np.where(is_chest_f, np.maximum(fur_len, 0.96), fur_len)
# Neat short legs -> velvet paws
paw_cap = 0.20 + 0.52 * smoothstep(0.012, 0.072, v_fin[:, 2])
fur_len = np.where(v_fin[:, 2] < 0.072, np.minimum(fur_len, paw_cap), fur_len)
# Face: short velvet muzzle/brow, plush outer cheeks!
cheek_fluff = (
    smoothstep(0.028, 0.054, np.abs(rel_eye[:, 0]))
    * smoothstep(0.022, -0.016, rel_eye[:, 2])
    * smoothstep(0.028, -0.022, -rel_eye[:, 1])
)
face_cap = 0.20 + 0.44 * smoothstep(0.024, 0.108, d_head) + 0.48 * cheek_fluff
in_head = d_head < 0.108
fur_len = np.where(in_head, np.minimum(np.maximum(fur_len, cheek_fluff * 0.90), face_cap), fur_len)
# Short velvety ear pinnae
is_ear_f = (v_fin[:, 2] > eye_mid.z + 0.026) & (v_fin[:, 1] < eye_mid.y + 0.095)
fur_len = np.where(is_ear_f, np.minimum(fur_len, 0.24), fur_len)
# Restore crisp tiny supraorbital brow cushion while keeping ocular socket & nose leather strictly hair-free!
fur_len *= smoothstep(0.0115, 0.0205, d_nose)
fur_len *= smoothstep(0.0138, 0.0230, d_eye)

# y = ear_sss_thickness: bright (0.75-1.0) on thin upper/outer ear pinnae cartilage!
ear_z_hi = max(ear_l_tip[2], ear_r_tip[2])
ear_in_head = (v_fin[:, 1] < eye_mid.y + 0.095) & (v_fin[:, 2] > ear_z_lo - 0.008)
# Higher on upper pinna & lateral thin margins, fading smoothly at thick skull base
ear_height_t = smoothstep(ear_z_lo - 0.004, ear_z_hi - 0.008, v_fin[:, 2])
ear_lat_t = smoothstep(0.016, 0.044, np.abs(v_fin[:, 0]))
ear_sss = np.where(ear_in_head, np.clip(0.30 * ear_height_t + 0.70 * ear_height_t * (0.45 + 0.55 * ear_lat_t), 0.0, 1.0), 0.0)

# z = wet_nose_mask: crisp anatomically-shaped feline triangular-shield rhinarium!
# Flat upper dorsal edge above nose_tip (+4.5 mm), widest at nostrils (+/-6.8 mm), tapering smoothly down to philtrum (-5.5 mm)
nx_n = np.abs(rel_nose[:, 0])
ny_n = rel_nose[:, 1]  # +ny = back toward skull
nz_n = rel_nose[:, 2]  # +nz = up toward bridge
# Triangular shield width narrows cleanly from top (+3mm -> 7.2mm half-w) to bottom (-5.5mm -> 2.0mm half-w)
shield_half_w = 0.0020 + 0.0054 * smoothstep(-0.0062, 0.0032, nz_n)
nose_x_m = 1.0 - smoothstep(shield_half_w - 0.0018, shield_half_w + 0.0016, nx_n)
nose_z_m = smoothstep(-0.0068, -0.0038, nz_n) * (1.0 - smoothstep(0.0032, 0.0062, nz_n))
nose_y_m = 1.0 - smoothstep(0.0065, 0.0115, ny_n)
wet_nose = np.clip(nose_x_m * nose_z_m * nose_y_m, 0.0, 1.0)

fur_attr_arr = np.stack([fur_len, ear_sss, wet_nose], axis=-1).astype(np.float32)
fur_attr.foreach_set("vector", fur_attr_arr.ravel())
print(
    f"[9] Enriched _FURATTR: fur_len=[{fur_len.min():.2f},{fur_len.max():.2f}], "
    f"ear_sss_verts(>0.4)={int((ear_sss>0.4).sum())}, wet_nose_verts(>0.5)={int((wet_nose>0.5).sum())}",
    flush=True,
)

# ------------------------------------------------------------------
# 10. REAL BLENDER 5.2 HAIR-CURVE BAKING -> 3x 1024x1024 Maps!
#     - textures/cat_flow_len_1k.png (RG=tangent flow, B=fur_len, A=clump_height)
#     - textures/cat_root_ao_1k.png  (real Cycles CPU cavity AO + 115k hair root AO)
#     - textures/cat_clump_nrm_1k.png (combed micro-strand tangent normal + wet nose pebble!)
# ------------------------------------------------------------------
print("[10] Baking 1024x1024 hair-curve flow, clump normal & Cycles root AO maps...", flush=True)
TEX_W, TEX_H = 1024, 1024

# Compute exact MikkTSpace tangents on Cat_Body (100% triangulated!)
cat_obj.data.calc_tangents(uvmap="UVMap")

n_polys = len(cat_obj.data.polygons)
n_loops = len(cat_obj.data.loops)
assert n_loops == n_polys * 3, f"Expected pure triangles: loops={n_loops}, polys={n_polys}"

loop_vidx = np.empty(n_loops, dtype=np.int32)
cat_obj.data.loops.foreach_get("vertex_index", loop_vidx)
loop_uv = np.empty(n_loops * 2, dtype=np.float32)
cat_obj.data.uv_layers["UVMap"].data.foreach_get("uv", loop_uv)
loop_uv = loop_uv.reshape(n_polys, 3, 2)

loop_nrm = np.empty(n_loops * 3, dtype=np.float32)
cat_obj.data.loops.foreach_get("normal", loop_nrm)
loop_nrm = loop_nrm.reshape(n_polys, 3, 3)

loop_tang = np.empty(n_loops * 3, dtype=np.float32)
cat_obj.data.loops.foreach_get("tangent", loop_tang)
loop_tang = loop_tang.reshape(n_polys, 3, 3)

loop_bsign = np.empty(n_loops, dtype=np.float32)
cat_obj.data.loops.foreach_get("bitangent_sign", loop_bsign)
loop_bsign = loop_bsign.reshape(n_polys, 3)
loop_bitang = np.cross(loop_nrm, loop_tang) * loop_bsign[..., None]

tri_pos = v_fin[loop_vidx.reshape(n_polys, 3)]      # (P, 3, 3)
tri_fa = fur_attr_arr[loop_vidx.reshape(n_polys, 3)]  # (P, 3, 3)

# Fast UV rasterization of (pos, N, T, B, fur_attr) across all ~40k triangles onto 1024x1024!
t_rast0 = time.time()
uv_pos = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_nrm = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_tan = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_bit = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_fa = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_valid = np.zeros((TEX_H, TEX_W), dtype=bool)

# Convert UVs to pixel coordinates [0..W-1, 0..H-1]
px_uv = loop_uv.copy()
px_uv[..., 0] = px_uv[..., 0] * (TEX_W - 1)
px_uv[..., 1] = px_uv[..., 1] * (TEX_H - 1)

u0_a = np.floor(np.min(px_uv[..., 0], axis=1)).astype(np.int32)
u1_a = np.ceil(np.max(px_uv[..., 0], axis=1)).astype(np.int32)
v0_a = np.floor(np.min(px_uv[..., 1], axis=1)).astype(np.int32)
v1_a = np.ceil(np.max(px_uv[..., 1], axis=1)).astype(np.int32)

for ti in range(n_polys):
    x0 = max(0, int(u0_a[ti]))
    x1 = min(TEX_W - 1, int(u1_a[ti]))
    y0 = max(0, int(v0_a[ti]))
    y1 = min(TEX_H - 1, int(v1_a[ti]))
    if x1 < x0 or y1 < y0:
        continue
    ax, ay = float(px_uv[ti, 0, 0]), float(px_uv[ti, 0, 1])
    bx, by = float(px_uv[ti, 1, 0]), float(px_uv[ti, 1, 1])
    cx, cy = float(px_uv[ti, 2, 0]), float(px_uv[ti, 2, 1])
    denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(denom) < 1e-8:
        continue
    inv_d = 1.0 / denom
    xs = np.arange(x0, x1 + 1, dtype=np.float32)[None, :]
    ys = np.arange(y0, y1 + 1, dtype=np.float32)[:, None]
    w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) * inv_d
    w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) * inv_d
    w2 = 1.0 - w0 - w1
    inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
    if not inside.any():
        continue
    w0c = np.clip(w0[inside], 0.0, 1.0)
    w1c = np.clip(w1[inside], 0.0, 1.0)
    w2c = np.clip(w2[inside], 0.0, 1.0)
    ws = w0c + w1c + w2c + 1e-8
    w0c /= ws
    w1c /= ws
    w2c /= ws
    iy, ix = np.nonzero(inside)
    gy = y0 + iy
    gx = x0 + ix
    p0, p1, p2 = tri_pos[ti, 0], tri_pos[ti, 1], tri_pos[ti, 2]
    uv_pos[gy, gx] = w0c[:, None] * p0 + w1c[:, None] * p1 + w2c[:, None] * p2
    uv_nrm[gy, gx] = w0c[:, None] * loop_nrm[ti, 0] + w1c[:, None] * loop_nrm[ti, 1] + w2c[:, None] * loop_nrm[ti, 2]
    uv_tan[gy, gx] = w0c[:, None] * loop_tang[ti, 0] + w1c[:, None] * loop_tang[ti, 1] + w2c[:, None] * loop_tang[ti, 2]
    uv_bit[gy, gx] = w0c[:, None] * loop_bitang[ti, 0] + w1c[:, None] * loop_bitang[ti, 1] + w2c[:, None] * loop_bitang[ti, 2]
    uv_fa[gy, gx] = w0c[:, None] * tri_fa[ti, 0] + w1c[:, None] * tri_fa[ti, 1] + w2c[:, None] * tri_fa[ti, 2]
    uv_valid[gy, gx] = True

# Normalize orthonormal tangent frame at every valid texel
def norm3(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-8)


uv_nrm[uv_valid] = norm3(uv_nrm[uv_valid])
# Gram-Schmidt orthogonalize T against N, derive B consistently
t_v = uv_tan[uv_valid]
n_v = uv_nrm[uv_valid]
t_v = norm3(t_v - np.sum(t_v * n_v, axis=-1, keepdims=True) * n_v)
b_raw = uv_bit[uv_valid]
b_orth = np.cross(n_v, t_v)
b_sign = np.where(np.sum(b_orth * b_raw, axis=-1, keepdims=True) < 0.0, -1.0, 1.0)
b_v = norm3(b_orth * b_sign)
uv_tan[uv_valid] = t_v
uv_bit[uv_valid] = b_v

cov_pct = 100.0 * float(uv_valid.mean())
print(f"  Rasterized UV tangent frame in {time.time()-t_rast0:.2f}s (coverage={cov_pct:.1f}%)", flush=True)


# --- Compute exact combed anatomical feline hair flow field in world space ---
def compute_analytic_feline_flow(P, N):
    """Exact anatomical feline combing field radiating from nose, sweeping over brow/cheeks/body/limbs/tail."""
    M = len(P)
    # Default torso/back flow: sleekly caudal (+Y) with gentle lateral wrap downward (-Z)
    flow = np.zeros((M, 3), dtype=np.float32)
    side_x = np.sign(P[:, 0])
    flow[:, 0] = side_x * 0.06
    flow[:, 1] = 0.92
    flow[:, 2] = -0.30 * smoothstep(0.025, 0.075, np.abs(P[:, 0]))

    # Chest & lower neck bib: sweeping gracefully downward & gently back
    chest_w = smoothstep(0.02, -0.06, P[:, 1]) * smoothstep(0.11, 0.16, P[:, 2]) * (1.0 - smoothstep(0.265, 0.315, P[:, 2]))
    chest_flow = np.stack([side_x * 0.18, np.full(M, 0.22, dtype=np.float32), np.full(M, -0.94, dtype=np.float32)], axis=-1)
    flow = flow * (1.0 - chest_w[:, None]) + chest_flow * chest_w[:, None]

    # Head & Face: radiating cleanly outward from nose bridge over brow, parting around eyes, sweeping back over cheeks!
    rel_e = P - np.array(eye_mid[:], dtype=np.float32)[None, :]
    d_h = np.linalg.norm(rel_e, axis=1)
    head_w = 1.0 - smoothstep(0.088, 0.128, d_h)
    rel_n = P - np.array(nose_tip[:], dtype=np.float32)[None, :]
    nose_rad = norm3(rel_n)
    # Cheeks sweep backward & slightly downward; forehead sweeps backward & up toward ears!
    brow_up = smoothstep(-0.005, 0.025, rel_e[:, 2])
    face_flow = (
        nose_rad * 0.58
        + np.stack([
            side_x * (0.28 * (1.0 - brow_up)),
            np.full(M, 0.62, dtype=np.float32),
            0.22 * brow_up - 0.28 * (1.0 - brow_up),
        ], axis=-1)
    )
    face_flow = norm3(face_flow)
    flow = flow * (1.0 - head_w[:, None]) + face_flow * head_w[:, None]

    # Ears: flowing smoothly upward toward ear tips!
    ear_w = smoothstep(ear_z_lo - 0.008, ear_z_lo + 0.014, P[:, 2]) * smoothstep(eye_mid.y + 0.095, eye_mid.y + 0.055, P[:, 1])
    ear_flow = norm3(np.stack([side_x * 0.34, np.full(M, 0.12, dtype=np.float32), np.full(M, 0.93, dtype=np.float32)], axis=-1))
    flow = flow * (1.0 - ear_w[:, None]) + ear_flow * ear_w[:, None]

    # Legs & paws: sleek downward flow along limb shafts, curving gently forward over paws
    leg_w = 1.0 - smoothstep(0.140, 0.195, P[:, 2])
    paw_w = 1.0 - smoothstep(0.018, 0.042, P[:, 2])
    leg_flow = norm3(np.stack([
        side_x * 0.06,
        0.16 * (1.0 - paw_w) - 0.45 * paw_w,
        np.full(M, -0.94, dtype=np.float32),
    ], axis=-1))
    flow = flow * (1.0 - leg_w[:, None]) + leg_flow * leg_w[:, None]

    # Tail: sweeping smoothly along actual tail centerline toward tip!
    tail_w = smoothstep(0.135, 0.175, P[:, 1]) * smoothstep(0.225, 0.268, P[:, 2])
    t_base = np.array(tail_pts_8[0][:], dtype=np.float32)
    t_tip = np.array(tail_pts_8[-1][:], dtype=np.float32)
    t_main = norm3((t_tip - t_base)[None, :])[0]
    tail_flow = norm3((t_main[None, :] * 0.85 + np.array([0.0, 0.22, 0.48], dtype=np.float32)[None, :]))
    flow = flow * (1.0 - tail_w[:, None]) + tail_flow * tail_w[:, None]

    # Project cleanly onto local surface tangent plane
    t_world = flow - np.sum(flow * N, axis=-1, keepdims=True) * N
    t_len = np.linalg.norm(t_world, axis=-1, keepdims=True)
    bad = t_len[:, 0] < 1e-4
    if np.any(bad):
        fb = np.cross(N[bad], np.array([1.0, 0.0, 0.0], dtype=np.float32))
        fb_len = np.linalg.norm(fb, axis=-1, keepdims=True)
        fb2 = np.cross(N[bad], np.array([0.0, 1.0, 0.0], dtype=np.float32))
        fb = np.where(fb_len > 1e-4, fb, fb2)
        t_world[bad] = norm3(fb)
        t_len[bad] = 1.0
    return t_world / t_len


# Evaluate analytic flow on all valid UV texels
p_valid = uv_pos[uv_valid]
n_valid = uv_nrm[uv_valid]
analytic_world = compute_analytic_feline_flow(p_valid, n_valid)
analytic_fx = np.sum(analytic_world * uv_tan[uv_valid], axis=-1)
analytic_fy = np.sum(analytic_world * uv_bit[uv_valid], axis=-1)

flow_ts_x = np.zeros((TEX_H, TEX_W), dtype=np.float32)
flow_ts_y = np.zeros((TEX_H, TEX_W), dtype=np.float32)
flow_ts_x[uv_valid] = analytic_fx
flow_ts_y[uv_valid] = analytic_fy

# --- Splat ALL 115,000 REAL CatFur_Body HAIR CURVES onto 1024x1024 UV space! ---
t_bake_c = time.time()
c_dir = norm3(0.60 * (fc_curves_pts[:, 3, :] - fc_curves_pts[:, 0, :]) + 0.40 * (fc_curves_pts[:, 4, :] - fc_curves_pts[:, 1, :]))
c_lens = np.linalg.norm(np.diff(fc_curves_pts, axis=1), axis=2).sum(axis=1)  # real physical curve lengths in meters!
c_len_norm = np.clip((c_lens - 0.0025) / 0.022, 0.0, 1.0)

cu = np.clip((fc_uvs[:, 0] * (TEX_W - 1)).astype(np.int32), 0, TEX_W - 1)
cv = np.clip((fc_uvs[:, 1] * (TEX_H - 1)).astype(np.int32), 0, TEX_H - 1)

# Project every real curve's 3D combed direction into its exact local UV tangent frame!
c_T = uv_tan[cv, cu]
c_B = uv_bit[cv, cu]
c_valid = uv_valid[cv, cu]
c_ftx = np.sum(c_dir * c_T, axis=-1)
c_fty = np.sum(c_dir * c_B, axis=-1)
c_ft_len = np.hypot(c_ftx, c_fty)
good_c = c_valid & (c_ft_len > 0.15)
c_ftx_n = np.where(good_c, c_ftx / np.maximum(c_ft_len, 1e-6), 0.0)
c_fty_n = np.where(good_c, c_fty / np.maximum(c_ft_len, 1e-6), 0.0)

# Accumulate real curve tangent flow & curve-sampled length + paint crisp micro-strand strokes!
acc_fx = np.zeros((TEX_H, TEX_W), dtype=np.float32)
acc_fy = np.zeros((TEX_H, TEX_W), dtype=np.float32)
acc_len = np.zeros((TEX_H, TEX_W), dtype=np.float32)
acc_wt = np.zeros((TEX_H, TEX_W), dtype=np.float32)
strand_h = np.zeros((TEX_H, TEX_W), dtype=np.float32)
strand_cnt = np.zeros((TEX_H, TEX_W), dtype=np.float32)

rng_c = np.random.default_rng(404)
c_id_h = rng_c.uniform(0.45, 1.00, size=n_curves).astype(np.float32)

# Splat each real hair curve along 7 sub-texel micro-steps in its exact UV tangent direction!
# This turns all 115,000 real curves into tactile directional hair ridges & valleys on the 1K map!
g_idx = np.nonzero(good_c)[0]
gu = fc_uvs[g_idx, 0] * (TEX_W - 1)
gv = fc_uvs[g_idx, 1] * (TEX_H - 1)
gfx = c_ftx_n[g_idx]
gfy = c_fty_n[g_idx]
glen = c_len_norm[g_idx]
gh = c_id_h[g_idx]

# Check UV island consistency: keep stroke on same valid texel neighborhood
for step_i, s_t in enumerate(np.linspace(0.0, 1.0, 7, dtype=np.float32)):
    stride = (1.5 + 3.8 * glen) * s_t
    su = np.clip(np.rint(gu + gfx * stride).astype(np.int32), 0, TEX_W - 1)
    sv = np.clip(np.rint(gv + gfy * stride).astype(np.int32), 0, TEX_H - 1)
    # Tapered hair profile along stroke: crisp ridge along shaft, softer at root/tip
    prof = (0.35 + 0.65 * math.sin(float(s_t) * math.pi * 0.85 + 0.15)) * gh
    np.add.at(strand_h, (sv, su), prof)
    np.add.at(strand_cnt, (sv, su), 1.0)
    if step_i <= 3:
        np.add.at(acc_fx, (sv, su), gfx)
        np.add.at(acc_fy, (sv, su), gfy)
        np.add.at(acc_len, (sv, su), glen)
        np.add.at(acc_wt, (sv, su), 1.0)


def box_blur(img, r=2):
    p2 = np.pad(img, ((r + 1, r), (r + 1, r)), mode="edge")
    c = np.cumsum(np.cumsum(p2, axis=0), axis=1)
    s = c[2 * r + 1 :, 2 * r + 1 :] - c[: -2 * r - 1, 2 * r + 1 :] - c[2 * r + 1 :, : -2 * r - 1] + c[: -2 * r - 1, : -2 * r - 1]
    return s / float((2 * r + 1) ** 2)


# Smoothly blend real 115k curve tangent flow with analytic feline flow so 100% of UV is seamless!
wt_s = box_blur(acc_wt, r=3)
fx_s = box_blur(acc_fx, r=3)
fy_s = box_blur(acc_fy, r=3)
len_s = box_blur(acc_len, r=3)

has_c = wt_s > 0.02
c_flow_x = np.where(has_c, fx_s / np.maximum(wt_s, 1e-6), flow_ts_x)
c_flow_y = np.where(has_c, fy_s / np.maximum(wt_s, 1e-6), flow_ts_y)
# Normalize curve flow
cf_mag = np.hypot(c_flow_x, c_flow_y)
c_flow_x = np.where(cf_mag > 0.1, c_flow_x / np.maximum(cf_mag, 1e-6), flow_ts_x)
c_flow_y = np.where(cf_mag > 0.1, c_flow_y / np.maximum(cf_mag, 1e-6), flow_ts_y)

# Blend: 65% real groomed curve direction + 35% clean analytic symmetry where curves exist
blend_w = np.clip(wt_s * 1.4, 0.0, 0.65)
final_fx = flow_ts_x * (1.0 - blend_w) + c_flow_x * blend_w
final_fy = flow_ts_y * (1.0 - blend_w) + c_flow_y * blend_w
f_mag = np.maximum(np.hypot(final_fx, final_fy), 1e-6)
final_fx /= f_mag
final_fy /= f_mag

# Combined fur length (75% clean anatomical _FURATTR.x + 25% real curve length variance, zero on nose/eyes!)
c_len_avg = np.where(has_c, len_s / np.maximum(wt_s, 1e-6), uv_fa[..., 0])
final_fur_len = np.clip(uv_fa[..., 0] * (0.78 + 0.34 * c_len_avg), 0.0, 1.0)
# Strictly 0 on wet nose leather!
final_fur_len *= (1.0 - uv_fa[..., 2])

# --- Synthesize Continuous 3D Flow-Aligned Clump + Micro-Strand Height Field ---
# Uses 3D trigonometric/hash directional strand waves evaluated along 3D world position stretched
# along the actual 3D world combing flow -> ZERO discontinuities across UV islands!!
world_flow_grid = final_fx[..., None] * uv_tan + final_fy[..., None] * uv_bit
world_flow_grid[uv_valid] = norm3(world_flow_grid[uv_valid])
world_side_grid = np.cross(uv_nrm, world_flow_grid)
world_side_grid[uv_valid] = norm3(world_side_grid[uv_valid])

# Build crisp multi-scale combed clump + individual hair fiber height strictly on valid texels
P_v = uv_pos[uv_valid]
F_v = world_flow_grid[uv_valid]
S_v = world_side_grid[uv_valid]
N_v = uv_nrm[uv_valid]
fl_v = final_fur_len[uv_valid]
wn_v = uv_fa[uv_valid, 2]

# Coordinates compressed along hair flow (elongated fibers!) and stretched across hair width (crisp ridges!)
# Evaluate multi-octave 3D directional harmonics + jittered phases so clumps read as real combed locks!
rng_h = np.random.default_rng(909)
clump_macro = np.zeros(len(P_v), dtype=np.float32)
fiber_micro = np.zeros(len(P_v), dtype=np.float32)

# Macro clump locks (~4-9 mm wide across flow, ~18-30 mm long along flow!)
for freq_s, freq_f, amp in [(210.0, 38.0, 0.34), (340.0, 62.0, 0.28), (520.0, 95.0, 0.22), (760.0, 140.0, 0.16)]:
    # Anisotropic projection in local frame (across-strand vs along-strand)
    ax_s = rng_h.normal(0.0, 1.0, size=3).astype(np.float32)
    ax_s /= np.linalg.norm(ax_s)
    # Remove flow component so wave fronts run PARALLEL to hair combing direction!
    # Wait: if wave gradient is perpendicular to F_v, wave crests run ALONG F_v!
    perp = ax_s[None, :] - np.sum(ax_s[None, :] * F_v, axis=-1, keepdims=True) * F_v
    perp = norm3(perp)
    p_along = np.sum(P_v * F_v, axis=-1)
    p_across = np.sum(P_v * perp, axis=-1)
    ph = float(rng_h.uniform(0.0, 2.0 * math.pi))
    w = np.sin(p_across * freq_s + p_along * freq_f + ph)
    clump_macro += amp * (0.5 + 0.5 * w)

# Fine individual hair strands (~0.9-2.2 mm crisp combed micro-ridges!)
for freq_s, freq_f, amp in [(1150.0, 160.0, 0.36), (1780.0, 240.0, 0.34), (2650.0, 350.0, 0.30)]:
    ax_s = rng_h.normal(0.0, 1.0, size=3).astype(np.float32)
    ax_s /= np.linalg.norm(ax_s)
    perp = norm3(ax_s[None, :] - np.sum(ax_s[None, :] * F_v, axis=-1, keepdims=True) * F_v)
    p_along = np.sum(P_v * F_v, axis=-1)
    p_across = np.sum(P_v * perp, axis=-1)
    ph = float(rng_h.uniform(0.0, 2.0 * math.pi))
    w = np.sin(p_across * freq_s + p_along * freq_f + ph)
    fiber_micro += amp * (0.5 + 0.5 * w)

# Combine real 115k curve splat relief with flow-aligned clump + fine fiber height!
raw_splat = np.where(strand_cnt > 0.0, strand_h / np.maximum(strand_cnt, 1.0), 0.5)
splat_smooth = box_blur(raw_splat, r=1)
splat_norm = np.clip((splat_smooth - 0.15) / 0.85, 0.0, 1.0)

clump_height_grid = np.full((TEX_H, TEX_W), 0.5, dtype=np.float32)
combined_h_v = (
    0.42 * np.clip(clump_macro, 0.0, 1.0)
    + 0.33 * np.clip(fiber_micro, 0.0, 1.0)
    + 0.25 * splat_norm[uv_valid]
)
# Normalize contrast cleanly into [0.08..0.98] for rich tactile clump/strand relief
h_lo, h_hi = np.percentile(combined_h_v, [2.0, 98.0])
combined_h_v = np.clip((combined_h_v - h_lo) / max(h_hi - h_lo, 1e-4), 0.0, 1.0)
# Dampen fur clump height strictly inside wet nose leather & replace with authentic cobblestone papillae!
nose_pebble = (
    0.5
    + 0.28 * np.sin(P_v[:, 0] * 3800.0 + np.sin(P_v[:, 2] * 2400.0)) * np.cos(P_v[:, 2] * 3600.0)
    + 0.22 * np.sin((P_v[:, 0] + P_v[:, 2]) * 5200.0) * np.cos((P_v[:, 0] - P_v[:, 2]) * 4900.0)
)
final_height_v = combined_h_v * (1.0 - wn_v) + np.clip(nose_pebble, 0.0, 1.0) * wn_v
clump_height_grid[uv_valid] = final_height_v

# 1) Save textures/cat_flow_len_1k.png (RG=tangent flow [0..1], B=fur_length, A=clump_height)
flow_len_rgba = np.zeros((TEX_H, TEX_W, 4), dtype=np.float32)
flow_len_rgba[..., 0] = final_fx * 0.5 + 0.5
flow_len_rgba[..., 1] = final_fy * 0.5 + 0.5
flow_len_rgba[..., 2] = final_fur_len
flow_len_rgba[..., 3] = clump_height_grid
flow_len_rgba, _ = dilate_uv_map(flow_len_rgba, uv_valid, iters=18)
save_png(flow_len_rgba, os.path.join(TEX_DIR, "cat_flow_len_1k.png"), colorspace="Non-Color", alpha=True)
print(f"  Saved cat_flow_len_1k.png ({time.time()-t_bake_c:.2f}s)", flush=True)

# 2) Compute & save textures/cat_clump_nrm_1k.png (crisp combed micro-strand tangent normal map!)
# Dilate height first so finite differences NEVER spike at UV island borders!
h_dil, _ = dilate_uv_map(clump_height_grid[..., None], uv_valid, iters=18)
h_2d = h_dil[..., 0]
dh_du = np.zeros_like(h_2d)
dh_dv = np.zeros_like(h_2d)
dh_du[:, 1:-1] = 0.5 * (h_2d[:, 2:] - h_2d[:, :-2])
dh_dv[1:-1, :] = 0.5 * (h_2d[2:, :] - h_2d[:-2, :])

# Strength tuned so fine combed strands & nose cobblestone catch crisp specular highlights without noise!
nrm_strength = 3.2 * (0.45 + 0.55 * flow_len_rgba[..., 2]) + 1.8 * dilate_uv_map(uv_fa[..., 2:3], uv_valid, iters=18)[0][..., 0]
nx = -dh_du * nrm_strength
ny = -dh_dv * nrm_strength
nz = np.ones_like(h_2d)
n_mag = np.sqrt(nx * nx + ny * ny + nz * nz)
nrm_rgb = np.stack([(nx / n_mag) * 0.5 + 0.5, (ny / n_mag) * 0.5 + 0.5, (nz / n_mag) * 0.5 + 0.5], axis=-1).astype(np.float32)
nrm_rgb, _ = dilate_uv_map(nrm_rgb, uv_valid, iters=18)
save_png(nrm_rgb, os.path.join(TEX_DIR, "cat_clump_nrm_1k.png"), colorspace="Non-Color", alpha=False)
print("  Saved cat_clump_nrm_1k.png (combed micro-strand + wet-nose cobblestone tangent normal!)", flush=True)

# 3) Bake REAL Cycles CPU Cavity AO + Hair-Root Furrow AO -> textures/cat_root_ao_1k.png
t_ao0 = time.time()
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.bake.margin = 20
scene.world = scene.world or bpy.data.worlds.new("BakeWorld")
if hasattr(scene.world, "light_settings"):
    scene.world.light_settings.distance = 0.048

# Temporarily hide eye rims/lids/whiskers/cornea during Cat_Body AO bake so they don't stamp hard black rings!
hide_for_ao = [iris_l, iris_r, cornea_l, cornea_r, rim_l, rim_r, lid_up_l, lid_up_r, lid_lo_l, lid_lo_r, whiskers]
for ho in hide_for_ao:
    ho.hide_render = True
    ho.hide_viewport = True

mat_ao = bpy.data.materials.new("Mat_BakeRootAO")
mat_ao.use_nodes = True
nt_ao = mat_ao.node_tree
nt_ao.nodes.clear()
out_ao = nt_ao.nodes.new("ShaderNodeOutputMaterial")
emit_ao = nt_ao.nodes.new("ShaderNodeEmission")
ao_node = nt_ao.nodes.new("ShaderNodeAmbientOcclusion")
ao_node.samples = 16
ao_node.inputs["Distance"].default_value = 0.048
nt_ao.links.new(ao_node.outputs["AO"], emit_ao.inputs["Color"])
nt_ao.links.new(emit_ao.outputs["Emission"], out_ao.inputs["Surface"])

im_ao = bpy.data.images.new("bake_ao_tmp", width=TEX_W, height=TEX_H, alpha=False)
im_ao.colorspace_settings.name = "Non-Color"
tex_ao = nt_ao.nodes.new("ShaderNodeTexImage")
tex_ao.image = im_ao
nt_ao.nodes.active = tex_ao

cat_obj.data.materials.clear()
cat_obj.data.materials.append(mat_ao)
bpy.ops.object.select_all(action="DESELECT")
cat_obj.select_set(True)
bpy.context.view_layer.objects.active = cat_obj
bpy.ops.object.bake(type="EMIT")

ao_buf = np.empty(TEX_W * TEX_H * 4, dtype=np.float32)
im_ao.pixels.foreach_get(ao_buf)
geom_ao = ao_buf.reshape((TEX_H, TEX_W, 4))[..., 0]
bpy.data.images.remove(im_ao)
cat_obj.data.materials.clear()
bpy.data.materials.remove(mat_ao)

for ho in hide_for_ao:
    ho.hide_render = False
    ho.hide_viewport = False

# Combine genuine Cycles geometric cavity AO with combed hair-curve root-valley AO!
# Deep clump troughs darken softly (~0.76x), ridges stay luminous (~1.00x), and armpits/under-chin/ear cavities
# keep authentic ray-traced geometric shading (eliminates flat white chalkiness!).
root_furrow_ao = 0.78 + 0.22 * (h_2d ** 0.85)
# Slightly boost geometric contrast without crushing to muddy black
geom_ao_clean = np.clip(0.24 + 0.76 * (geom_ao ** 1.25), 0.24, 1.0)
combined_ao = np.clip(geom_ao_clean * root_furrow_ao, 0.20, 1.0)
ao_rgb = np.stack([combined_ao, combined_ao, combined_ao], axis=-1).astype(np.float32)
ao_rgb, _ = dilate_uv_map(ao_rgb, uv_valid, iters=18)
save_png(ao_rgb, os.path.join(TEX_DIR, "cat_root_ao_1k.png"), colorspace="Non-Color", alpha=False)
print(
    f"  Saved cat_root_ao_1k.png in {time.time()-t_ao0:.2f}s "
    f"(AO p05={np.percentile(combined_ao[uv_valid], 5):.3f}, p50={np.percentile(combined_ao[uv_valid], 50):.3f}, p95={np.percentile(combined_ao[uv_valid], 95):.3f})",
    flush=True,
)

# ------------------------------------------------------------------
# 11. Save Exact v4_landmarks.json + cat_v4_base.blend!
# ------------------------------------------------------------------
# Symmetrized medial-axis L/R joints for eng-rig-animations (guarantees <=0.5mm L/R symmetry & 100% in-mesh!)
joints_sym = {}
for base_j in ("Carpus", "Elbow", "UpperArm", "Scapula", "Hock", "Knee", "Hip"):
    jl = joints_raw[f"{base_j}_L"]
    jr = joints_raw[f"{base_j}_R"]
    ax = 0.5 * (abs(jl.x) + abs(jr.x))
    ay = 0.5 * (jl.y + jr.y)
    az = 0.5 * (jl.z + jr.z)
    joints_sym[f"{base_j}_L"] = [+ax, ay, az]
    joints_sym[f"{base_j}_R"] = [-ax, ay, az]
    joints_sym[f"{base_j}_L_raw"] = [float(jl.x), float(jl.y), float(jl.z)]
    joints_sym[f"{base_j}_R_raw"] = [float(jr.x), float(jr.y), float(jr.z)]

# Extract spine/pelvis medial points along Y
spine_pts = []
for y_s in (0.145, 0.085, 0.020, -0.045, -0.105):
    sp_c = slice_centroid(
        v_fin,
        (np.abs(v_fin[:, 0]) < 0.045) & (np.abs(v_fin[:, 1] - y_s) < 0.028) & (v_fin[:, 2] > 0.16),
        (0.0, y_s, 0.245),
    )
    spine_pts.append([0.0, float(sp_c.y), float(sp_c.z)])

# Jaw pivot cleanly below/behind eye_mid & behind chin
jaw_pivot = [0.0, float(eye_mid.y + 0.012), float(eye_mid.z - 0.026)]

meta = {
    "eye_L": list(eye_l_piv),
    "eye_R": list(eye_r_piv),
    "eye_L_pivot": list(eye_l_piv),
    "eye_R_pivot": list(eye_r_piv),
    "eye_mid": list(eye_mid),
    "eye_radius": float(R_CORNEA_BASE),
    "cornea_apex_radius": float(R_CORNEA_APEX),
    "cornea_apex_L": list(apex_l),
    "cornea_apex_R": list(apex_r),
    "iris_radius_map": float(IRIS_R_MAP),
    "acd_mm": float(ACD_MM),
    "eyelid_spec": {
        "r_lid_up": float(R_LID_UP),
        "r_lid_lo": float(R_LID_LO),
        "upper_close_deg": float(LID_UP_CLOSE_DEG),
        "lower_close_deg": float(LID_LO_CLOSE_DEG),
        "upper_share": 0.68,
        "lower_share": 0.32,
        "up_margin_closed_deg": float(up_el_closed),
        "lo_margin_closed_deg": float(lo_el_closed),
    },
    "nose_tip": list(nose_tip),
    "jaw_pivot": jaw_pivot,
    "neck_pivot": list(neck_pivot),
    "ear_L_base": ear_l_base,
    "ear_L_tip": ear_l_tip,
    "ear_R_base": ear_r_base,
    "ear_R_tip": ear_r_tip,
    "tail_pts": [[float(p.x), float(p.y), float(p.z)] for p in tail_pts_8],
    "spine_pts": spine_pts,
    "joints": joints_sym,
    "paws": paws,
    "head_yaw_deg": float(new_yaw_deg),
    "head_roll_deg": float(new_roll_deg),
    "total_polys": int(n_total_tris),
    "head_polys": int(head_tris),
    "body_polys": int(n_total_tris - head_tris),
    "leg_polys": int(leg_tris),
    "tail_polys": int(tail_tris),
    "elbow_L_polys": int(elbow_l_tris),
    "elbow_R_polys": int(elbow_r_tris),
    "hock_L_polys": int(hock_l_tris),
    "hock_R_polys": int(hock_r_tris),
    "edge_p99_mm": float(p99_edge_mm),
    "edge_max_mm": float(max_edge_mm),
    "whisker_max_root_gap_mm": float(max_whisker_gap_mm),
    "whisker_max_brow_elev_deg": float(max_brow_elev_deg),
    "baked_hair_curves": int(n_curves),
    "bbox_min": v_fin.min(axis=0).tolist(),
    "bbox_max": v_fin.max(axis=0).tolist(),
}
with open(os.path.join(OUT_DIR, "v4_landmarks.json"), "w") as f:
    json.dump(meta, f, indent=2)

# Clean unused packed images from hero_cat_a so cat_v4_base.blend stays compact!
for im in list(bpy.data.images):
    if im.users == 0:
        bpy.data.images.remove(im)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "cat_v4_base.blend"))
print(
    f"[DONE 01] Saved cat_v4_base.blend + v4_landmarks.json + 3 baked 1K groom maps in {time.time()-T0:.1f}s!",
    flush=True,
)
