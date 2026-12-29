import json
import math
import os
import bpy
import bmesh
import mathutils
import numpy as np

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
CAND_A = os.path.join(ART_DIR, "scratch/cat_3d_build/candidate_a")
OUT_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v3_cat_studio")
os.makedirs(OUT_DIR, exist_ok=True)


def smoothstep(e0, e1, x):
    d = e1 - e0
    if abs(d) < 1e-8:
        return np.zeros_like(x, dtype=np.float32) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - e0) / d, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ------------------------------------------------------------------
# 1. Open Full 765,012-Poly Hero Source Mesh (hero_cat_a.blend)
#    Clean away stage props so we work strictly on the high-detail cat!
# ------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(CAND_A, "hero_cat_a.blend"))

keep_names = {"cat", "CatEye_Iris_L", "CatEye_Iris_R", "CatEye_Cornea_L", "CatEye_Cornea_R"}
for obj in list(bpy.data.objects):
    if obj.name not in keep_names:
        bpy.data.objects.remove(obj, do_unlink=True)

cat_obj = bpy.data.objects["cat"]
cat_obj.name = "Cat_Body"
iris_l = bpy.data.objects["CatEye_Iris_L"]
iris_r = bpy.data.objects["CatEye_Iris_R"]
cornea_l = bpy.data.objects["CatEye_Cornea_L"]
cornea_r = bpy.data.objects["CatEye_Cornea_R"]

# Bake all object transforms into mesh space so every vertex is in canonical world meters!
bpy.ops.object.select_all(action="DESELECT")
for o in (cat_obj, iris_l, iris_r, cornea_l, cornea_r):
    o.select_set(True)
bpy.context.view_layer.objects.active = cat_obj
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# ------------------------------------------------------------------
# 2. Align Body Axis Strictly to -Y Forward, X=0 Centerline, Feet on Z=0
# ------------------------------------------------------------------
def mesh_center(obj):
    arr = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", arr)
    return mathutils.Vector(arr.reshape(-1, 3).mean(axis=0))


# First align the body trunk axis cleanly to -Y (same canonical body alignment as hero_cat_v1!)
v_all = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", v_all)
v_all = v_all.reshape(-1, 3)

# Measure torso axis from pelvis/back vs chest/shoulders (z in 0.16..0.28)
torso_mask = (v_all[:, 2] > 0.15) & (v_all[:, 2] < 0.28)
torso_xy = v_all[torso_mask, :2]
t_mean = torso_xy.mean(axis=0)
cov = np.cov((torso_xy - t_mean).T)
eigvals, eigvecs = np.linalg.eigh(cov)
major_xy = eigvecs[:, np.argmax(eigvals)]

c_el0 = mesh_center(iris_l)
c_er0 = mesh_center(iris_r)
eye_mid0 = 0.5 * (c_el0 + c_er0)
# Ensure major axis points toward the head (forward = -Y!)
head_vec_xy = np.array([eye_mid0.x - t_mean[0], eye_mid0.y - t_mean[1]], dtype=np.float32)
if np.dot(major_xy, head_vec_xy) < 0:
    major_xy = -major_xy

body_yaw = math.atan2(major_xy[0], -major_xy[1])
rot_body = mathutils.Matrix.Rotation(-body_yaw, 4, "Z")
print(f"Aligning raw body trunk by {-math.degrees(body_yaw):+.2f} deg to -Y forward", flush=True)

# Apply body alignment + center torso X=0 + put lowest paw on Z=0
for o in (cat_obj, iris_l, iris_r, cornea_l, cornea_r):
    o.data.transform(rot_body)
    o.data.update()

cat_obj.data.vertices.foreach_get("co", v_all.ravel())
torso_after = v_all[(v_all[:, 2] > 0.15) & (v_all[:, 2] < 0.28)]
shift = mathutils.Vector((-float(torso_after[:, 0].mean()), -float(torso_after[:, 1].mean()), -float(v_all[:, 2].min())))
# Keep cat scaled to realistic ~0.50 m standing tip height
scale_z = 0.50 / max(float(v_all[:, 2].max() - v_all[:, 2].min()), 1e-4)
mat_norm = mathutils.Matrix.Scale(scale_z, 4) @ mathutils.Matrix.Translation(shift)
for o in (cat_obj, iris_l, iris_r, cornea_l, cornea_r):
    o.data.transform(mat_norm)
    o.data.update()

cat_obj.data.vertices.foreach_get("co", v_all.ravel())

# ------------------------------------------------------------------
# 3. Measure Exact Residual Head Twist & Roll vs Straight -Y, Then
#    SMOOTHLY UN-TWIST & LEVEL NECK + HEAD TO EXACT 0.00 DEG SYMMETRY!
# ------------------------------------------------------------------
c_el = mesh_center(iris_l)
c_er = mesh_center(iris_r)
# Verify L is +X (cat's left) and R is -X (cat's right)
if c_el.x < c_er.x:
    iris_l, iris_r = iris_r, iris_l
    cornea_l, cornea_r = cornea_r, cornea_l
    iris_l.name, iris_r.name = "CatEye_Iris_L", "CatEye_Iris_R"
    cornea_l.name, cornea_r.name = "CatEye_Cornea_L", "CatEye_Cornea_R"
    c_el, c_er = c_er, c_el

eye_mid = 0.5 * (c_el + c_er)
head_left = (c_el - c_er).normalized()
head_fwd = mathutils.Vector((0.0, 0.0, 1.0)).cross(head_left).normalized()
if head_fwd.y > 0:
    head_fwd = -head_fwd
head_yaw = math.atan2(head_fwd.x, -head_fwd.y)

# Compute residual head roll after removing yaw (so eye_L.z == eye_R.z!)
rot_unyaw_3 = mathutils.Matrix.Rotation(-head_yaw, 3, "Z")
hl_unyaw = (rot_unyaw_3 @ head_left).normalized()
head_roll = math.atan2(hl_unyaw.z, hl_unyaw.x)

print(
    f"BEFORE STRAIGHTENING: eye_L={tuple(round(x,4) for x in c_el)}, "
    f"eye_R={tuple(round(x,4) for x in c_er)}, eye_mid={tuple(round(x,4) for x in eye_mid)}, "
    f"head_yaw={math.degrees(head_yaw):+.2f} deg, head_roll={math.degrees(head_roll):+.2f} deg",
    flush=True,
)
assert eye_mid.y < -0.10, f"Expected head at -Y, got eye_mid={eye_mid}"

# Dynamic neck pivot anchored cleanly at top of chest/shoulders directly on X=0!
chest_pts = v_all[(v_all[:, 2] > 0.22) & (v_all[:, 2] < 0.29) & (v_all[:, 1] < -0.04)]
neck_y = float(np.percentile(chest_pts[:, 1], 28))
neck_pivot = mathutils.Vector((0.0, neck_y, 0.258))
neck_vec = eye_mid - neck_pivot
neck_len = max(neck_vec.length, 0.05)
neck_dir = neck_vec / neck_len

# Compute exact center_shift_x so eye_mid lands dead on X = 0.000!
rot_level_3 = mathutils.Matrix.Rotation(head_roll, 3, "Y") @ rot_unyaw_3
eye_mid_rot = neck_pivot + rot_level_3 @ (eye_mid - neck_pivot)
center_shift_x = -eye_mid_rot.x
print(
    f"Applying smooth neck un-twist: neck_pivot={tuple(round(x,4) for x in neck_pivot)}, "
    f"rotZ={-math.degrees(head_yaw):+.2f} deg, rotY={+math.degrees(head_roll):+.2f} deg, "
    f"center_shift_x={center_shift_x:+.4f} m",
    flush=True,
)


def straighten_coords(arr_nx3, rigid_full=False):
    """Smoothly un-twists & levels neck/head from neck base (w=0) to skull/face (w=1) with C2 continuity!"""
    if rigid_full:
        w = np.ones(len(arr_nx3), dtype=np.float32)
    else:
        rel_n = arr_nx3 - np.array(neck_pivot[:], dtype=np.float32)[None, :]
        neck_s = rel_n @ np.array(neck_dir[:], dtype=np.float32)
        # Smooth ramp from neck base (s=0) up to under-jaw (s=0.58*neck_len); strictly 0 on torso/tail!
        w = smoothstep(-0.015, 0.58 * neck_len, neck_s) * smoothstep(0.02, -0.055, arr_nx3[:, 1])
        # Rigid w=1.0 across entire skull, cheeks, muzzle, ears (within 9.5 cm of eye_mid) -> ZERO facial warp!
        d_eye = np.linalg.norm(arr_nx3 - np.array(eye_mid[:], dtype=np.float32)[None, :], axis=1)
        w = np.maximum(w, 1.0 - smoothstep(0.095, 0.132, d_eye))

    # 1) Un-yaw around Z through neck_pivot
    ang_z = -w * head_yaw
    cz, sz = np.cos(ang_z), np.sin(ang_z)
    dx = arr_nx3[:, 0] - neck_pivot.x
    dy = arr_nx3[:, 1] - neck_pivot.y
    dz = arr_nx3[:, 2] - neck_pivot.z
    x1 = cz * dx - sz * dy
    y1 = sz * dx + cz * dy
    z1 = dz

    # 2) Level head roll around Y through neck_pivot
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


# Apply rigid w=1.0 transform to eyes & corneas, and smooth C2 neck blend to Cat_Body!
for eye_obj in (iris_l, iris_r, cornea_l, cornea_r):
    ev = np.empty(len(eye_obj.data.vertices) * 3, dtype=np.float32)
    eye_obj.data.vertices.foreach_get("co", ev)
    ev2 = straighten_coords(ev.reshape(-1, 3), rigid_full=True)
    eye_obj.data.vertices.foreach_set("co", ev2.ravel())
    eye_obj.data.update()

bv = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", bv)
bv2 = straighten_coords(bv.reshape(-1, 3), rigid_full=False)
cat_obj.data.vertices.foreach_set("co", bv2.ravel())
cat_obj.data.update()

# Verify straightened symmetry mathematically!
c_el = mesh_center(iris_l)
c_er = mesh_center(iris_r)
eye_mid = 0.5 * (c_el + c_er)
head_left = (c_el - c_er).normalized()
head_fwd = mathutils.Vector((0.0, 0.0, 1.0)).cross(head_left).normalized()
if head_fwd.y > 0:
    head_fwd = -head_fwd
new_yaw_deg = math.degrees(math.atan2(head_fwd.x, -head_fwd.y))
new_roll_deg = math.degrees(math.atan2(head_left.z, head_left.x))

# Find exact straightened nose tip (furthest forward -Y vertex in front of eye_mid, below eyes)
front_mask = (
    (np.abs(bv2[:, 0] - eye_mid.x) < 0.015)
    & (bv2[:, 2] > eye_mid.z - 0.048)
    & (bv2[:, 2] < eye_mid.z - 0.008)
    & (bv2[:, 1] < eye_mid.y)
)
nose_idx = np.argmin(bv2[front_mask, 1])
nose_tip = mathutils.Vector(bv2[front_mask][nose_idx])

print(
    f"AFTER STRAIGHTENING: eye_L={tuple(round(x,4) for x in c_el)}, "
    f"eye_R={tuple(round(x,4) for x in c_er)}, eye_mid={tuple(round(x,4) for x in eye_mid)}, "
    f"nose_tip={tuple(round(x,4) for x in nose_tip)}, yaw={new_yaw_deg:+.2f} deg, roll={new_roll_deg:+.2f} deg!",
    flush=True,
)
assert abs(new_yaw_deg) < 0.5, f"Head yaw not zeroed: {new_yaw_deg}"
assert abs(new_roll_deg) < 0.5, f"Head roll not zeroed: {new_roll_deg}"
assert abs(eye_mid.x) < 0.002, f"eye_mid.x not centered: {eye_mid.x}"

# ------------------------------------------------------------------
# 4. Weld Split UV-Seam Vertices BEFORE Decimation -> Watertight
#    Adaptive Head-Priority Decimation (Zero UV Stretch, Zero Cracks!)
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
print(f"Welded split UV-seam verts BEFORE decimate: {v_before} -> {v_after}", flush=True)

bv_w = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", bv_w)
bv_w = bv_w.reshape(-1, 3)

vg_dec = cat_obj.vertex_groups.new(name="Body_Decimate")
d_from_head = np.linalg.norm(bv_w - np.array(eye_mid[:], dtype=np.float32)[None, :], axis=1)
w_dec = 0.72 + 0.28 * smoothstep(0.095, 0.145, d_from_head)
for vi, wv in enumerate(w_dec):
    vg_dec.add([vi], float(wv), "REPLACE")

bpy.context.view_layer.objects.active = cat_obj
mod_dec = cat_obj.modifiers.new("AdaptiveDecimate", "DECIMATE")
mod_dec.decimate_type = "COLLAPSE"
mod_dec.ratio = 0.062  # ~47k tris, heavily prioritizing crisp head detail!
mod_dec.vertex_group = "Body_Decimate"
mod_dec.vertex_group_factor = 0.50
mod_dec.use_collapse_triangulate = True
mod_dec.delimit = {"UV"}
bpy.ops.object.modifier_apply(modifier="AdaptiveDecimate")
cat_obj.vertex_groups.remove(cat_obj.vertex_groups["Body_Decimate"])

bm_nrm = bmesh.new()
bm_nrm.from_mesh(cat_obj.data)
bmesh.ops.recalc_face_normals(bm_nrm, faces=bm_nrm.faces)
bm_nrm.to_mesh(cat_obj.data)
bm_nrm.free()

for p in cat_obj.data.polygons:
    p.use_smooth = True
cat_obj.data.validate(verbose=False)
cat_obj.data.update()

# Measure final head vs body triangle count!
head_tris = sum(1 for p in cat_obj.data.polygons if (p.center - eye_mid).length < 0.115)
body_tris = len(cat_obj.data.polygons) - head_tris
print(
    f"ADAPTIVE MESH: total_polys={len(cat_obj.data.polygons)}, "
    f"head_polys(<11.5cm)={head_tris} ({100.0*head_tris/len(cat_obj.data.polygons):.1f}%), "
    f"body_polys={body_tris}",
    flush=True,
)

# Decimate eyeballs cleanly to ~650 tris each (smooth specular domes, tiny file footprint)
for eo in (iris_l, iris_r, cornea_l, cornea_r):
    bpy.context.view_layer.objects.active = eo
    m = eo.modifiers.new("Dec", "DECIMATE")
    m.ratio = 0.45
    bpy.ops.object.modifier_apply(modifier="Dec")
    for p in eo.data.polygons:
        p.use_smooth = True

# ------------------------------------------------------------------
# 5. Sculpt Sleek Dark Anatomical 3D Eyelid Rims + Inner Tear Ducts!
#    Eliminates the "bare ball in a flat clay hole" uncanny valley!
# ------------------------------------------------------------------
mat_rim = bpy.data.materials.new("Mat_CatEyeRim_PBR")
mat_rim.use_nodes = True
bsdf_r = mat_rim.node_tree.nodes.get("Principled BSDF")
bsdf_r.inputs["Base Color"].default_value = (0.015, 0.010, 0.009, 1.0)
bsdf_r.inputs["Roughness"].default_value = 0.24
if "Coat Weight" in bsdf_r.inputs:
    bsdf_r.inputs["Coat Weight"].default_value = 0.65


def build_anatomical_eye_rim(name, eye_obj, eye_center, is_left):
    rad = max((v.co - eye_center).length for v in eye_obj.data.vertices)
    # Tucked neatly inside socket edge so it reads as a wet feline waterline (NEVER a thick protruding ring!)
    r_rim = rad + 0.00018
    bm = bmesh.new()
    n_seg = 36
    n_tube = 8
    tube_r = 0.00038
    side_sign = 1.0 if is_left else -1.0

    rings = []
    for i in range(n_seg):
        th = (2.0 * math.pi * i) / n_seg
        cx = math.cos(th)
        sz = math.sin(th)
        is_inner = max(0.0, -cx * side_sign)
        almond_z = sz * (0.82 - 0.12 * is_inner) + 0.06 * (cx * side_sign)
        az = math.radians(55.0) * cx
        el = math.radians(46.0) * almond_z
        center_dir = (
            math.cos(el) * math.cos(az) * head_fwd
            + math.cos(el) * math.sin(az) * mathutils.Vector((1.0, 0.0, 0.0))
            + math.sin(el) * mathutils.Vector((0.0, 0.0, 1.0))
        ).normalized()
        p_ring = eye_center + center_dir * r_rim

        th2 = th + 0.02
        cx2, sz2 = math.cos(th2), math.sin(th2)
        is_in2 = max(0.0, -cx2 * side_sign)
        az2 = math.radians(55.0) * cx2
        el2 = math.radians(46.0) * (sz2 * (0.82 - 0.12 * is_in2) + 0.06 * (cx2 * side_sign))
        d2 = (
            math.cos(el2) * math.cos(az2) * head_fwd
            + math.cos(el2) * math.sin(az2) * mathutils.Vector((1.0, 0.0, 0.0))
            + math.sin(el2) * mathutils.Vector((0.0, 0.0, 1.0))
        ).normalized()
        tang = (d2 - center_dir).normalized()
        nrm_out = center_dir
        binrm = tang.cross(nrm_out).normalized()

        local_r = tube_r * (1.20 if sz > 0 else 0.78)
        sub_ring = []
        for k in range(n_tube):
            phi = (2.0 * math.pi * k) / n_tube
            pt = p_ring + (nrm_out * math.cos(phi) + binrm * math.sin(phi)) * local_r
            sub_ring.append(bm.verts.new(pt))
        rings.append(sub_ring)

    for i in range(n_seg):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_seg]
        for k in range(n_tube):
            k2 = (k + 1) % n_tube
            bm.faces.new((r0[k], r1[k], r1[k2], r0[k2]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_rim)
    for p in me.polygons:
        p.use_smooth = True
    return obj


rim_l = build_anatomical_eye_rim("Cat_EyeRim_L", cornea_l, c_el, True)
rim_r = build_anatomical_eye_rim("Cat_EyeRim_R", cornea_r, c_er, False)


# ------------------------------------------------------------------
# 6. Build Delicate Symmetrical Tapered Whiskers & Brow Vibrissae!
# ------------------------------------------------------------------
def build_symmetrical_whiskers():
    bm = bmesh.new()
    def add_hair_strand(p0, dir_v, length, droop, r0=0.00038, segs=6):
        pts = []
        for s in range(segs + 1):
            u = s / float(segs)
            p = p0 + dir_v * (u * length) + mathutils.Vector((0.0, 0.012 * u * u, -droop * u * u))
            pts.append(p)
        rings = []
        for s, pt in enumerate(pts):
            u = s / float(segs)
            r = r0 * (1.0 - 0.85 * u)
            tang = (pts[min(s + 1, segs)] - pts[max(s - 1, 0)]).normalized()
            up_v = mathutils.Vector((0.0, 0.0, 1.0))
            if abs(tang.dot(up_v)) > 0.9:
                up_v = mathutils.Vector((0.0, 1.0, 0.0))
            n1 = tang.cross(up_v).normalized()
            n2 = tang.cross(n1).normalized()
            ring = []
            for k in range(3):
                ang = (2.0 * math.pi * k) / 3.0
                ring.append(bm.verts.new(pt + (n1 * math.cos(ang) + n2 * math.sin(ang)) * r))
            rings.append(ring)
        for s in range(segs):
            for k in range(3):
                k2 = (k + 1) % 3
                bm.faces.new((rings[s][k], rings[s][k2], rings[s + 1][k2], rings[s + 1][k]))

    for side in (-1.0, 1.0):
        for row_i, (dz, z_slope) in enumerate([(0.003, 0.14), (-0.001, 0.04), (-0.005, -0.06), (-0.009, -0.15)]):
            for col_i in range(3):
                x0 = side * (0.014 + col_i * 0.0055)
                y0 = nose_tip.y + 0.007 + col_i * 0.0045
                z0 = nose_tip.z + dz
                p0 = mathutils.Vector((x0, y0, z0))
                d = mathutils.Vector((side * 0.94, 0.18 + col_i * 0.08, z_slope)).normalized()
                length = 0.060 + col_i * 0.009 + (1 - abs(row_i - 1.5) * 0.3) * 0.010
                add_hair_strand(p0, d, length, droop=0.014 + row_i * 0.003)
        for bi in range(4):
            p0 = mathutils.Vector((side * (0.018 + bi * 0.0045), eye_mid.y - 0.008 + bi * 0.003, eye_mid.z + 0.019))
            d = mathutils.Vector((side * 0.52, -0.22 + bi * 0.08, 0.82)).normalized()
            add_hair_strand(p0, d, 0.034 + bi * 0.004, droop=0.010, r0=0.00030)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Cat_Whiskers")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("Cat_Whiskers", me)
    bpy.context.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = True
    return obj


whiskers = build_symmetrical_whiskers()

# ------------------------------------------------------------------
# 7. Populate Clean _FURATTR Attribute on Adaptive Straightened Mesh
#    Rich plush cheeks/ruff/tail, silky short muzzle/paws, zero on nose/eyes!
# ------------------------------------------------------------------
if "_FURATTR" not in cat_obj.data.attributes:
    cat_obj.data.attributes.new(name="_FURATTR", type="FLOAT_VECTOR", domain="POINT")
fur_attr = cat_obj.data.attributes["_FURATTR"].data

for v in cat_obj.data.vertices:
    p = v.co
    d_nose = (p - nose_tip).length
    d_eye = min((p - c_el).length, (p - c_er).length)
    rel = p - eye_mid
    d_head = rel.length

    fur = 0.72
    if p.y > 0.135 and p.z > 0.245:
        fur = max(fur, min(1.0, 0.88 + (p.z - 0.245) * 0.9))
    if p.y < -0.02 and 0.12 < p.z < 0.305:
        fur = max(fur, 0.96)
    if p.z < 0.065:
        fur = min(fur, 0.22 + 0.48 * float(smoothstep(0.012, 0.065, p.z)))
    if d_head < 0.105:
        cheek_fluff = (
            float(smoothstep(0.026, 0.052, abs(rel.x)))
            * float(smoothstep(0.024, -0.015, rel.z))
            * float(smoothstep(0.026, -0.022, -rel.y))
        )
        face_cap = 0.22 + 0.42 * float(smoothstep(0.024, 0.105, d_head)) + 0.46 * cheek_fluff
        fur = min(max(fur, cheek_fluff * 0.88), face_cap)
    if p.z > eye_mid.z + 0.026 and p.y < eye_mid.y + 0.095:
        fur = min(fur, 0.24)
    fur *= float(smoothstep(0.013, 0.023, d_nose))
    fur *= float(smoothstep(0.016, 0.027, d_eye))

    ear_sss = float(smoothstep(eye_mid.z + 0.024, eye_mid.z + 0.064, p.z)) if p.y < eye_mid.y + 0.095 else 0.0
    wet_nose = float(smoothstep(0.0125, 0.0075, d_nose))
    fur_attr[v.index].vector = (fur, ear_sss, wet_nose)

# Save straightened high-detail metadata + blend!
v_fin = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", v_fin)
v_fin = v_fin.reshape(-1, 3)

# Measure exact ear base & tips on the straightened head!
ear_z_lo = float(eye_mid.z + 0.032)
ear_zone = (v_fin[:, 2] > ear_z_lo) & (np.abs(v_fin[:, 1] - eye_mid.y) < 0.095)
ear_l_pts = v_fin[ear_zone & (v_fin[:, 0] > 0.008)]
ear_r_pts = v_fin[ear_zone & (v_fin[:, 0] < -0.008)]
assert len(ear_l_pts) > 10 and len(ear_r_pts) > 10, f"Ear points empty: L={len(ear_l_pts)}, R={len(ear_r_pts)}"
ear_l_tip = ear_l_pts[np.argmax(ear_l_pts[:, 2])].tolist()
ear_r_tip = ear_r_pts[np.argmax(ear_r_pts[:, 2])].tolist()
ear_l_base = [float(ear_l_pts[:, 0].mean() * 0.85), float(ear_l_pts[:, 1].mean()), ear_z_lo]
ear_r_base = [float(ear_r_pts[:, 0].mean() * 0.85), float(ear_r_pts[:, 1].mean()), ear_z_lo]

# Extract dynamic tail centerline (6 points from base to tip) from straightened mesh!
tail_mask = (v_fin[:, 1] > 0.165) & (v_fin[:, 2] > 0.255)
tail_v = v_fin[tail_mask]
arc = (tail_v[:, 1] - 0.165) + 0.85 * (tail_v[:, 2] - 0.255)
a0, a1 = float(np.percentile(arc, 4)), float(np.percentile(arc, 99))
tail_pts = []
for k in range(6):
    af = a0 + (a1 - a0) * (k / 5.0)
    band = tail_v[np.abs(arc - af) < max(0.024, (a1 - a0) * 0.08)]
    if len(band) > 0:
        tail_pts.append([float(band[:, 0].mean()), float(band[:, 1].mean()), float(band[:, 2].mean())])

# Extract exact 4 paw centers (z < 0.045, separated into front/hind & left/right)!
paws = {}
for pname, y_cond, x_cond in [
    ("FL", v_fin[:, 1] < 0.0, v_fin[:, 0] > 0.0),
    ("FR", v_fin[:, 1] < 0.0, v_fin[:, 0] < 0.0),
    ("HL", v_fin[:, 1] > 0.0, v_fin[:, 0] > 0.0),
    ("HR", v_fin[:, 1] > 0.0, v_fin[:, 0] < 0.0),
]:
    pm = v_fin[(v_fin[:, 2] < 0.042) & y_cond & x_cond]
    paws[pname] = [float(pm[:, 0].mean()), float(pm[:, 1].mean()), float(pm[:, 2].min())]

meta = {
    "eye_L": list(c_el),
    "eye_R": list(c_er),
    "eye_mid": list(eye_mid),
    "nose_tip": list(nose_tip),
    "neck_pivot": list(neck_pivot),
    "ear_L_base": ear_l_base,
    "ear_L_tip": ear_l_tip,
    "ear_R_base": ear_r_base,
    "ear_R_tip": ear_r_tip,
    "tail_pts": tail_pts,
    "paws": paws,
    "head_yaw_deg": float(new_yaw_deg),
    "head_roll_deg": float(new_roll_deg),
    "total_polys": len(cat_obj.data.polygons),
    "head_polys": head_tris,
    "body_polys": body_tris,
    "bbox_min": v_fin.min(axis=0).tolist(),
    "bbox_max": v_fin.max(axis=0).tolist(),
}
with open(os.path.join(OUT_DIR, "v3_landmarks.json"), "w") as f:
    json.dump(meta, f, indent=2)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "cat_v3_straight_base.blend"))
print("SAVED v3 straightened high-detail base!", json.dumps(meta, indent=2), flush=True)
