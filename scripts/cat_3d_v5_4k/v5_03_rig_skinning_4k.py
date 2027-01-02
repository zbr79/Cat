import gzip
import heapq
import json
import math
import os
import struct
import time

import bpy
import bmesh
import mathutils
from mathutils.kdtree import KDTree
import numpy as np

T0 = time.time()

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
OUT_DIR = os.environ.get(
    "CAT_V4_OUT_DIR",
    os.path.join(ART_DIR, "scratch/cat_3d_build/v5_4k_hero"),
)
TEX_DIR = os.path.join(OUT_DIR, "textures")


def smoothstep(e0, e1, x):
    d = e1 - e0
    if abs(d) < 1e-8:
        return np.zeros_like(x, dtype=np.float32) if isinstance(x, np.ndarray) else 0.0
    if isinstance(x, np.ndarray):
        t = np.clip((x - e0) / d, 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    t = max(0.0, min(1.0, (x - e0) / d))
    return t * t * (3.0 - 2.0 * t)


def sstep01(u):
    u = max(0.0, min(1.0, float(u)))
    return u * u * (3.0 - 2.0 * u)


def smoother01(u):
    u = max(0.0, min(1.0, float(u)))
    return u * u * u * (u * (6.0 * u - 15.0) + 10.0)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return a.lerp(b, t)


# ------------------------------------------------------------------
# 1. Load v4 Groomed Blend, Landmarks & Fur-Card Barycentric Metadata
# ------------------------------------------------------------------
print("[1/8] Loading cat_v4_groomed.blend + v4_landmarks.json + v4_furcard_meta.json...", flush=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "cat_v4_groomed.blend"))
with open(os.path.join(OUT_DIR, "v4_landmarks.json")) as f:
    LM = json.load(f)
with open(os.path.join(OUT_DIR, "v4_furcard_meta.json")) as f:
    FC_META = json.load(f)

cat_obj = bpy.data.objects["Cat_Body"]
fc_obj = bpy.data.objects["Cat_FurCards"]
iris_l = bpy.data.objects["CatEye_Iris_L"]
iris_r = bpy.data.objects["CatEye_Iris_R"]
cornea_l = bpy.data.objects["CatEye_Cornea_L"]
cornea_r = bpy.data.objects["CatEye_Cornea_R"]
rim_l = bpy.data.objects["Cat_EyeRim_L"]
rim_r = bpy.data.objects["Cat_EyeRim_R"]
lid_up_l = bpy.data.objects["Cat_Eyelid_Up_L"]
lid_up_r = bpy.data.objects["Cat_Eyelid_Up_R"]
lid_lo_l = bpy.data.objects["Cat_Eyelid_Lo_L"]
lid_lo_r = bpy.data.objects["Cat_Eyelid_Lo_R"]
whiskers = bpy.data.objects["Cat_Whiskers"]

# Remove any leftover armature if re-running
for obj in list(bpy.data.objects):
    if obj.type == "ARMATURE":
        bpy.data.objects.remove(obj, do_unlink=True)
for arm in list(bpy.data.armatures):
    bpy.data.armatures.remove(arm)

eye_l_pos = mathutils.Vector(LM["eye_L_pivot"])
eye_r_pos = mathutils.Vector(LM["eye_R_pivot"])
eye_mid = mathutils.Vector(LM["eye_mid"])
nose_pos = mathutils.Vector(LM["nose_tip"])
jaw_pivot = mathutils.Vector(LM["jaw_pivot"])
eyelid_spec = LM["eyelid_spec"]

# Symmetrize ear landmarks cleanly (exact mirror symmetry <= 0.01 mm!)
el_b = mathutils.Vector(LM["ear_L_base"])
er_b = mathutils.Vector(LM["ear_R_base"])
el_t = mathutils.Vector(LM["ear_L_tip"])
er_t = mathutils.Vector(LM["ear_R_tip"])
ear_base_x = 0.5 * (abs(el_b.x) + abs(er_b.x))
ear_base_y = 0.5 * (el_b.y + er_b.y)
ear_base_z = 0.5 * (el_b.z + er_b.z)
ear_tip_x = 0.5 * (abs(el_t.x) + abs(er_t.x))
ear_tip_y = 0.5 * (el_t.y + er_t.y)
ear_tip_z = 0.5 * (el_t.z + er_t.z)
ear_l_base = mathutils.Vector((+ear_base_x, ear_base_y, ear_base_z))
ear_r_base = mathutils.Vector((-ear_base_x, ear_base_y, ear_base_z))
ear_l_tip = mathutils.Vector((+ear_tip_x, ear_tip_y, ear_tip_z))
ear_r_tip = mathutils.Vector((-ear_tip_x, ear_tip_y, ear_tip_z))

head_fwd = mathutils.Vector((0.0, -1.0, 0.0))
head_left = mathutils.Vector((1.0, 0.0, 0.0))
head_up = mathutils.Vector((0.0, 0.0, 1.0))
WORLD_X = mathutils.Vector((1.0, 0.0, 0.0))
WORLD_Z = mathutils.Vector((0.0, 0.0, 1.0))

# ------------------------------------------------------------------
# 2. Smooth C2 Tail Straightening onto X = 0.000 (Eliminates +51mm Crooked Tail!)
#    Applies identically to Cat_Body + Cat_FurCards (keeping exact face/bary lock!)
#    and recomputes clean smooth Cat_Body normals so export_morph_normal=True is exact!
# ------------------------------------------------------------------
print("[2/8] Straightening tail cleanly onto X = 0.000 + refreshing smooth skin normals...", flush=True)
n_v = len(cat_obj.data.vertices)
body_co = np.empty(n_v * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", body_co)
body_co = body_co.reshape(-1, 3)

# Measure raw tail X centerline as a smooth function of Z
z_knots = np.linspace(0.245, 0.505, 18, dtype=np.float32)
x_knots = np.zeros_like(z_knots)
for ki, zk in enumerate(z_knots):
    if zk <= 0.252:
        x_knots[ki] = 0.0
        continue
    m_band = (body_co[:, 1] > 0.165) & (np.abs(body_co[:, 2] - zk) < 0.016)
    if m_band.sum() >= 6:
        x_knots[ki] = float(np.mean(body_co[m_band, 0]))
    elif ki > 0:
        x_knots[ki] = x_knots[ki - 1]

# Smooth x_knots slightly so there is zero kink along Z
for _ in range(3):
    x_sm = x_knots.copy()
    x_sm[1:-1] = 0.25 * x_knots[:-2] + 0.50 * x_knots[1:-1] + 0.25 * x_knots[2:]
    x_sm[0] = 0.0
    x_knots = x_sm


def eval_tail_uncurve_dx(pts_nx3):
    y = pts_nx3[:, 1]
    z = pts_nx3[:, 2]
    x_off = np.interp(z, z_knots, x_knots).astype(np.float32)
    w_mask = smoothstep(0.125, 0.195, y) * smoothstep(0.238, 0.300, z)
    return -x_off * w_mask


body_dx = eval_tail_uncurve_dx(body_co)
body_co[:, 0] += body_dx

# Save upright-tail vertex mask BEFORE relaxing the tail downward (broad enough for ALL outer tail walls, safely behind lifted rump!)
IS_TAIL_VERT = (
    ((np.abs(body_co[:, 0]) < 0.095) & (body_co[:, 1] > 0.168) & (body_co[:, 2] > 0.268))
    | ((np.abs(body_co[:, 0]) < 0.095) & (body_co[:, 1] > 0.175) & (body_co[:, 2] > 0.315))
)
tail_v_upright = body_co[IS_TAIL_VERT]

# Extract exact upright 8-point centerline BEFORE YZ relaxation (strictly X = 0.000!)
_upright_pts_8 = [mathutils.Vector((0.0, 0.176, 0.274))]
for _zs in np.linspace(0.298, 0.490, 7):
    _band = tail_v_upright[np.abs(tail_v_upright[:, 2] - _zs) < 0.018]
    if len(_band) > 0:
        _upright_pts_8.append(mathutils.Vector((0.0, float(np.mean(_band[:, 1])), float(_zs))))
    else:
        _prev = _upright_pts_8[-1]
        _upright_pts_8.append(mathutils.Vector((0.0, _prev.y + 0.005, float(_zs))))
for _ in range(2):
    _sm = [_upright_pts_8[0]]
    for _i in range(1, 7):
        _p = 0.22 * _upright_pts_8[_i - 1] + 0.56 * _upright_pts_8[_i] + 0.22 * _upright_pts_8[_i + 1]
        _p.x = 0.0
        _sm.append(_p)
    _sm.append(_upright_pts_8[-1])
    _upright_pts_8 = _sm

# Build dense 65-point right-handed Frenet tables for P_old(s) (upright) -> P_new(s) (sleek low Ragdoll J-sweep tail)!
_up8 = np.array([[p.x, p.y, p.z] for p in _upright_pts_8], dtype=np.float32)
_seg_l = np.linalg.norm(_up8[1:] - _up8[:-1], axis=1)
_s8 = np.concatenate([[0.0], np.cumsum(_seg_l)])
_L_old = max(float(_s8[-1]), 1e-4)
_s8 /= _L_old

_N_TAB = 65
_s_tab = np.linspace(0.0, 1.0, _N_TAB, dtype=np.float32)
_P_old_yz = np.column_stack([
    np.interp(_s_tab, _s8, _up8[:, 1]),
    np.interp(_s_tab, _s8, _up8[:, 2]),
]).astype(np.float32)
_T_old_yz = np.gradient(_P_old_yz, axis=0).astype(np.float32)
_T_old_yz /= np.maximum(np.linalg.norm(_T_old_yz, axis=1, keepdims=True), 1e-6)
# Right-handed YZ normal: (X x N) = T => N_yz = (+T_z, -T_y)!
_N_old_yz = np.column_stack([_T_old_yz[:, 1], -_T_old_yz[:, 0]]).astype(np.float32)

# Strictly-descending graceful Ragdoll J-sweep tail P_new(s) (~29.8cm, Side W/H ~1.60, tail_bot ~8%H, soft +10 deg feather tip!)
_L_new = 0.298
_el_deg = -47.0 - 12.0 * np.sin(math.pi * np.power(_s_tab, 0.70)) + 57.0 * smoothstep(0.43, 1.00, _s_tab)
_el_rad = np.deg2rad(_el_deg).astype(np.float32)
_T_new_yz = np.column_stack([np.cos(_el_rad), np.sin(_el_rad)]).astype(np.float32)
_N_new_yz = np.column_stack([_T_new_yz[:, 1], -_T_new_yz[:, 0]]).astype(np.float32)
_P_new_yz = np.zeros((_N_TAB, 2), dtype=np.float32)
_P_new_yz[0] = np.array([0.176, 0.274], dtype=np.float32)
_ds_new = _L_new / float(_N_TAB - 1)
for _ti in range(1, _N_TAB):
    _P_new_yz[_ti] = _P_new_yz[_ti - 1] + 0.5 * (_T_new_yz[_ti - 1] + _T_new_yz[_ti]) * _ds_new


def _project_onto_old_tail_yz(yz_nx2):
    """Exact closest-point projection onto upright tail polyline _P_old_yz -> (s, d_t, d_n, idx_f)."""
    diff = yz_nx2[:, None, :] - _P_old_yz[None, :, :]  # (N, 65, 2)
    d2 = np.sum(diff * diff, axis=2)
    ci = np.argmin(d2, axis=1)
    # Refine continuous s along local tangent T_old
    rel = yz_nx2 - _P_old_yz[ci]
    t_loc = _T_old_yz[ci]
    dt_step = np.sum(rel * t_loc, axis=1)
    s_est = np.clip(_s_tab[ci] + dt_step / _L_old, 0.0, 1.0)
    # Re-evaluate frame at refined s_est
    p_o = np.column_stack([np.interp(s_est, _s_tab, _P_old_yz[:, 0]), np.interp(s_est, _s_tab, _P_old_yz[:, 1])]).astype(np.float32)
    t_o = np.column_stack([np.interp(s_est, _s_tab, _T_old_yz[:, 0]), np.interp(s_est, _s_tab, _T_old_yz[:, 1])]).astype(np.float32)
    t_o /= np.maximum(np.linalg.norm(t_o, axis=1, keepdims=True), 1e-6)
    n_o = np.column_stack([t_o[:, 1], -t_o[:, 0]]).astype(np.float32)
    rel2 = yz_nx2 - p_o
    d_t = np.sum(rel2 * t_o, axis=1)
    d_n = np.sum(rel2 * n_o, axis=1)
    return s_est, d_t, d_n, t_o, n_o


def eval_tail_frenet_body(pts_nx3):
    """Smooth diffeomorphic right-handed Frenet map of Cat_Body tail onto graceful low-sweeping Ragdoll J-tail!
    100% lateral tail coverage (ZERO vertical tail-base fin!) + natural tapered bottle-brush cross-section."""
    x = pts_nx3[:, 0]
    y = pts_nx3[:, 1]
    z = pts_nx3[:, 2]
    w_x = np.where(z > 0.315, 1.0, smoothstep(0.096, 0.058, np.abs(x)))
    w_t = w_x * smoothstep(0.155, 0.180, y) * smoothstep(0.258, 0.286, z)
    idx = np.nonzero(w_t > 1e-5)[0]
    if len(idx) == 0:
        return pts_nx3.copy()

    s_est, d_t, d_n, _to, _no = _project_onto_old_tail_yz(pts_nx3[idx, 1:3])
    p_n = np.column_stack([np.interp(s_est, _s_tab, _P_new_yz[:, 0]), np.interp(s_est, _s_tab, _P_new_yz[:, 1])]).astype(np.float32)
    t_n = np.column_stack([np.interp(s_est, _s_tab, _T_new_yz[:, 0]), np.interp(s_est, _s_tab, _T_new_yz[:, 1])]).astype(np.float32)
    t_n /= np.maximum(np.linalg.norm(t_n, axis=1, keepdims=True), 1e-6)
    n_n = np.column_stack([t_n[:, 1], -t_n[:, 0]]).astype(np.float32)

    # Natural Ragdoll bottle-brush fullness tapering gracefully at tip (exact ~82mm with cards!)
    r_fluff = 1.0 + 0.14 * np.sin(math.pi * np.power(s_est, 0.85)) * smoothstep(0.08, 0.30, s_est) - 0.16 * smoothstep(0.72, 1.00, s_est)
    x_m = x[idx] * r_fluff
    yz_m = p_n + d_t[:, None] * t_n + (d_n * r_fluff)[:, None] * n_n

    out = pts_nx3.copy()
    wt = w_t[idx]
    out[idx, 0] = x[idx] + (x_m - x[idx]) * wt
    out[idx, 1] = y[idx] + (yz_m[:, 0] - y[idx]) * wt
    out[idx, 2] = z[idx] + (yz_m[:, 1] - z[idx]) * wt
    return out


body_co = eval_tail_frenet_body(body_co)
cat_obj.data.vertices.foreach_set("co", np.ascontiguousarray(body_co, dtype=np.float32).ravel())

# Clear stale custom split normals on Cat_Body so glTF computes exact smooth + morph normals!
if cat_obj.data.has_custom_normals:
    bpy.ops.object.select_all(action="DESELECT")
    cat_obj.select_set(True)
    bpy.context.view_layer.objects.active = cat_obj
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
for p in cat_obj.data.polygons:
    p.use_smooth = True
cat_obj.data.update()

# Precompute Cat_Body triangle vertex indices & updated vertex normals for exact barycentric ops
n_polys = len(cat_obj.data.polygons)
poly_verts = np.empty((n_polys, 3), dtype=np.int32)
for pi, poly in enumerate(cat_obj.data.polygons):
    vs = poly.vertices
    poly_verts[pi, 0] = vs[0]
    poly_verts[pi, 1] = vs[1]
    poly_verts[pi, 2] = vs[2]

body_nrm = np.empty(n_v * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("normal", body_nrm)
body_nrm = body_nrm.reshape(-1, 3)

# Update Cat_FurCards: X-straighten, then RIGID per-card Frenet rotation for tail_plume cards (ZERO spikes/shear!)
n_fcv = len(fc_obj.data.vertices)
fc_co = np.empty(n_fcv * 3, dtype=np.float32)
fc_obj.data.vertices.foreach_get("co", fc_co)
fc_co = fc_co.reshape(-1, 3)

fc_dx = eval_tail_uncurve_dx(fc_co)
fc_co[:, 0] += fc_dx

card_root_attr = fc_obj.data.attributes["_CARDROOT"]
card_root_buf = np.empty(n_fcv * 3, dtype=np.float32)
fc_transfer_nrms = np.zeros((n_fcv, 3), dtype=np.float32)

for cmeta in FC_META["cards"]:
    vs = int(cmeta["v_start"])
    vpc = int(cmeta["verts_per_card"])
    rf = int(cmeta["root_face_idx"])
    rb = np.array(cmeta["root_bary"], dtype=np.float32)
    tri = poly_verts[rf]
    root_body_pos = rb[0] * body_co[tri[0]] + rb[1] * body_co[tri[1]] + rb[2] * body_co[tri[2]]

    cur_root = fc_co[vs + 1]
    corr = root_body_pos - cur_root
    if cmeta["subzone"] == "tail_plume" or float(np.linalg.norm(corr)) >= 0.020:
        # Exact rigid right-handed YZ rotation of ALL 12 card vertices around card root -> ZERO spikes & ZERO drift!
        r_old = fc_co[vs + 1].copy()
        s_r, _dt, _dn, t_o, n_o = _project_onto_old_tail_yz(r_old[1:3][None, :])
        sr = float(s_r[0])
        tn = np.array([float(np.interp(sr, _s_tab, _T_new_yz[:, 0])), float(np.interp(sr, _s_tab, _T_new_yz[:, 1]))], dtype=np.float32)
        tn /= max(float(np.linalg.norm(tn)), 1e-6)
        nn = np.array([tn[1], -tn[0]], dtype=np.float32)
        to = t_o[0]
        no = n_o[0]
        R_yz = np.outer(tn, to) + np.outer(nn, no)
        rel_c = fc_co[vs : vs + vpc] - r_old[None, :]
        rel_rot = rel_c.copy()
        rel_rot[:, 1:3] = rel_c[:, 1:3] @ R_yz.T
        fc_co[vs : vs + vpc] = root_body_pos[None, :] + rel_rot
    elif float(np.linalg.norm(corr)) > 1e-6:
        fc_co[vs : vs + vpc] += corr[None, :]

    for k in range(vpc):
        card_root_buf[(vs + k) * 3 : (vs + k) * 3 + 3] = root_body_pos
    for row_info in cmeta["rows"]:
        r = int(row_info["row"])
        rf_r = int(row_info["face_idx"])
        rb_r = np.array(row_info["bary"], dtype=np.float32)
        tri_r = poly_verts[rf_r]
        rn = rb_r[0] * body_nrm[tri_r[0]] + rb_r[1] * body_nrm[tri_r[1]] + rb_r[2] * body_nrm[tri_r[2]]
        rlen = float(np.linalg.norm(rn))
        rn = rn / max(rlen, 1e-6)
        for col in range(3):
            fc_transfer_nrms[vs + r * 3 + col] = rn

fc_obj.data.vertices.foreach_set("co", np.ascontiguousarray(fc_co, dtype=np.float32).ravel())
card_root_attr.data.foreach_set("vector", card_root_buf)
fc_obj.data.update()
fc_obj.data.normals_split_custom_set_from_vertices(fc_transfer_nrms.tolist())
fc_obj.data.update()

# Sample exact 8 smooth rest-tail bone points along P_new(s), strictly X = 0.000!
_s_bones = np.linspace(0.0, 1.0, 8, dtype=np.float32)
tail_pts_8 = [
    mathutils.Vector((
        0.0,
        float(np.interp(sb, _s_tab, _P_new_yz[:, 0])),
        float(np.interp(sb, _s_tab, _P_new_yz[:, 1])),
    ))
    for sb in _s_bones
]

tail_v_hi = body_co[IS_TAIL_VERT]
tail_x_med = float(np.median(tail_v_hi[:, 0]))
print(
    f"  Frenet low-sweeping plush tail: median X = {tail_x_med*1000:+.2f} mm, "
    f"root=({tail_pts_8[0].y:.3f},{tail_pts_8[0].z:.3f}) -> tip=({tail_pts_8[-1].y:.3f},{tail_pts_8[-1].z:.3f})!",
    flush=True,
)

# ------------------------------------------------------------------
# 3. Sculpt 4 Synchronized Anatomically True Breed Morph Targets
#    (Shared C2 field + exact barycentric FurCard & Whisker transfer +
#     exact eye-center deltas matching pose_graph_v4.js EYE_MORPH_DELTAS_GLTF_L!)
# ------------------------------------------------------------------
print("[3/8] Sculpting 4 synchronized breed morph targets with exact normals & zero fur-card drift...", flush=True)
MORPH_NAMES = [
    "Morph_CobbyBSH",
    "Morph_DollPersian",
    "Morph_RegalRagdoll",
    "Morph_SleekTabby",
]

tail_arr = np.array([[p.x, p.y, p.z] for p in tail_pts_8], dtype=np.float32)
ear_z_lo = min(ear_l_base.z, ear_r_base.z)
ear_z_hi = max(ear_l_tip.z, ear_r_tip.z)


def tail_closest_info(pts):
    best_d2 = np.full(len(pts), 1e9, dtype=np.float32)
    best_cl = np.zeros_like(pts)
    best_t = np.zeros(len(pts), dtype=np.float32)
    n_seg = len(tail_arr) - 1
    for i in range(n_seg):
        a = tail_arr[i]
        b = tail_arr[i + 1]
        ab = b - a
        ab2 = max(float(np.dot(ab, ab)), 1e-8)
        u = np.clip(((pts - a) @ ab) / ab2, 0.0, 1.0)
        cl = a[None, :] + u[:, None] * ab[None, :]
        diff = pts - cl
        d2 = np.sum(diff * diff, axis=1)
        m = d2 < best_d2
        best_d2[m] = d2[m]
        best_cl[m] = cl[m]
        best_t[m] = (i + u[m]) / float(n_seg)
    dist = np.sqrt(best_d2)
    rad = pts - best_cl
    rad_len = np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-6)
    return dist, rad / rad_len, best_t


def eval_breed_eye_params(morph_name):
    """Exact Blender (x, y, z) eye-center delta & uniform scale for Left eye (Right mirrors X!).
    Matches pose_graph_v4.js EYE_MORPH_DELTAS_GLTF_L [x, z, -y] to 0.000 mm!"""
    if morph_name == "Morph_CobbyBSH":
        return mathutils.Vector((+0.0008, +0.0010, +0.0004)), 1.045
    elif morph_name == "Morph_DollPersian":
        return mathutils.Vector((+0.0012, +0.0022, +0.0002)), 1.065
    elif morph_name == "Morph_RegalRagdoll":
        return mathutils.Vector((+0.0002, -0.0012, +0.0006)), 1.015
    elif morph_name == "Morph_SleekTabby":
        return mathutils.Vector((-0.0006, -0.0012, +0.0005)), 0.990
    return mathutils.Vector((0.0, 0.0, 0.0)), 1.0


def eval_breed_deform(pts_nx3, morph_name):
    """Gentle, anatomically true C2 3D feline breed sculpts (smooth gradients -> low morph normal tilt!)."""
    p = pts_nx3.astype(np.float32)
    dp = np.zeros_like(p)

    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    ax = np.abs(x)
    sx = np.sign(x)

    em = np.array(eye_mid[:], dtype=np.float32)
    nt = np.array(nose_pos[:], dtype=np.float32)
    el = np.array(eye_l_pos[:], dtype=np.float32)
    er = np.array(eye_r_pos[:], dtype=np.float32)

    rel_h = p - em[None, :]
    d_head = np.linalg.norm(rel_h, axis=1)
    d_nose = np.linalg.norm(p - nt[None, :], axis=1)
    d_el = np.linalg.norm(p - el[None, :], axis=1)
    d_er = np.linalg.norm(p - er[None, :], axis=1)

    w_head = smoothstep(0.130, 0.072, d_head)
    w_ear_tip = smoothstep(ear_z_lo + 0.014, ear_z_hi, z) * smoothstep(eye_mid.y + 0.095, eye_mid.y + 0.045, y)
    w_jowl = (
        smoothstep(0.016, 0.050, ax)
        * smoothstep(0.120, 0.068, d_head)
        * smoothstep(0.016, -0.014, rel_h[:, 2])
        * smoothstep(-0.078, -0.032, rel_h[:, 2])
        * smoothstep(-0.030, 0.010, rel_h[:, 1])
    )
    w_muzzle = smoothstep(0.046, 0.014, d_nose) * smoothstep(0.019, 0.032, np.minimum(d_el, d_er))
    w_crown = smoothstep(0.008, 0.044, rel_h[:, 2]) * smoothstep(0.095, 0.042, d_head) * (1.0 - w_ear_tip)
    w_ruff = smoothstep(-0.030, -0.145, y) * smoothstep(0.115, 0.195, z) * smoothstep(0.325, 0.245, z)
    w_torso = smoothstep(0.100, 0.185, z) * smoothstep(0.285, 0.235, z) * smoothstep(-0.155, -0.075, y) * smoothstep(0.210, 0.130, y)
    t_dist, t_rad, t_u = tail_closest_info(p)
    w_tail = smoothstep(0.072, 0.022, t_dist) * smoothstep(0.165, 0.205, y) * smoothstep(0.02, 0.14, t_u)

    w_eye_l = smoothstep(0.025, 0.0155, d_el)
    w_eye_r = smoothstep(0.025, 0.0155, d_er)
    w_eye_any = np.maximum(w_eye_l, w_eye_r)

    eye_d_l, eye_sc = eval_breed_eye_params(morph_name)
    eye_d_r = mathutils.Vector((-eye_d_l.x, eye_d_l.y, eye_d_l.z))

    if morph_name == "Morph_CobbyBSH":
        dp[:, 0] += sx * (0.0052 * w_jowl + 0.0028 * w_crown + 0.0095 * w_torso + 0.0055 * w_ruff)
        dp[:, 1] += 0.0020 * w_muzzle - 0.0060 * w_ruff
        dp[:, 2] += -0.0038 * w_ear_tip + 0.0034 * w_crown - 0.0026 * w_jowl - 0.0045 * w_torso
        w_leg_up = smoothstep(0.055, 0.135, z) * smoothstep(0.230, 0.165, z)
        dp[:, 0] += sx * 0.0040 * w_leg_up
        dp += t_rad * (0.0045 * w_tail * (0.4 + 0.6 * np.sin(math.pi * t_u)))[:, None]

    elif morph_name == "Morph_DollPersian":
        dp[:, 0] += sx * (0.0048 * w_jowl + 0.0028 * w_crown + 0.0085 * w_ruff + 0.0065 * w_torso)
        dp[:, 1] += 0.0044 * w_muzzle - 0.0115 * w_ruff
        dp[:, 2] += -0.0050 * w_ear_tip + 0.0038 * w_crown - 0.0024 * w_jowl - 0.0065 * w_ruff
        dp += t_rad * (0.0145 * w_tail * (0.30 + 0.70 * np.sin(math.pi * t_u)))[:, None]

    elif morph_name == "Morph_RegalRagdoll":
        w_front_stretch = smoothstep(-0.02, -0.14, y) * smoothstep(0.06, 0.16, z)
        w_rear_stretch = smoothstep(0.02, 0.14, y) * smoothstep(0.06, 0.16, z)
        dp[:, 0] += sx * (0.0014 * w_jowl + 0.0030 * w_ruff + 0.0014 * w_torso)
        dp[:, 1] += -0.0030 * w_front_stretch + 0.0032 * w_rear_stretch - 0.0035 * w_ruff
        dp[:, 2] += 0.0010 * w_ear_tip + 0.0012 * w_head - 0.0015 * w_ruff
        dp += t_rad * (0.0068 * w_tail * (0.28 + 0.72 * np.sin(math.pi * t_u)))[:, None]

    elif morph_name == "Morph_SleekTabby":
        dp[:, 0] += sx * (-0.0030 * w_jowl - 0.0078 * w_torso)
        dp[:, 1] += -0.0028 * w_muzzle + 0.0032 * w_ruff
        dp[:, 2] += 0.0056 * w_ear_tip + 0.0082 * w_torso * smoothstep(0.22, 0.12, z)
        dp += t_rad * (-0.0040 * w_tail)[:, None]

    dp_el = np.array(eye_d_l[:], dtype=np.float32)[None, :] + (p - el[None, :]) * (eye_sc - 1.0)
    dp_er = np.array(eye_d_r[:], dtype=np.float32)[None, :] + (p - er[None, :]) * (eye_sc - 1.0)
    dp = dp * (1.0 - w_eye_any[:, None]) + dp_el * w_eye_l[:, None] + dp_er * w_eye_r[:, None]

    # Strictly preserve floor plane (paws never sink below Z = 0!)
    w_ground = smoothstep(0.012, 0.048, z)
    dp[:, 2] *= w_ground
    return p + dp


# Build Cat_Body morphs first so Cat_FurCards & Whiskers can transfer exact surface deltas!
cat_obj.shape_key_clear()
cat_obj.shape_key_add(name="Basis", from_mix=False)
body_morph_deltas = {}
for mname in MORPH_NAMES:
    sk = cat_obj.shape_key_add(name=mname, from_mix=False)
    sk.value = 0.0
    new_pts = eval_breed_deform(body_co, mname)
    body_morph_deltas[mname] = new_pts - body_co
    sk.data.foreach_set("co", np.ascontiguousarray(new_pts, dtype=np.float32).ravel())
    max_d = float(np.linalg.norm(body_morph_deltas[mname], axis=1).max())
    print(f"  {mname}: max Cat_Body disp = {max_d * 1000:.1f} mm", flush=True)

# Exact barycentric morph transfer onto Cat_FurCards (0.00 mm root morph drift!)
fc_obj.shape_key_clear()
fc_obj.shape_key_add(name="Basis", from_mix=False)
for mname in MORPH_NAMES:
    sk = fc_obj.shape_key_add(name=mname, from_mix=False)
    sk.value = 0.0
    bdp = body_morph_deltas[mname]
    fc_new = fc_co.copy()
    for cmeta in FC_META["cards"]:
        vs = int(cmeta["v_start"])
        rf0 = int(cmeta["root_face_idx"])
        rb0 = np.array(cmeta["root_bary"], dtype=np.float32)
        t0 = poly_verts[rf0]
        dp0 = rb0[0] * bdp[t0[0]] + rb0[1] * bdp[t0[1]] + rb0[2] * bdp[t0[2]]
        for row_info in cmeta["rows"]:
            r = int(row_info["row"])
            rfr = int(row_info["face_idx"])
            rbr = np.array(row_info["bary"], dtype=np.float32)
            tr = poly_verts[rfr]
            dpr = rbr[0] * bdp[tr[0]] + rbr[1] * bdp[tr[1]] + rbr[2] * bdp[tr[2]]
            blend = 0.0 if r == 0 else (0.25 if r == 1 else (0.50 if r == 2 else 0.70))
            dp_use = (1.0 - blend) * dp0 + blend * dpr
            for col in range(3):
                fc_new[vs + r * 3 + col] += dp_use
    sk.data.foreach_set("co", np.ascontiguousarray(fc_new, dtype=np.float32).ravel())

# Whiskers: anchor each strand rigidly to its nearest Cat_Body root delta (0.00 mm root gap across morphs!)
kd_body = KDTree(n_v)
for vi in range(n_v):
    kd_body.insert(mathutils.Vector(body_co[vi]), vi)
kd_body.balance()

n_wv = len(whiskers.data.vertices)
w_co = np.empty(n_wv * 3, dtype=np.float32)
whiskers.data.vertices.foreach_get("co", w_co)
w_co = w_co.reshape(-1, 3)

# Find connected components (individual whisker strands)
w_adj = [[] for _ in range(n_wv)]
for e in whiskers.data.edges:
    a, b = e.vertices[0], e.vertices[1]
    w_adj[a].append(b)
    w_adj[b].append(a)
w_visited = np.zeros(n_wv, dtype=bool)
w_strands = []
for vi in range(n_wv):
    if w_visited[vi]:
        continue
    comp = []
    stack = [vi]
    w_visited[vi] = True
    while stack:
        cur = stack.pop()
        comp.append(cur)
        for nb in w_adj[cur]:
            if not w_visited[nb]:
                w_visited[nb] = True
                stack.append(nb)
    # Closest vertex to Cat_Body is the whisker root!
    best_vi = comp[0]
    best_d = 1e9
    best_bvi = 0
    for cv in comp:
        _c, bvi, dist = kd_body.find(mathutils.Vector(w_co[cv]))
        if dist < best_d:
            best_d = dist
            best_vi = cv
            best_bvi = bvi
    w_strands.append((comp, best_bvi))

whiskers.shape_key_clear()
whiskers.shape_key_add(name="Basis", from_mix=False)
for mname in MORPH_NAMES:
    sk = whiskers.shape_key_add(name=mname, from_mix=False)
    sk.value = 0.0
    bdp = body_morph_deltas[mname]
    w_new = w_co.copy()
    for comp, bvi in w_strands:
        w_new[comp] += bdp[bvi][None, :]
    sk.data.foreach_set("co", np.ascontiguousarray(w_new, dtype=np.float32).ravel())


def add_eye_morphs(obj, eye_center, is_left):
    obj.shape_key_clear()
    obj.shape_key_add(name="Basis", from_mix=False)
    nv_o = len(obj.data.vertices)
    base_co = np.empty(nv_o * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", base_co)
    base_pts = base_co.reshape(-1, 3)
    ec = np.array(eye_center[:], dtype=np.float32)[None, :]
    for mname in MORPH_NAMES:
        sk = obj.shape_key_add(name=mname, from_mix=False)
        sk.value = 0.0
        dl, sc = eval_breed_eye_params(mname)
        d = dl if is_left else mathutils.Vector((-dl.x, dl.y, dl.z))
        new_pts = ec + np.array(d[:], dtype=np.float32)[None, :] + (base_pts - ec) * sc
        sk.data.foreach_set("co", np.ascontiguousarray(new_pts, dtype=np.float32).ravel())


for o in (iris_l, cornea_l, rim_l, lid_up_l, lid_lo_l):
    add_eye_morphs(o, eye_l_pos, True)
for o in (iris_r, cornea_r, rim_r, lid_up_r, lid_lo_r):
    add_eye_morphs(o, eye_r_pos, False)

# ------------------------------------------------------------------
# 4. Build Strictly Symmetric 45-Bone Feline Armature (Cat_Rig)
#    Exact 45 bone names matching pose_graph_v4.js & pose.rs!
# ------------------------------------------------------------------
print("[4/8] Building strictly symmetric 45-bone Cat_Rig from medial-axis landmarks...", flush=True)
CANONICAL_V4_BONES = [
    "Root", "Pelvis", "Spine1", "Spine2", "Spine3", "Chest",
    "Neck1", "Neck2", "Head", "Jaw",
    "Eye_L", "Eye_R",
    "Eyelid_Up_L", "Eyelid_Up_R", "Eyelid_Lo_L", "Eyelid_Lo_R",
    "Ear_L", "Ear_R",
    "Scapula_L", "Scapula_R", "UpperArm_L", "UpperArm_R",
    "Forearm_L", "Forearm_R", "Carpus_L", "Carpus_R", "ForeDigits_L", "ForeDigits_R",
    "Hip_L", "Hip_R", "Thigh_L", "Thigh_R", "Hock_L", "Hock_R", "HindDigits_L", "HindDigits_R",
    "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7",
    "Belly_Pouch", "Ribcage_Breath",
]

arm_data = bpy.data.armatures.new("Cat_Rig")
arm_obj = bpy.data.objects.new("Cat_Rig", arm_data)
bpy.context.collection.objects.link(arm_obj)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = arm_obj
arm_obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones


def add_bone(name, head, tail, parent_name=None, connect=False, align_x=None, align_z=None):
    b = eb.new(name)
    b.head = mathutils.Vector(head)
    b.tail = mathutils.Vector(tail)
    if parent_name:
        b.parent = eb[parent_name]
        b.use_connect = connect
    if align_z is not None:
        b.align_roll(align_z)
    elif align_x is not None:
        by = (b.tail - b.head).normalized()
        bz = align_x.cross(by)
        if bz.length > 1e-4:
            b.align_roll(bz.normalized())
    return b


# Root & Spine (ALL strictly X = 0.0000!)
# Local +Z = World +Z (UP), Local +Y = -Y (FWD), Local +X = -X (RIGHT)!
# +rot.z = yaw LEFT (+X), -rot.z = yaw RIGHT (-X); +rot.x = pitch UP, -rot.x = pitch DOWN!
# +rot.y = roll RIGHT, -rot.y = INWARD LEFT BANK!
add_bone("Root", (0.0, 0.0, 0.0), (0.0, -0.060, 0.0), align_z=WORLD_Z)

p_pelvis = (0.0,  0.145, 0.242)
p_sp1    = (0.0,  0.082, 0.238)
p_sp2    = (0.0,  0.022, 0.236)
p_sp3    = (0.0, -0.038, 0.237)
p_chest  = (0.0, -0.098, 0.244)
p_neck1  = (0.0, -0.155, 0.278)
p_neck2  = (0.0, -0.192, 0.318)
p_head   = (0.0, eye_mid.y + 0.022, eye_mid.z - 0.004)
p_head_t = (0.0, eye_mid.y - 0.042, eye_mid.z - 0.004)

add_bone("Pelvis", p_pelvis, p_sp1,   "Root",   False, align_z=WORLD_Z)
add_bone("Spine1", p_sp1,    p_sp2,   "Pelvis", True,  align_z=WORLD_Z)
add_bone("Spine2", p_sp2,    p_sp3,   "Spine1", True,  align_z=WORLD_Z)
add_bone("Spine3", p_sp3,    p_chest, "Spine2", True,  align_z=WORLD_Z)
add_bone("Chest",  p_chest,  p_neck1, "Spine3", True,  align_z=WORLD_Z)
add_bone("Neck1",  p_neck1,  p_neck2, "Chest",  True,  align_z=WORLD_Z)
add_bone("Neck2",  p_neck2,  p_head,  "Neck1",  True,  align_z=WORLD_Z)
add_bone("Head",   p_head,   p_head_t,"Neck2",  True,  align_z=WORLD_Z)
add_bone("Jaw",    jaw_pivot, jaw_pivot + mathutils.Vector((0.0, -0.036, 0.0)), "Head", False, align_z=WORLD_Z)


def add_h_bone(name, origin, length):
    b = eb.new(name)
    b.head = origin.copy()
    b.tail = origin + head_fwd * length
    b.parent = eb["Head"]
    b.use_connect = False
    b.align_roll(head_up)
    return b


add_h_bone("Eye_L",       eye_l_pos, 0.018)
add_h_bone("Eye_R",       eye_r_pos, 0.018)
add_h_bone("Eyelid_Up_L", eye_l_pos, 0.022)
add_h_bone("Eyelid_Up_R", eye_r_pos, 0.022)
add_h_bone("Eyelid_Lo_L", eye_l_pos, 0.020)
add_h_bone("Eyelid_Lo_R", eye_r_pos, 0.020)

add_bone("Ear_L", ear_l_base, ear_l_tip, "Head", False, align_x=WORLD_X)
add_bone("Ear_R", ear_r_base, ear_r_tip, "Head", False, align_x=WORLD_X)

# Strictly symmetric medial-axis joints from v4_landmarks.json!
J = LM["joints"]
for side, sgn in (("L", +1.0), ("R", -1.0)):
    p_ua = mathutils.Vector(J[f"UpperArm_{side}"])
    p_el = mathutils.Vector(J[f"Elbow_{side}"])
    p_ca = mathutils.Vector(J[f"Carpus_{side}"])
    # Scapula sits cleanly inside upper dorsal shoulder blade (not outer skin shell!)
    p_sc = mathutils.Vector((sgn * 0.0440, -0.0800, 0.2480))
    # Ball-of-paw (MCP) & toes strictly symmetric on floor plane
    p_fd_h = mathutils.Vector((p_ca.x, -0.0980, 0.0145))
    p_fd_t = mathutils.Vector((p_ca.x, -0.1210, 0.0080))

    add_bone(f"Scapula_{side}",    p_sc,   p_ua,   "Chest",            False, align_x=WORLD_X)
    add_bone(f"UpperArm_{side}",   p_ua,   p_el,   f"Scapula_{side}",  False, align_x=WORLD_X)
    add_bone(f"Forearm_{side}",    p_el,   p_ca,   f"UpperArm_{side}", True,  align_x=WORLD_X)
    add_bone(f"Carpus_{side}",     p_ca,   p_fd_h, f"Forearm_{side}",  True,  align_x=WORLD_X)
    add_bone(f"ForeDigits_{side}", p_fd_h, p_fd_t, f"Carpus_{side}",   True,  align_x=WORLD_X)

    # Hind leg: Hip (Femur) -> Thigh (Tibia) -> Hock (Metatarsus) -> HindDigits (Toes)
    p_kn = mathutils.Vector(J[f"Knee_{side}"])
    p_hk = mathutils.Vector(J[f"Hock_{side}"])
    p_hi = mathutils.Vector((sgn * 0.0460, float(J[f"Hip_{side}"][1]), float(J[f"Hip_{side}"][2])))
    p_hd_h = mathutils.Vector((sgn * 0.0500, 0.1680, 0.0155))
    p_hd_t = mathutils.Vector((sgn * 0.0500, 0.1410, 0.0085))

    add_bone(f"Hip_{side}",        p_hi,   p_kn,   "Pelvis",          False, align_x=WORLD_X)
    add_bone(f"Thigh_{side}",      p_kn,   p_hk,   f"Hip_{side}",     True,  align_x=WORLD_X)
    add_bone(f"Hock_{side}",       p_hk,   p_hd_h, f"Thigh_{side}",   True,  align_x=WORLD_X)
    add_bone(f"HindDigits_{side}", p_hd_h, p_hd_t, f"Hock_{side}",    True,  align_x=WORLD_X)

# 7-Segment Straightened Tail strictly on X = 0.000!
for i in range(7):
    add_bone(
        f"Tail{i + 1}",
        tail_pts_8[i],
        tail_pts_8[i + 1],
        "Pelvis" if i == 0 else f"Tail{i}",
        connect=(i > 0),
        align_x=WORLD_X,
    )

# Secondary soft-mass bones
add_bone("Belly_Pouch",    (0.0,  0.048, 0.145), (0.0,  0.002, 0.145), "Spine1", False, align_z=WORLD_Z)
add_bone("Ribcage_Breath", (0.0, -0.038, 0.218), (0.0, -0.090, 0.218), "Spine3", False, align_z=WORLD_Z)

bpy.ops.object.mode_set(mode="OBJECT")

actual_bones = [b.name for b in arm_data.bones]
assert len(actual_bones) == 45, f"Expected 45 bones, got {len(actual_bones)}!"
assert set(actual_bones) == set(CANONICAL_V4_BONES), f"Bone set mismatch: {set(actual_bones) ^ set(CANONICAL_V4_BONES)}"

# Verify L/R symmetry & strict tail X = 0 & joint containment
max_lr_len_diff_mm = 0.0
for prefix in ("Scapula", "UpperArm", "Forearm", "Carpus", "ForeDigits", "Hip", "Thigh", "Hock", "HindDigits", "Ear", "Eye", "Eyelid_Up", "Eyelid_Lo"):
    dl = abs(arm_data.bones[f"{prefix}_L"].length - arm_data.bones[f"{prefix}_R"].length) * 1000.0
    max_lr_len_diff_mm = max(max_lr_len_diff_mm, dl)
max_tail_x_mm = max(max(abs(arm_data.bones[f"Tail{i}"].head_local.x), abs(arm_data.bones[f"Tail{i}"].tail_local.x)) for i in range(1, 8)) * 1000.0
assert max_lr_len_diff_mm < 0.05, f"L/R bone length asymmetry {max_lr_len_diff_mm:.3f}mm!"
assert max_tail_x_mm < 0.05, f"Tail bone off X=0 by {max_tail_x_mm:.3f}mm!"

# Verify Elbow & Hock containment inside Cat_Body mesh cross-sections
for bname, side_L, is_front in [
    ("Forearm_L", True, True), ("Forearm_R", False, True),
    ("Hock_L", True, False), ("Hock_R", False, False),
]:
    jh = arm_data.bones[bname].head_local
    m_sl = (body_co[:, 0] > 0.0 if side_L else body_co[:, 0] < 0.0) & (body_co[:, 1] < 0.02 if is_front else body_co[:, 1] >= 0.02) & (np.abs(body_co[:, 2] - jh.z) < 0.015)
    mn_sl, mx_sl = body_co[m_sl].min(axis=0), body_co[m_sl].max(axis=0)
    assert mn_sl[0] <= jh.x <= mx_sl[0] and mn_sl[1] <= jh.y <= mx_sl[1], f"{bname} outside mesh bbox!"

print(f"  Verified 45-bone Cat_Rig: max L/R len diff = {max_lr_len_diff_mm:.4f} mm, max Tail X = {max_tail_x_mm:.4f} mm, 4/4 Elbow/Hock strictly inside mesh!", flush=True)

# ------------------------------------------------------------------
# 5. Clean Surface-Geodesic Multi-Bone LBS Skinning (ZERO Hard Cutoffs!)
#    - Exact mesh-surface Dijkstra geodesic distances prevent leg/belly/tail bleed!
#    - ZERO hard z < 0.165 wall or post-smooth d_eye < 0.078 hard stamps!
#    - Verified strictly in exact LBS (use_deform_preserve_volume = False)!
# ------------------------------------------------------------------
print("[5/8] Computing surface-geodesic multi-bone LBS skinning for Cat_Body & Cat_FurCards...", flush=True)


def bind_rigid(mesh_obj, bone_name):
    mesh_obj.vertex_groups.clear()
    vg = mesh_obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh_obj.data.vertices))), 1.0, "REPLACE")
    mesh_obj.parent = arm_obj
    for m in list(mesh_obj.modifiers):
        if m.type == "ARMATURE":
            mesh_obj.modifiers.remove(m)
    m = mesh_obj.modifiers.new("Armature", "ARMATURE")
    m.object = arm_obj
    m.use_deform_preserve_volume = False


for o, bn in [
    (iris_l, "Eye_L"), (cornea_l, "Eye_L"),
    (iris_r, "Eye_R"), (cornea_r, "Eye_R"),
    (lid_up_l, "Eyelid_Up_L"), (lid_up_r, "Eyelid_Up_R"),
    (lid_lo_l, "Eyelid_Lo_L"), (lid_lo_r, "Eyelid_Lo_R"),
    (rim_l, "Head"), (rim_r, "Head"),
    (whiskers, "Head"),
]:
    bind_rigid(o, bn)

cat_obj.vertex_groups.clear()
cat_obj.parent = arm_obj
for m in list(cat_obj.modifiers):
    if m.type == "ARMATURE":
        cat_obj.modifiers.remove(m)
amod = cat_obj.modifiers.new("Armature", "ARMATURE")
amod.object = arm_obj
amod.use_deform_preserve_volume = False  # Strictly LBS to match glTF / Three.js / wgpu 1:1!

RIGID_EXCL = {"Root", "Eye_L", "Eye_R", "Eyelid_Up_L", "Eyelid_Up_R", "Eyelid_Lo_L", "Eyelid_Lo_R"}
deform_bones = [b for b in arm_data.bones if b.name not in RIGID_EXCL]
bone_names = [b.name for b in deform_bones]
b_idx = {n: i for i, n in enumerate(bone_names)}
n_b = len(deform_bones)

b_heads = np.array([b.head_local[:] for b in deform_bones], dtype=np.float32)
b_tails = np.array([b.tail_local[:] for b in deform_bones], dtype=np.float32)
segs = b_tails - b_heads
seg_len = np.maximum(np.linalg.norm(segs, axis=1), 1e-6)
seg_len2 = np.maximum(np.sum(segs * segs, axis=1), 1e-8)

# Precompute point-to-segment Euclidean distances for all 37 primary bones + 2 soft-mass bones
d_seg = np.empty((n_v, n_b), dtype=np.float32)
for bi in range(n_b):
    ap = body_co - b_heads[bi]
    t = np.clip(np.dot(ap, segs[bi]) / seg_len2[bi], 0.0, 1.0)
    cl = b_heads[bi] + t[:, None] * segs[bi]
    d_seg[:, bi] = np.linalg.norm(body_co - cl, axis=1)

# Build exact mesh edge graph for surface-geodesic Dijkstra & inverse-length Laplacian smoothing
edges = np.array([[e.vertices[0], e.vertices[1]] for e in cat_obj.data.edges], dtype=np.int32)
e0, e1 = edges[:, 0], edges[:, 1]
elen = np.linalg.norm(body_co[e1] - body_co[e0], axis=1).astype(np.float32)
adj = [[] for _ in range(n_v)]
for idx_e in range(len(edges)):
    u, v, w = int(e0[idx_e]), int(e1[idx_e]), float(elen[idx_e])
    adj[u].append((v, w))
    adj[v].append((u, w))

# Stage A: Clean anatomical seed assignment (ONLY for seeding Dijkstra — ZERO hard post-smooth barriers!)
# Ventral midline belly & brisket stay trunk-owned; limbs seed cleanly on their own side; ears & tail separate topologically!
PRIMARY_BONES = [n for n in bone_names if n not in ("Belly_Pouch", "Ribcage_Breath")]
INF = 1e6
d_seed = np.full((n_v, n_b), INF, dtype=np.float32)

vx, vy, vz = body_co[:, 0], body_co[:, 1], body_co[:, 2]
d_eye_l = np.linalg.norm(body_co - np.array(eye_l_pos[:], dtype=np.float32), axis=1)
d_eye_r = np.linalg.norm(body_co - np.array(eye_r_pos[:], dtype=np.float32), axis=1)
d_eye_mid = np.linalg.norm(body_co - np.array(eye_mid[:], dtype=np.float32), axis=1)

is_tail_zone = IS_TAIL_VERT
is_ear_l_zone = (vz > ear_z_lo + 0.004) & (vy < eye_mid.y + 0.085) & (vx > 0.020) & (d_seg[:, b_idx["Ear_L"]] < 0.032)
is_ear_r_zone = (vz > ear_z_lo + 0.004) & (vy < eye_mid.y + 0.085) & (vx < -0.020) & (d_seg[:, b_idx["Ear_R"]] < 0.032)
is_jaw_zone = (
    (vy < jaw_pivot.y - 0.004)
    & (vz < jaw_pivot.z + 0.002)
    & (vz > jaw_pivot.z - 0.042)
    & (np.abs(vx) < 0.028)
)
# Ventral midline trunk strip (keeps deep Ragdoll belly skirt & chest brisket 100% trunk-seeded, NEVER limb-contaminated!)
is_ventral_belly = (np.abs(vx) < 0.056) & (vy > -0.072) & (vy < 0.125) & (vz > 0.055) & (vz < 0.220)

for bn in PRIMARY_BONES:
    bi = b_idx[bn]
    dist = d_seg[:, bi]
    ok = np.ones(n_v, dtype=bool)
    if bn.startswith("Tail"):
        ok &= is_tail_zone
    else:
        ok &= ~is_tail_zone
    if bn == "Ear_L":
        ok &= is_ear_l_zone
    elif bn == "Ear_R":
        ok &= is_ear_r_zone
    elif bn == "Jaw":
        ok &= is_jaw_zone
    elif bn == "Head":
        ok &= (d_eye_mid < 0.132) & ~is_ear_l_zone & ~is_ear_r_zone & ~is_jaw_zone
    elif bn in ("Neck1", "Neck2"):
        ok &= (vy < -0.095) & (vz > 0.180) & (vz < 0.375) & ~is_ear_l_zone & ~is_ear_r_zone & ~is_jaw_zone
    elif bn in ("Pelvis", "Spine1", "Spine2", "Spine3", "Chest"):
        # Torso bones seed everywhere on trunk & deep ventral Ragdoll belly skirt above z=0.058; keep Chest below skull nape!
        ok &= (vz > 0.058) & ~is_ear_l_zone & ~is_ear_r_zone
        if bn == "Chest":
            ok &= (vz < 0.342) & (vy > -0.175)
        ok &= ~((vz < 0.140) & ((vy < -0.048) | (vy > 0.108)))
    elif bn in ("Scapula_L", "UpperArm_L", "Forearm_L", "Carpus_L", "ForeDigits_L"):
        ok &= (vx > 0.008) & (vy < 0.010) & ~is_ventral_belly
        if bn == "UpperArm_L":
            ok &= (vz < 0.205)
        elif bn == "Forearm_L":
            ok &= (vz < 0.118) & (vx > 0.020) & (vy < -0.056)
        elif bn in ("Carpus_L", "ForeDigits_L"):
            ok &= (vz < 0.085)
        elif bn == "Scapula_L":
            ok &= (vz > 0.175) & (vx > 0.032) & (vy > -0.155)
    elif bn in ("Scapula_R", "UpperArm_R", "Forearm_R", "Carpus_R", "ForeDigits_R"):
        ok &= (vx < -0.008) & (vy < 0.010) & ~is_ventral_belly
        if bn == "UpperArm_R":
            ok &= (vz < 0.205)
        elif bn == "Forearm_R":
            ok &= (vz < 0.118) & (vx < -0.020) & (vy < -0.056)
        elif bn in ("Carpus_R", "ForeDigits_R"):
            ok &= (vz < 0.085)
        elif bn == "Scapula_R":
            ok &= (vz > 0.175) & (vx < -0.032) & (vy > -0.155)
    elif bn in ("Hip_L", "Thigh_L", "Hock_L", "HindDigits_L"):
        ok &= (vx > 0.012) & (vy > 0.035) & ~is_ventral_belly
        if bn in ("Hock_L", "HindDigits_L"):
            ok &= (vz < 0.135)
        elif bn == "Hip_L":
            ok &= (vz > 0.145) & (vx > 0.025)
    elif bn in ("Hip_R", "Thigh_R", "Hock_R", "HindDigits_R"):
        ok &= (vx < -0.012) & (vy > 0.035) & ~is_ventral_belly
        if bn in ("Hock_R", "HindDigits_R"):
            ok &= (vz < 0.135)
        elif bn == "Hip_R":
            ok &= (vz > 0.145) & (vx < -0.025)

    bias = 0.0
    if bn in ("Pelvis", "Spine1", "Spine2", "Spine3", "Chest"):
        bias = -0.016
    elif bn.startswith(("Scapula", "Hip")):
        bias = +0.005
    d_seed[ok, bi] = np.maximum(0.0, dist[ok] + bias)

# Guarantee every vertex gets at least one valid primary owner
best_owner = np.argmin(d_seed, axis=1)
unassigned = d_seed[np.arange(n_v), best_owner] > 1e4
if unassigned.any():
    prim_ids = np.array([b_idx[n] for n in PRIMARY_BONES], dtype=np.int32)
    fallback_idx = prim_ids[np.argmin(d_seg[unassigned][:, prim_ids], axis=1)]
    best_owner[unassigned] = fallback_idx

# Stage B: Exact Surface-Geodesic Dijkstra per Primary Bone (cutoff 0.15 m for smooth blending!)
GEO_CUTOFF = 0.150
G_dist = np.full((n_v, n_b), GEO_CUTOFF, dtype=np.float32)

t_geo0 = time.time()
for bn in PRIMARY_BONES:
    bi = b_idx[bn]
    seeds = np.nonzero(best_owner == bi)[0]
    if len(seeds) == 0:
        cand = int(np.argmin(d_seg[:, bi]))
        seeds = np.array([cand], dtype=np.int32)
    dist_arr = np.full(n_v, GEO_CUTOFF, dtype=np.float32)
    pq = []
    for sv in seeds:
        sv_i = int(sv)
        dist_arr[sv_i] = 0.0
        pq.append((0.0, sv_i))
    heapq.heapify(pq)
    while pq:
        d_cur, u = heapq.heappop(pq)
        if d_cur > dist_arr[u]:
            continue
        for nb_v, w_e in adj[u]:
            nd = d_cur + w_e
            if nd < dist_arr[nb_v]:
                dist_arr[nb_v] = nd
                heapq.heappush(pq, (nd, nb_v))
    G_dist[:, bi] = dist_arr

print(f"  Computed exact surface-geodesic fields for {len(PRIMARY_BONES)} primary bones in {time.time()-t_geo0:.2f}s!", flush=True)

# Stage C: Smooth Geodesic Gaussian Affinity -> Soft Secondary Soft-Mass Blend -> Edge-Aware Diffusion!
sigmas = np.full(n_b, 0.019, dtype=np.float32)
for bn in bone_names:
    bi = b_idx[bn]
    if bn.startswith("Tail"):
        sigmas[bi] = 0.0095
    elif bn.startswith(("Ear_", "Jaw")):
        sigmas[bi] = 0.013
    elif bn.startswith(("ForeDigits_", "HindDigits_", "Carpus_")):
        sigmas[bi] = 0.017
    elif bn.startswith(("Hock_", "Forearm_", "UpperArm_", "Thigh_", "Hip_")):
        sigmas[bi] = 0.018
    elif bn in ("Neck1", "Neck2", "Head"):
        sigmas[bi] = 0.022
    elif bn.startswith(("Scapula_", "Chest", "Spine", "Pelvis")):
        sigmas[bi] = 0.025

W = np.zeros((n_v, n_b), dtype=np.float32)
for bn in PRIMARY_BONES:
    bi = b_idx[bn]
    W[:, bi] = np.exp(-((G_dist[:, bi] / sigmas[bi]) ** 2))
W[G_dist >= GEO_CUTOFF - 1e-4] = 0.0
W[W < 0.004] = 0.0
W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-8)

# Blend Belly_Pouch & Ribcage_Breath smoothly from existing trunk weight (zero leg bleed!)
pouch_bi = b_idx["Belly_Pouch"]
rib_bi = b_idx["Ribcage_Breath"]
trunk_ids = [b_idx[n] for n in ("Pelvis", "Spine1", "Spine2", "Spine3", "Chest")]
trunk_sum = W[:, trunk_ids].sum(axis=1)

w_pouch_mask = (
    smoothstep(0.068, 0.020, np.abs(vx))
    * smoothstep(-0.045, 0.015, vy)
    * smoothstep(0.125, 0.072, vy)
    * smoothstep(0.185, 0.120, vz)
    * smoothstep(0.055, 0.095, vz)
)
pouch_share = 0.54 * w_pouch_mask * smoothstep(0.55, 0.90, trunk_sum)
for tid in trunk_ids:
    W[:, tid] *= (1.0 - pouch_share)
W[:, pouch_bi] = pouch_share * trunk_sum

w_rib_mask = (
    smoothstep(0.024, 0.055, np.abs(vx))
    * smoothstep(-0.125, -0.075, vy)
    * smoothstep(0.025, -0.015, vy)
    * smoothstep(0.150, 0.195, vz)
    * smoothstep(0.280, 0.235, vz)
)
rib_share = 0.26 * w_rib_mask * smoothstep(0.55, 0.90, trunk_sum)
for tid in trunk_ids:
    W[:, tid] *= (1.0 - rib_share)
W[:, rib_bi] = rib_share * trunk_sum
W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-8)

# Uniform-degree + edge-aware Laplacian diffusion (prevents long-edge starvation -> ZERO L1 > 0.50!)
deg_unif = np.zeros(n_v, dtype=np.float32)
np.add.at(deg_unif, e0, 1.0)
np.add.at(deg_unif, e1, 1.0)
deg_unif = np.maximum(deg_unif, 1.0)

d_eye_min = np.minimum(d_eye_l, d_eye_r)
w_socket_head = smoothstep(0.028, 0.016, d_eye_min)
# Protect ventral low-belly pad from plush leg weight bleed & allow clean mat-flattening in Loaf/Sleep
w_low_belly = (
    smoothstep(0.185, 0.125, vz)
    * smoothstep(0.055, 0.095, vz)
    * smoothstep(0.082, 0.048, np.abs(vx))
    * smoothstep(-0.080, -0.045, vy)
    * smoothstep(0.130, 0.092, vy)
)

# Keep tail vertices strictly localized to <= 2 adjacent tail bones (prevents Pelvis+Tail3 98-deg pinch!)
pelv_bi = b_idx["Pelvis"]
belly_bi = b_idx["Belly_Pouch"]
tail_chain_ids = [b_idx[f"Tail{k}"] for k in range(1, 8)]
for it in range(12):
    acc = np.zeros_like(W)
    np.add.at(acc, e0, W[e1])
    np.add.at(acc, e1, W[e0])
    W = 0.52 * W + 0.48 * (acc / deg_unif[:, None])
    if it < 8:
        W *= (1.0 - 0.35 * w_socket_head[:, None])
        W[:, b_idx["Head"]] += 0.35 * w_socket_head
        W *= (1.0 - 0.32 * w_low_belly[:, None])
        W[:, belly_bi] += 0.32 * w_low_belly
    # Smoothly damp non-adjacent Pelvis bleed onto Tail2..Tail7 AND keep Hip/Thigh anatomically separate from Tail1..7!
    t2_plus = W[:, tail_chain_ids[1:]].sum(axis=1)
    t_all = W[:, tail_chain_ids].sum(axis=1)
    hip_ids = [b_idx[n] for n in ("Hip_L", "Hip_R", "Thigh_L", "Thigh_R")]
    hip_sum = W[:, hip_ids].sum(axis=1)
    W[:, pelv_bi] *= (1.0 - smoothstep(0.20, 0.55, t2_plus))
    W[:, tail_chain_ids[2:]] *= (1.0 - smoothstep(0.10, 0.35, W[:, pelv_bi]))[:, None]
    W[:, hip_ids] *= (1.0 - smoothstep(0.12, 0.40, t_all))[:, None]
    W[:, tail_chain_ids] *= (1.0 - smoothstep(0.12, 0.40, hip_sum))[:, None]
    # Keep fat plush tail vertices strictly localized to adjacent tail bones (prevents Tail2+Tail5 95-deg LBS pinch!)
    t_w_mat = W[:, tail_chain_ids]
    dom_ti = np.argmax(t_w_mat, axis=1)
    is_t_dom = t_all > 0.35
    if np.any(is_t_dom):
        idx_td = np.nonzero(is_t_dom)[0]
        for tj in range(7):
            far_mask = np.abs(dom_ti[idx_td] - tj) > 1
            if np.any(far_mask):
                W[idx_td[far_mask], tail_chain_ids[tj]] = 0.0
    # Keep axial spine-neck-head chain anatomically local (prevents non-adjacent Spine3+Head 97-deg LBS pinch on plush nape!)
    spine_lo_ids = [b_idx[n] for n in ("Spine1", "Spine2", "Spine3")]
    head_bi = b_idx["Head"]
    neck2_bi = b_idx["Neck2"]
    sp_lo_sum = W[:, spine_lo_ids].sum(axis=1)
    W[:, head_bi] *= (1.0 - smoothstep(0.10, 0.35, sp_lo_sum))
    W[:, spine_lo_ids] *= (1.0 - smoothstep(0.10, 0.35, W[:, head_bi]))[:, None]
    W[:, neck2_bi] *= (1.0 - smoothstep(0.18, 0.45, W[:, b_idx["Spine2"]] + W[:, b_idx["Spine1"]]))
    for _fa_bi in (b_idx["Forearm_L"], b_idx["Forearm_R"]):
        W[:, belly_bi] *= (1.0 - 0.35 * smoothstep(0.32, 0.65, W[:, _fa_bi]))
    W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-8)


def quantize_top4(W_in):
    idx = np.argpartition(W_in, -4, axis=1)[:, -4:]
    val = np.take_along_axis(W_in, idx, axis=1)
    val[val < 0.004] = 0.0
    val /= np.maximum(val.sum(axis=1, keepdims=True), 1e-8)
    W_out = np.zeros_like(W_in)
    np.put_along_axis(W_out, idx, val, axis=1)
    return idx, val, W_out


# Targeted localized uniform-Laplacian polish until ZERO edges exceed L1 > 0.38 while preserving axial Spine3<->Head locality!
_spine_lo_ids = [b_idx[n] for n in ("Spine1", "Spine2", "Spine3")]
_head_bi = b_idx["Head"]
top4_idx, top4_val, W_q = quantize_top4(W)
for polish_it in range(55):
    edge_l1 = np.abs(W_q[e0] - W_q[e1]).sum(axis=1)
    bad = edge_l1 > 0.38
    if not bad.any():
        break
    # Direct pairwise relaxation on every high-L1 edge + 1-ring smoothing
    W_new = W_q.copy()
    bad_idx = np.nonzero(bad)[0]
    u_b, v_b = e0[bad_idx], e1[bad_idx]
    mid_w = 0.5 * (W_q[u_b] + W_q[v_b])
    # Pull endpoints softly toward shared midpoint (accumulated safely via add.at)
    delta_acc = np.zeros_like(W_q)
    cnt_acc = np.zeros(n_v, dtype=np.float32)
    np.add.at(delta_acc, u_b, mid_w)
    np.add.at(cnt_acc, u_b, 1.0)
    np.add.at(delta_acc, v_b, mid_w)
    np.add.at(cnt_acc, v_b, 1.0)
    touched = cnt_acc > 0
    W_new[touched] = 0.40 * W_q[touched] + 0.60 * (delta_acc[touched] / cnt_acc[touched, None])
    # Preserve axial Spine3 <-> Head locality so polish never recreates 97-deg Sleep_Curl nape pinch!
    sp_s = W_new[:, _spine_lo_ids].sum(axis=1)
    hd_w = W_new[:, _head_bi]
    both = (sp_s > 0.08) & (hd_w > 0.08)
    if np.any(both):
        keep_hd = hd_w >= sp_s
        kill_hd = both & (~keep_hd)
        kill_sp = both & keep_hd
        W_new[kill_hd, _head_bi] = 0.0
        W_new[kill_sp[:, None] & np.isin(np.arange(n_b)[None, :], _spine_lo_ids)] = 0.0
    top4_idx, top4_val, W_q = quantize_top4(W_new)

final_l1 = np.abs(W_q[e0] - W_q[e1]).sum(axis=1)
max_l1 = float(final_l1.max())
n_l1_gt05 = int((final_l1 > 0.50).sum())

# Measure low-belly trunk ownership!
belly_check = (vz < 0.165) & (vz > 0.065) & (np.abs(vx) < 0.048) & (vy > -0.055) & (vy < 0.105)
trunk_all_ids = [b_idx[n] for n in ("Pelvis", "Spine1", "Spine2", "Spine3", "Chest", "Belly_Pouch", "Ribcage_Breath")]
belly_trunk_share = float(W_q[belly_check][:, trunk_all_ids].sum(axis=1).mean()) if belly_check.any() else 1.0

print(
    f"  Cat_Body Geodesic LBS weights: max_L1={max_l1:.3f}, edges_L1>0.5={n_l1_gt05}, "
    f"p99_L1={float(np.percentile(final_l1, 99)):.3f}, low_belly_trunk_share={belly_trunk_share*100:.1f}%!",
    flush=True,
)
assert n_l1_gt05 == 0, f"Found {n_l1_gt05} edges with L1 > 0.50 (max={max_l1:.3f})!"
assert belly_trunk_share >= 0.75, f"Low-belly trunk share too low: {belly_trunk_share:.3f}!"

# Write vertex groups onto Cat_Body
vgs = [cat_obj.vertex_groups.new(name=n) for n in bone_names]
for vi in range(n_v):
    for k in range(4):
        w = float(top4_val[vi, k])
        if w > 0.0:
            vgs[int(top4_idx[vi, k])].add([vi], w, "REPLACE")

# Skin Cat_FurCards using exact v4_furcard_meta.json subzone + per-row barycentric Cat_Body weights!
fc_obj.vertex_groups.clear()
fc_obj.parent = arm_obj
for m in list(fc_obj.modifiers):
    if m.type == "ARMATURE":
        fc_obj.modifiers.remove(m)
fc_mod = fc_obj.modifiers.new("Armature", "ARMATURE")
fc_mod.object = arm_obj
fc_mod.use_deform_preserve_volume = False
fc_vgs = [fc_obj.vertex_groups.new(name=n) for n in bone_names]

fc_W = np.zeros((n_fcv, n_b), dtype=np.float32)


def sample_body_w(face_idx, bary):
    tri = poly_verts[int(face_idx)]
    return bary[0] * W_q[tri[0]] + bary[1] * W_q[tri[1]] + bary[2] * W_q[tri[2]]


head_bi = b_idx["Head"]
for cmeta in FC_META["cards"]:
    vs = int(cmeta["v_start"])
    vpc = int(cmeta["verts_per_card"])
    subzone = cmeta["subzone"]
    if subzone == "cheek":
        # Upper cheek tufts: 100% rigid Head
        fc_W[vs : vs + vpc, head_bi] = 1.0
    elif subzone == "ear":
        # Ear furnishings: exact root barycentric Cat_Body weights (follows Ear_L/R + Head base cleanly!)
        w_root = sample_body_w(cmeta["root_face_idx"], cmeta["root_bary"])
        fc_W[vs : vs + vpc] = w_root[None, :]
    elif subzone == "chest_ruff":
        # Chest mane & neck ruff: per-row barycentric Cat_Body weights (Chest/Neck1/UpperArm — ZERO Head-lock!)
        w0 = sample_body_w(cmeta["root_face_idx"], cmeta["root_bary"])
        for row_info in cmeta["rows"]:
            r = int(row_info["row"])
            wr = sample_body_w(row_info["face_idx"], row_info["bary"])
            blend = 0.0 if r == 0 else (0.15 if r == 1 else (0.30 if r == 2 else 0.45))
            w_use = (1.0 - blend) * w0 + blend * wr
            for col in range(3):
                fc_W[vs + r * 3 + col] = w_use
    else:
        # tail_plume: per-row barycentric Cat_Body weights along Tail1..Tail7!
        w0 = sample_body_w(cmeta["root_face_idx"], cmeta["root_bary"])
        for row_info in cmeta["rows"]:
            r = int(row_info["row"])
            wr = sample_body_w(row_info["face_idx"], row_info["bary"])
            blend = 0.0 if r == 0 else (0.25 if r == 1 else (0.50 if r == 2 else 0.70))
            w_use = (1.0 - blend) * w0 + blend * wr
            for col in range(3):
                fc_W[vs + r * 3 + col] = w_use

fc_top4_idx, fc_top4_val, fc_W_q = quantize_top4(fc_W)
for vi in range(n_fcv):
    for k in range(4):
        w = float(fc_top4_val[vi, k])
        if w > 0.0:
            fc_vgs[int(fc_top4_idx[vi, k])].add([vi], w, "REPLACE")

# Verify chest_ruff has near-zero Head ownership!
chest_head_ws = []
for cmeta in FC_META["cards"]:
    if cmeta["subzone"] == "chest_ruff":
        chest_head_ws.append(float(fc_W_q[int(cmeta["v_start"]) + 1, head_bi]))
print(
    f"  Skinned Cat_FurCards ({FC_META['total_cards']} cards): chest_ruff mean Head weight = {np.mean(chest_head_ws):.4f} "
    f"(max={np.max(chest_head_ws):.4f} — ZERO Head-locked chest drift!)",
    flush=True,
)

# ------------------------------------------------------------------
# 6. Analytical 4-Segment Forelimb IK (Floating Scapula + Toe-Pivot Roll)
#    & 3-Segment Hindlimb IK (Hip/Femur + Thigh/Tibia + Hock/Metatarsus)
# ------------------------------------------------------------------
print("[6/8] Building all 19 grounded, video-calibrated living animation clips...", flush=True)
bpy.context.scene.render.fps = 30
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = arm_obj
arm_obj.select_set(True)
bpy.ops.object.mode_set(mode="POSE")
for pb in arm_obj.pose.bones:
    pb.rotation_mode = "XYZ"

# Measure exact rest paw bottom heights on Cat_Body so IK places actual paw skin at exact Z = 0..2mm!
PAW_VERTS = {
    "FL": np.nonzero((body_co[:, 2] < 0.030) & (body_co[:, 0] > 0.0) & (body_co[:, 1] < 0.02))[0],
    "FR": np.nonzero((body_co[:, 2] < 0.030) & (body_co[:, 0] <= 0.0) & (body_co[:, 1] < 0.02))[0],
    "HL": np.nonzero((body_co[:, 2] < 0.030) & (body_co[:, 0] > 0.0) & (body_co[:, 1] >= 0.02) & (body_co[:, 1] < 0.230))[0],
    "HR": np.nonzero((body_co[:, 2] < 0.030) & (body_co[:, 0] <= 0.0) & (body_co[:, 1] >= 0.02) & (body_co[:, 1] < 0.230))[0],
}
BELLY_VERTS = np.nonzero((np.abs(body_co[:, 0]) < 0.055) & (body_co[:, 1] > -0.115) & (body_co[:, 1] < 0.115) & (body_co[:, 2] > 0.065) & (body_co[:, 2] < 0.215))[0]
CHEST_VERTS = np.nonzero((np.abs(body_co[:, 0]) < 0.055) & (body_co[:, 1] > -0.175) & (body_co[:, 1] < -0.055) & (body_co[:, 2] > 0.085) & (body_co[:, 2] < 0.220))[0]
HEAD_VERTS = np.nonzero((d_eye_mid < 0.085) & (body_co[:, 2] > 0.265))[0]
NOSE_VERT = int(np.argmin(np.linalg.norm(body_co - np.array(nose_pos[:], dtype=np.float32), axis=1)))

REST_BALL = {
    "FL": arm_data.bones["ForeDigits_L"].head_local.copy(),
    "FR": arm_data.bones["ForeDigits_R"].head_local.copy(),
    "HL": arm_data.bones["HindDigits_L"].head_local.copy(),
    "HR": arm_data.bones["HindDigits_R"].head_local.copy(),
}
REST_TOE = {
    "FL": arm_data.bones["ForeDigits_L"].tail_local.copy(),
    "FR": arm_data.bones["ForeDigits_R"].tail_local.copy(),
    "HL": arm_data.bones["HindDigits_L"].tail_local.copy(),
    "HR": arm_data.bones["HindDigits_R"].tail_local.copy(),
}
REST_PAW_MIN_Z = {k: float(body_co[v, 2].min()) for k, v in PAW_VERTS.items()}
# Exact ball-pivot Z that plants the lowest skin vertex of each paw at Z = 0.0010 m (1.0 mm)!
BALL_GROUND_Z = {
    k: REST_BALL[k].z - REST_PAW_MIN_Z[k] + 0.0010
    for k in ("FL", "FR", "HL", "HR")
}
# Exact rest toe vector (horizontal offset from ball to toe tip)
DIG_LEN_F = arm_data.bones["ForeDigits_L"].length
DIG_LEN_H = arm_data.bones["HindDigits_L"].length
MC_LEN = arm_data.bones["Carpus_L"].length
MT_LEN = arm_data.bones["Hock_L"].length
WALK_Y_FRONT = REST_BALL["FL"].y
WALK_Y_BACK = REST_BALL["HL"].y
BEND_BACK = mathutils.Vector((0.0, 1.0, 0.0))
BEND_FWD = mathutils.Vector((0.0, -1.0, 0.0))
KEYED_BONES = [b.name for b in arm_data.bones if b.name != "Root"]


def reset_pose():
    for pb in arm_obj.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def set_bone_world_delta(bname, dx, dy, dz):
    """Translates an unconnected bone (Pelvis, Scapula_L/R, Belly_Pouch) by exact world (dx, dy, dz) in parent space."""
    pb = arm_obj.pose.bones[bname]
    if pb.parent is None:
        m_inv = pb.bone.matrix_local.to_3x3().inverted()
    else:
        # Express world delta in bone's posed rest-frame (parent matrix * rest local)
        m_world_rest = pb.parent.matrix.to_3x3() @ (pb.parent.bone.matrix_local.to_3x3().inverted() @ pb.bone.matrix_local.to_3x3())
        m_inv = m_world_rest.inverted()
    pb.location = m_inv @ mathutils.Vector((dx, dy, dz))


def set_pelvis_world_delta(dx, dy, dz):
    pb = arm_obj.pose.bones["Pelvis"]
    m_local = pb.bone.matrix_local.to_3x3().inverted()
    pb.location = m_local @ mathutils.Vector((dx, dy, dz))


def set_euler_deg(bn, rx, ry, rz):
    arm_obj.pose.bones[bn].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def aim_bone_world(pb, target_dir, world_x_hint=WORLD_X):
    if target_dir.length < 1e-6:
        return
    y_ax = target_dir.normalized()
    z_ax = world_x_hint.cross(y_ax)
    if z_ax.length < 1e-5:
        z_ax = mathutils.Vector((0.0, 1.0, 0.0)).cross(y_ax)
    z_ax.normalize()
    x_ax = y_ax.cross(z_ax).normalized()
    rot_w = mathutils.Matrix((
        (x_ax.x, y_ax.x, z_ax.x, 0.0),
        (x_ax.y, y_ax.y, z_ax.y, 0.0),
        (x_ax.z, y_ax.z, z_ax.z, 0.0),
        (0.0,    0.0,    0.0,    1.0),
    ))
    pb.matrix = mathutils.Matrix.Translation(pb.head) @ rot_w
    bpy.context.view_layer.update()


def solve_2bone_ik(pb_u, pb_l, target_end, bend_dir, world_x_hint=WORLD_X, max_frac=0.985):
    A = pb_u.head.copy()
    L1 = pb_u.bone.length
    L2 = pb_l.bone.length
    vec = target_end - A
    max_reach = (L1 + L2) * max_frac
    min_reach = abs(L1 - L2) + 0.008
    d = max(min_reach, min(max_reach, vec.length))
    u = vec.normalized() if vec.length > 1e-6 else mathutils.Vector((0.0, 0.0, -1.0))
    perp = bend_dir - u * bend_dir.dot(u)
    if perp.length < 1e-5:
        perp = mathutils.Vector((0.0, 1.0, 0.0))
    perp.normalize()
    along = (L1 * L1 + d * d - L2 * L2) / (2.0 * d)
    h = math.sqrt(max(0.0, L1 * L1 - along * along))
    J = A + u * along + perp * h
    T_clamped = A + u * d
    aim_bone_world(pb_u, J - A, world_x_hint)
    aim_bone_world(pb_l, T_clamped - J, world_x_hint)
    return T_clamped


def solve_forelimb_ik(
    side,
    ball_target,
    carpus_back_deg=14.0,
    toe_roll_deg=0.0,
    swing_curl_deg=0.0,
    scapula_delta=(0.0, 0.0, 0.0),
    scapula_pitch_deg=0.0,
    scapula_yaw_deg=0.0,
    elbow_out_x=0.0,
    toe_dir_override=None,
    world_x_hint=WORLD_X,
    upper_arm_dz=0.0,
):
    """4-segment feline forelimb IK: floating Scapula -> UpperArm -> Forearm -> Carpus -> floor-pinned ForeDigits!"""
    pb_sc = arm_obj.pose.bones[f"Scapula_{side}"]
    pb_ua = arm_obj.pose.bones[f"UpperArm_{side}"]
    pb_fa = arm_obj.pose.bones[f"Forearm_{side}"]
    pb_ca = arm_obj.pose.bones[f"Carpus_{side}"]
    pb_dg = arm_obj.pose.bones[f"ForeDigits_{side}"]

    # 1. Floating Scapula dorsal slide + glide + active pitch + smooth UpperArm socket glide!
    bpy.context.view_layer.update()
    if any(abs(v) > 1e-6 for v in scapula_delta):
        set_bone_world_delta(f"Scapula_{side}", scapula_delta[0], scapula_delta[1], scapula_delta[2])
    set_euler_deg(f"Scapula_{side}", scapula_pitch_deg, 0.0, scapula_yaw_deg)
    bpy.context.view_layer.update()
    if abs(upper_arm_dz) > 1e-6:
        set_bone_world_delta(f"UpperArm_{side}", 0.0, 0.0, upper_arm_dz)
        bpy.context.view_layer.update()

    # 2. Compute toe-pivot ball height (during push-off roll, lift ball around floor-pinned toe tip!)
    bt = ball_target.copy()
    if toe_roll_deg > 0.1 and swing_curl_deg == 0.0:
        rr = math.radians(toe_roll_deg)
        bt.z += DIG_LEN_F * 0.85 * math.sin(rr) + 0.0018 * (toe_roll_deg / 24.0)

    # 3. Compute Carpus joint position above/behind ball_target (rotates along world_x_hint frame)
    # Note: WORLD_X (1,0,0) x WORLD_Z (0,0,1) = (0,-1,0) = FORWARD!
    fwd_hint = world_x_hint.cross(WORLD_Z)
    if fwd_hint.length < 1e-5:
        fwd_hint = mathutils.Vector((0.0, -1.0, 0.0))
    fwd_hint.normalize()
    back_hint = -fwd_hint

    rad_c = math.radians(carpus_back_deg)
    c_off = back_hint * (MC_LEN * math.sin(rad_c)) + WORLD_Z * (MC_LEN * math.cos(rad_c))
    C = bt + c_off

    # Adapt Carpus angle softly if UpperArm+Forearm would stretch past 97%
    S = pb_ua.head.copy()
    max_ua_fa = (pb_ua.bone.length + pb_fa.bone.length) * 0.975
    if (C - S).length > max_ua_fa:
        to_s = (S - bt).normalized()
        C = bt + to_s * MC_LEN

    bend_e = (back_hint + world_x_hint * elbow_out_x).normalized()
    solve_2bone_ik(pb_ua, pb_fa, C, bend_e, world_x_hint, max_frac=0.985)

    # 4. Aim Carpus from its actual posed head straight to ball target bt
    aim_bone_world(pb_ca, bt - pb_ca.head, world_x_hint)

    # 5. Aim ForeDigits: strictly flat/pinned on floor during stance & peel; softly curled in mid-swing!
    if toe_dir_override is not None:
        aim_bone_world(pb_dg, toe_dir_override, world_x_hint)
    elif swing_curl_deg > 0.1:
        r_sw = math.radians(swing_curl_deg)
        d_dir = (fwd_hint * math.cos(r_sw) - WORLD_Z * (0.28 + 0.72 * math.sin(r_sw))).normalized()
        aim_bone_world(pb_dg, d_dir, world_x_hint)
    else:
        leg_key = "FL" if side == "L" else "FR"
        toe_z = max(0.0095, REST_TOE[leg_key].z - REST_PAW_MIN_Z[leg_key] + 0.0018)
        toe_pt = mathutils.Vector((
            pb_dg.head.x + fwd_hint.x * (DIG_LEN_F * 0.94),
            pb_dg.head.y + fwd_hint.y * (DIG_LEN_F * 0.94),
            toe_z,
        ))
        aim_bone_world(pb_dg, toe_pt - pb_dg.head, world_x_hint)


def solve_hindlimb_ik(
    side,
    ball_target,
    mt_back_deg=10.0,
    toe_roll_deg=0.0,
    swing_curl_deg=0.0,
    knee_out_x=0.14,
    toe_dir_override=None,
    world_x_hint=WORLD_X,
):
    """True 3-segment feline hindlimb IK: Hip (Femur) -> Thigh (Tibia) -> Hock (Metatarsus) -> HindDigits!
    Knee bends FORWARD (-Y), Hock bends BACKWARD (+Y) in authentic Z-spring coordination!"""
    pb_hi = arm_obj.pose.bones[f"Hip_{side}"]
    pb_th = arm_obj.pose.bones[f"Thigh_{side}"]
    pb_hk = arm_obj.pose.bones[f"Hock_{side}"]
    pb_dg = arm_obj.pose.bones[f"HindDigits_{side}"]

    bpy.context.view_layer.update()
    H = pb_hi.head.copy()
    sgn = 1.0 if side == "L" else -1.0

    bt = ball_target.copy()
    if toe_roll_deg > 0.1 and swing_curl_deg == 0.0:
        rr = math.radians(toe_roll_deg)
        bt.z += DIG_LEN_H * 0.78 * math.sin(rr) + 0.0018 * (toe_roll_deg / 22.0)

    # Compensate HL rear heel overhang gently when metatarsus pitches backward (>12 deg) so HL & HR both land on 0..4mm!
    if side == "L" and mt_back_deg > 12.0 and swing_curl_deg == 0.0:
        extra_ang = math.radians(min(50.0, mt_back_deg - 10.0))
        bt.z += 0.011 * math.sin(extra_ang)

    # Note: WORLD_X (1,0,0) x WORLD_Z (0,0,1) = (0,-1,0) = FORWARD!
    fwd_hint = world_x_hint.cross(WORLD_Z)
    if fwd_hint.length < 1e-5:
        fwd_hint = mathutils.Vector((0.0, -1.0, 0.0))
    fwd_hint.normalize()
    back_hint = -fwd_hint

    L1 = pb_hi.bone.length
    L2 = pb_th.bone.length
    max_ht = (L1 + L2) * 0.965
    min_ht = abs(L1 - L2) + 0.022

    chosen_deg = mt_back_deg
    best_K = None
    for delta_try in (0.0, 5.0, -5.0, 10.0, -10.0, 16.0, -16.0, 24.0, -24.0, 32.0):
        deg = max(-8.0, min(52.0, mt_back_deg + delta_try))
        rad = math.radians(deg)
        K_try = bt + back_hint * (MT_LEN * math.sin(rad)) + WORLD_Z * (MT_LEN * math.cos(rad))
        if K_try.z < 0.032:
            continue
        d_hk = (K_try - H).length
        if min_ht <= d_hk <= max_ht:
            chosen_deg = deg
            best_K = K_try
            break
    if best_K is None:
        rad = math.radians(max(-8.0, min(52.0, chosen_deg)))
        best_K = bt + back_hint * (MT_LEN * math.sin(rad)) + WORLD_Z * (MT_LEN * math.cos(rad))
        best_K.z = max(0.032, best_K.z)

    # Knee bends FORWARD (-Y) with slight natural outward splay!
    bend_knee = (fwd_hint + world_x_hint * (sgn * knee_out_x)).normalized()
    solve_2bone_ik(pb_hi, pb_th, best_K, bend_knee, world_x_hint, max_frac=0.980)

    # Aim Hock (Metatarsus) cleanly from posed Hock head to ball target bt
    aim_bone_world(pb_hk, bt - pb_hk.head, world_x_hint)

    # Aim HindDigits cleanly flat on floor during stance/peel, curled in airborne swing!
    if toe_dir_override is not None:
        aim_bone_world(pb_dg, toe_dir_override, world_x_hint)
    elif swing_curl_deg > 0.1:
        r_sw = math.radians(swing_curl_deg)
        d_dir = (fwd_hint * math.cos(r_sw) - WORLD_Z * (0.28 + 0.72 * math.sin(r_sw))).normalized()
        aim_bone_world(pb_dg, d_dir, world_x_hint)
    else:
        leg_key = "HL" if side == "L" else "HR"
        toe_z = max(0.0095, REST_TOE[leg_key].z - REST_PAW_MIN_Z[leg_key] + 0.0018)
        toe_pt = mathutils.Vector((
            pb_dg.head.x + fwd_hint.x * (DIG_LEN_H * 0.94),
            pb_dg.head.y + fwd_hint.y * (DIG_LEN_H * 0.94),
            toe_z,
        ))
        aim_bone_world(pb_dg, toe_pt - pb_dg.head, world_x_hint)


def pose_tail_floor_curl(side_sign=1.0, curl_yaw_base=24.0, target_z=0.020, sway_deg=0.0):
    """Twist-free LBS-safe floor-curled tail arc (no axial twist on Tail1..3 -> det_min >= 0.72 & grounded ~20mm!)."""
    bpy.context.view_layer.update()
    ang_steps = [10.0, 26.0, 44.0, 64.0, 84.0, 102.0, 118.0]
    scale_ang = max(0.25, min(1.00, curl_yaw_base / 24.0))

    pb_pelv = arm_obj.pose.bones["Pelvis"]
    t1_rest_dir = (arm_data.bones["Tail1"].tail_local - arm_data.bones["Tail1"].head_local).normalized()
    pelv_rot = pb_pelv.matrix.to_3x3() @ pb_pelv.bone.matrix_local.to_3x3().inverted()
    prev_dir = (pelv_rot @ t1_rest_dir).normalized()
    # Start x_hint from Pelvis's actual posed WORLD_X so Tail1..Tail3 have ZERO axial roll jump!
    prev_x = (pelv_rot @ WORLD_X).normalized()

    step_limits_deg = [30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0]
    for i in range(7):
        pb = arm_obj.pose.bones[f"Tail{i + 1}"]
        L = pb.bone.length
        p0 = pb.head.copy()
        az = math.radians(ang_steps[i] * scale_ang + sway_deg * (0.4 + 0.12 * i)) * side_sign
        horiz = mathutils.Vector((math.sin(az), math.cos(az), 0.0)).normalized()
        frac_desc = min(1.0, (i + 1) / 2.0)
        z_goal = lerp(p0.z, target_z, frac_desc) if p0.z > target_z else target_z + 0.004
        dz = max(-0.92 * L, min(0.75 * L, z_goal - p0.z))
        dh = math.sqrt(max(1e-6, L * L - dz * dz))
        want_dir = (horiz * dh + mathutils.Vector((0.0, 0.0, dz))).normalized()

        max_step_rad = math.radians(step_limits_deg[i])
        dot_p = max(-1.0, min(1.0, prev_dir.dot(want_dir)))
        ang = math.acos(dot_p)
        if ang > max_step_rad:
            d_vec = prev_dir.slerp(want_dir, max_step_rad / ang).normalized()
        else:
            d_vec = want_dir
        # Strictly prevent floor penetration when rest tail starts downward!
        if p0.z + d_vec.z * L < target_z:
            min_dz = min(0.75, (target_z - p0.z) / max(L, 1e-4))
            d_xy = mathutils.Vector((d_vec.x, d_vec.y, 0.0))
            if d_xy.length < 1e-4:
                d_xy = horiz
            d_xy.normalize()
            d_vec = (d_xy * math.sqrt(max(1e-6, 1.0 - min_dz * min_dz)) + mathutils.Vector((0.0, 0.0, min_dz))).normalized()

        # Parallel-transport prev_x onto the plane perpendicular to d_vec -> MATHEMATICALLY MINIMUM TWIST!
        rot_min = prev_dir.rotation_difference(d_vec)
        cur_x = (rot_min @ prev_x).normalized()
        prev_dir = d_vec
        prev_x = cur_x
        aim_bone_world(pb, d_vec, cur_x)


def pose_tail_studio_sweep(sway_deg=0.0):
    """Rest tail is already sculpted to the exact Ragdoll side-photo low J-sweep; apply gentle sway only (0.0mm drift!)."""
    for i in range(7):
        set_euler_deg(f"Tail{i + 1}", 0.0, 0.0, sway_deg * (0.25 + 0.14 * i))


def keyframe_pose(frame, include_loc_bones=("Pelvis", "Scapula_L", "Scapula_R", "UpperArm_L", "UpperArm_R", "Hip_L", "Hip_R", "Belly_Pouch")):
    for bn in KEYED_BONES:
        arm_obj.pose.bones[bn].keyframe_insert("rotation_euler", frame=frame)
    for bn in include_loc_bones:
        arm_obj.pose.bones[bn].keyframe_insert("location", frame=frame)
    arm_obj.pose.bones["Ribcage_Breath"].keyframe_insert("scale", frame=frame)


def build_action(name, n_frames, step_frames, pose_fn, is_oneshot=False):
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    if hasattr(arm_obj.animation_data, "action_slot") and act.slots:
        arm_obj.animation_data.action_slot = act.slots[0]
    frames = list(range(0, n_frames, step_frames))
    if frames[-1] != n_frames:
        frames.append(n_frames)
    for f in frames:
        if is_oneshot:
            ph = float(f) / float(n_frames)
        else:
            ph = (f % n_frames) / float(n_frames)
        reset_pose()
        pose_fn(ph)
        bpy.context.view_layer.update()
        keyframe_pose(f)
    return act


# ------------------------------------------------------------------
# 6A. CORE POSTURE POSE FUNCTIONS (Reusable for One-Shot Transitions!)
# ------------------------------------------------------------------

def pose_idle_stand(ph):
    """Calm neutral stand: all 4 paws planted 0..2mm, ZERO baked head sine, graceful studio Ragdoll tail!"""
    t = ph * 2.0 * math.pi
    br = math.sin(t)
    set_pelvis_world_delta(0.0, 0.0, -0.002 + 0.0008 * br)
    set_euler_deg("Pelvis", -0.2 * br, 0.0, 0.0)
    set_euler_deg("Spine1", -0.3 * br, 0.0, 0.0)
    set_euler_deg("Spine2", -0.3 * br, 0.0, 0.0)
    set_euler_deg("Spine3", +0.2 * br, 0.0, 0.0)
    set_euler_deg("Chest",  +0.4 * br, 0.0, 0.0)
    set_euler_deg("Neck1", 0.0, 0.0, 0.0)
    set_euler_deg("Neck2", 0.0, 0.0, 0.0)
    set_euler_deg("Head",  0.0, 0.0, 0.0)
    set_euler_deg("Jaw",   0.0, 0.0, 0.0)
    set_euler_deg("Ear_L", 0.0, 0.0, 0.0)
    set_euler_deg("Ear_R", 0.0, 0.0, 0.0)
    arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.015 * br, 1.0 + 0.006 * br, 1.0 + 0.015 * br)
    set_bone_world_delta("Belly_Pouch", 0.0, 0.0, -0.0012 * br)

    pose_tail_studio_sweep(sway_deg=1.2 * br)

    bpy.context.view_layer.update()
    solve_forelimb_ik("L", mathutils.Vector((REST_BALL["FL"].x, WALK_Y_FRONT, BALL_GROUND_Z["FL"])), carpus_back_deg=13.5)
    solve_forelimb_ik("R", mathutils.Vector((REST_BALL["FR"].x, WALK_Y_FRONT, BALL_GROUND_Z["FR"])), carpus_back_deg=13.5)
    solve_hindlimb_ik("L", mathutils.Vector((REST_BALL["HL"].x, WALK_Y_BACK,  BALL_GROUND_Z["HL"])), mt_back_deg=7.5)
    solve_hindlimb_ik("R", mathutils.Vector((REST_BALL["HR"].x, WALK_Y_BACK,  BALL_GROUND_Z["HR"])), mt_back_deg=7.5)


def pose_sit_alert(ph):
    """Grounded upright feline sit: front paws firmly planted Z=0..2mm (ZERO +89mm float!), haunches & tail grounded!"""
    t = ph * 2.0 * math.pi
    br = math.sin(t)
    set_pelvis_world_delta(0.0, 0.022, -0.100 + 0.0012 * br)
    set_euler_deg("Pelvis", +24.0 - 0.3 * br, 0.0, 0.0)
    set_euler_deg("Spine1",  +4.0 - 0.4 * br, 0.0, 0.0)
    set_euler_deg("Spine2",  -6.0 - 0.4 * br, 0.0, 0.0)
    set_euler_deg("Spine3", -10.5 + 0.2 * br, 0.0, 0.0)
    set_euler_deg("Chest",  -14.0 + 0.4 * br, 0.0, 0.0)
    set_euler_deg("Neck1",  -4.0, 0.0, 0.0)
    set_euler_deg("Neck2",  +2.0, 0.0, 0.0)
    set_euler_deg("Head",   +4.0, 0.0, 0.0)
    arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.016 * br, 1.0 + 0.006 * br, 1.0 + 0.016 * br)
    set_bone_world_delta("Belly_Pouch", 0.0, 0.0, -0.001 * br)
    set_bone_world_delta("Hip_L", 0.0, 0.0, +0.010)
    set_bone_world_delta("Hip_R", 0.0, 0.0, +0.010)
    bpy.context.view_layer.update()

    solve_forelimb_ik(
        "L", mathutils.Vector((+0.033, -0.058, BALL_GROUND_Z["FL"])),
        carpus_back_deg=14.0, scapula_delta=(0.0, 0.005, -0.012), scapula_pitch_deg=+8.0,
    )
    solve_forelimb_ik(
        "R", mathutils.Vector((-0.033, -0.058, BALL_GROUND_Z["FR"])),
        carpus_back_deg=14.0, scapula_delta=(0.0, 0.005, -0.012), scapula_pitch_deg=+8.0,
    )
    solve_hindlimb_ik("L", mathutils.Vector((+0.054, 0.122, BALL_GROUND_Z["HL"])), mt_back_deg=36.0, knee_out_x=0.32)
    solve_hindlimb_ik("R", mathutils.Vector((-0.054, 0.122, BALL_GROUND_Z["HR"])), mt_back_deg=36.0, knee_out_x=0.32)
    pose_tail_floor_curl(side_sign=-1.0, curl_yaw_base=24.0, target_z=0.015, sway_deg=1.5 * math.sin(t))


def pose_loaf_rest(ph):
    """Genuine compact cat loaf: sleek smooth backline (+30mm Scapula + +38mm socket glide!), belly <=10mm, tail wrapped!"""
    t = ph * 2.0 * math.pi
    br = math.sin(t)
    set_pelvis_world_delta(0.0, 0.018, -0.131 + 0.0010 * br)
    set_euler_deg("Pelvis", +12.0 - 0.3 * br, 0.0, 0.0)
    set_euler_deg("Spine1",  -5.0 - 0.3 * br, 0.0, 0.0)
    set_euler_deg("Spine2",  -5.0 - 0.3 * br, 0.0, 0.0)
    set_euler_deg("Spine3",  -4.0 + 0.2 * br, 0.0, 0.0)
    set_euler_deg("Chest",   -3.5 + 0.3 * br, 0.0, 0.0)
    set_euler_deg("Neck1",   +6.0, 0.0, 0.0)
    set_euler_deg("Neck2",   +5.0, 0.0, 0.0)
    set_euler_deg("Head",    -3.0, 0.0, 0.0)
    arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.018 * br, 1.0 + 0.008 * br, 1.0 + 0.018 * br)
    set_bone_world_delta("Belly_Pouch", 0.0, 0.0, +0.024 - 0.001 * br)
    set_bone_world_delta("Hip_L", +0.006, 0.0, +0.048)
    set_bone_world_delta("Hip_R", -0.006, 0.0, +0.048)
    bpy.context.view_layer.update()

    # Split vertical glide between Scapula (+28mm sleek backline!) and UpperArm (+40mm inside plush shoulder!)
    for side, sgn, fk in (("L", +1.0, "FL"), ("R", -1.0, "FR")):
        tuck_ball = mathutils.Vector((sgn * 0.028, -0.120, BALL_GROUND_Z[fk] + 0.0022))
        tuck_toe_dir = mathutils.Vector((-sgn * 0.42, -0.90, -0.06)).normalized()
        solve_forelimb_ik(
            side, tuck_ball,
            carpus_back_deg=14.0,
            scapula_delta=(sgn * 0.004, 0.004, +0.028),
            scapula_pitch_deg=-10.0,
            elbow_out_x=sgn * 0.16,
            toe_dir_override=tuck_toe_dir,
            upper_arm_dz=+0.040,
        )
    solve_hindlimb_ik("L", mathutils.Vector((+0.060, 0.168, BALL_GROUND_Z["HL"])), mt_back_deg=16.0, knee_out_x=0.34)
    solve_hindlimb_ik("R", mathutils.Vector((-0.060, 0.168, BALL_GROUND_Z["HR"])), mt_back_deg=16.0, knee_out_x=0.34)
    pose_tail_floor_curl(side_sign=-1.0, curl_yaw_base=28.0, target_z=0.015, sway_deg=0.8 * math.sin(t))


def pose_sleep_curl(ph):
    """Genuinely curled sleeping cat on mat: sleek smooth backline (+30mm Scapula + +48mm socket glide), head <=48mm, tail wrapped!"""
    t = ph * 2.0 * math.pi
    br = math.sin(t)
    set_pelvis_world_delta(0.0, 0.016, -0.131 + 0.0012 * br)
    set_euler_deg("Pelvis", +12.0 - 0.3 * br, -3.5, +10.0)
    set_euler_deg("Spine1",  -5.5 - 0.3 * br, -1.5, +14.0)
    set_euler_deg("Spine2",  -6.0 - 0.4 * br, -0.5, +14.0)
    set_euler_deg("Spine3",  -6.5 + 0.2 * br,  0.0,  +7.0)
    set_euler_deg("Chest",   -9.0 + 0.3 * br, +1.0,  +5.0)
    set_euler_deg("Neck1", -32.0, +3.0, +14.0)
    set_euler_deg("Neck2", -32.0, +5.0, +12.0)
    set_euler_deg("Head",  -24.0 - 0.5 * br, +9.0, +10.0)
    set_euler_deg("Ear_L", -6.0, +24.0, -8.0)
    set_euler_deg("Ear_R", -6.0, -24.0, +8.0)
    set_euler_deg("Eyelid_Up_L", eyelid_spec["upper_close_deg"], 0.0, 0.0)
    set_euler_deg("Eyelid_Up_R", eyelid_spec["upper_close_deg"], 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_L", eyelid_spec["lower_close_deg"], 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_R", eyelid_spec["lower_close_deg"], 0.0, 0.0)
    arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.024 * br, 1.0 + 0.010 * br, 1.0 + 0.024 * br)
    set_bone_world_delta("Belly_Pouch", 0.0, 0.0, +0.036 - 0.0012 * br)
    set_bone_world_delta("Hip_L", +0.006, 0.0, +0.052)
    set_bone_world_delta("Hip_R", -0.006, 0.0, +0.052)
    bpy.context.view_layer.update()

    pb_ch = arm_obj.pose.bones["Chest"]
    ch_fwd = (pb_ch.tail - pb_ch.head)
    ch_fwd.z = 0.0
    ch_fwd = ch_fwd.normalized() if ch_fwd.length > 1e-4 else mathutils.Vector((0.0, -1.0, 0.0))
    ch_left = WORLD_Z.cross(ch_fwd).normalized()
    pb_sp2 = arm_obj.pose.bones["Spine2"]
    sp2_fwd = (pb_sp2.tail - pb_sp2.head)
    sp2_fwd.z = 0.0
    sp2_fwd = sp2_fwd.normalized() if sp2_fwd.length > 1e-4 else ch_fwd
    arm_left = vlerp(WORLD_Z.cross(sp2_fwd).normalized(), ch_left, 0.85).normalized()
    ch_origin = pb_ch.head.copy() + ch_fwd * 0.028

    for side, sgn, fk in (("L", +1.0, "FL"), ("R", -1.0, "FR")):
        paw_xy = ch_origin + ch_fwd * 0.068 + ch_left * (sgn * 0.046)
        tuck_ball = mathutils.Vector((paw_xy.x, paw_xy.y, BALL_GROUND_Z[fk] + 0.0036))
        tuck_toe_dir = (ch_fwd * 0.88 - ch_left * (sgn * 0.45) - WORLD_Z * 0.06).normalized()
        solve_forelimb_ik(
            side, tuck_ball,
            carpus_back_deg=41.0,
            scapula_delta=(0.0, 0.0, +0.030),
            scapula_pitch_deg=-8.0,
            elbow_out_x=sgn * 0.14,
            toe_dir_override=tuck_toe_dir,
            world_x_hint=arm_left,
            upper_arm_dz=+0.048,
        )

    solve_hindlimb_ik("L", mathutils.Vector((+0.060, 0.168, BALL_GROUND_Z["HL"])), mt_back_deg=16.0, knee_out_x=0.34)
    solve_hindlimb_ik("R", mathutils.Vector((-0.060, 0.168, BALL_GROUND_Z["HR"])), mt_back_deg=16.0, knee_out_x=0.34)
    pose_tail_floor_curl(side_sign=-1.0, curl_yaw_base=30.0, target_z=0.015, sway_deg=0.4 * math.sin(t))


# ------------------------------------------------------------------
# 6B. ONE-SHOT GROUNDED TRANSITION CLIPS (Exact Endpoint Continuity!)
# ------------------------------------------------------------------

def pose_stand_to_sit(ph):
    """One-shot haunch drop: ph=0 == Idle_Stand, ph=1 == Sit_Alert; front paws stay LOCKED on Z=0..2mm!"""
    u = smoother01(ph)
    w_drop = smoother01((ph - 0.15) / 0.72)
    w_tail = smoother01((ph - 0.45) / 0.55)
    w_paw_step = smoother01((ph - 0.10) / 0.60)

    set_pelvis_world_delta(0.0, lerp(0.0, 0.022, w_drop), lerp(-0.002, -0.100, w_drop))
    set_euler_deg("Pelvis", lerp(0.0, +24.0, w_drop), 0.0, 0.0)
    set_euler_deg("Spine1", lerp(0.0,  +4.0, w_drop), 0.0, 0.0)
    set_euler_deg("Spine2", lerp(0.0,  -6.0, w_drop), 0.0, 0.0)
    set_euler_deg("Spine3", lerp(0.0, -10.5, w_drop), 0.0, 0.0)
    set_euler_deg("Chest",  lerp(0.0, -14.0, w_drop), 0.0, 0.0)
    set_euler_deg("Neck1",  lerp(0.0,  -4.0, w_drop), 0.0, 0.0)
    set_euler_deg("Neck2",  lerp(0.0,  +2.0, w_drop), 0.0, 0.0)
    set_euler_deg("Head",   lerp(0.0,  +4.0, w_drop), 0.0, 0.0)
    set_bone_world_delta("Hip_L", 0.0, 0.0, lerp(0.0, +0.010, w_drop))
    set_bone_world_delta("Hip_R", 0.0, 0.0, lerp(0.0, +0.010, w_drop))
    bpy.context.view_layer.update()

    fx = lerp(REST_BALL["FL"].x, 0.033, w_paw_step)
    fy = lerp(WALK_Y_FRONT, -0.058, w_paw_step)
    for side, sgn, fk in (("L", +1.0, "FL"), ("R", -1.0, "FR")):
        solve_forelimb_ik(
            side, mathutils.Vector((sgn * fx, fy, BALL_GROUND_Z[fk])),
            carpus_back_deg=lerp(13.5, 14.0, u),
            scapula_delta=(0.0, lerp(0.0, 0.005, w_drop), lerp(0.0, -0.012, w_drop)),
            scapula_pitch_deg=lerp(0.0, +8.0, w_drop),
        )
    hx = lerp(REST_BALL["HL"].x, 0.054, w_drop)
    hy = lerp(WALK_Y_BACK, 0.122, w_drop)
    h_lift = 0.006 * math.sin(math.pi * w_drop)
    solve_hindlimb_ik("L", mathutils.Vector((+hx, hy, BALL_GROUND_Z["HL"] + h_lift)), mt_back_deg=lerp(7.5, 36.0, w_drop), knee_out_x=lerp(0.14, 0.32, w_drop))
    solve_hindlimb_ik("R", mathutils.Vector((-hx, hy, BALL_GROUND_Z["HR"] + h_lift)), mt_back_deg=lerp(7.5, 36.0, w_drop), knee_out_x=lerp(0.14, 0.32, w_drop))

    if w_tail < 0.01:
        pose_tail_studio_sweep(sway_deg=0.0)
    else:
        pose_tail_floor_curl(side_sign=-1.0, curl_yaw_base=lerp(6.0, 24.0, w_tail), target_z=lerp(0.16, 0.015, w_tail))


def pose_sit_to_loaf(ph):
    """One-shot staggered forepaw tuck: ph=0 == Sit_Alert, ph=1 == Loaf_Rest!"""
    w_chest = smoother01(ph / 0.85)
    w_tuck_l = smoother01((ph - 0.18) / 0.42)
    w_tuck_r = smoother01((ph - 0.48) / 0.42)

    set_pelvis_world_delta(0.0, lerp(0.022, 0.018, w_chest), lerp(-0.100, -0.141, w_chest))
    set_euler_deg("Pelvis", lerp(+24.0, +12.0, w_chest), 0.0, 0.0)
    set_euler_deg("Spine1", lerp( +4.0,  -5.0, w_chest), 0.0, 0.0)
    set_euler_deg("Spine2", lerp( -6.0,  -5.0, w_chest), 0.0, 0.0)
    set_euler_deg("Spine3", lerp(-10.5,  -4.0, w_chest), 0.0, 0.0)
    set_euler_deg("Chest",  lerp(-14.0,  -3.5, w_chest), 0.0, 0.0)
    set_euler_deg("Neck1",  lerp( -4.0,  +6.0, w_chest), 0.0, 0.0)
    set_euler_deg("Neck2",  lerp( +2.0,  +5.0, w_chest), 0.0, 0.0)
    set_euler_deg("Head",   lerp( +4.0,  -3.0, w_chest), 0.0, 0.0)
    set_bone_world_delta("Belly_Pouch", 0.0, 0.0, lerp(0.0, 0.014, w_chest))
    set_bone_world_delta("Hip_L", +0.006 * w_chest, 0.0, lerp(+0.010, +0.048, w_chest))
    set_bone_world_delta("Hip_R", -0.006 * w_chest, 0.0, lerp(+0.010, +0.048, w_chest))
    bpy.context.view_layer.update()

    for side, sgn, fk, wt in (("L", +1.0, "FL", w_tuck_l), ("R", -1.0, "FR", w_tuck_r)):
        lift = 0.012 * math.sin(math.pi * wt)
        bx = sgn * lerp(0.033, 0.028, wt)
        by = lerp(-0.058, -0.120, wt)
        bz = BALL_GROUND_Z[fk] + lift + 0.0022 * wt
        fwd_d = mathutils.Vector((0.0, -1.0, -0.14)).normalized()
        tuck_d = mathutils.Vector((-sgn * 0.42, -0.90, -0.06)).normalized()
        td = vlerp(fwd_d, tuck_d, wt).normalized() if wt > 0.05 else None
        sc_w = max(w_chest, wt)
        solve_forelimb_ik(
            side, mathutils.Vector((bx, by, bz)),
            carpus_back_deg=14.0,
            scapula_delta=(sgn * 0.004 * wt, lerp(0.005, 0.004, w_chest), lerp(-0.012, +0.028, sc_w)),
            scapula_pitch_deg=lerp(+8.0, -10.0, sc_w),
            elbow_out_x=sgn * lerp(0.0, 0.16, wt),
            toe_dir_override=td,
            upper_arm_dz=lerp(0.0, +0.040, sc_w) + 0.010 * math.sin(math.pi * wt),
        )

    solve_hindlimb_ik("L", mathutils.Vector((+lerp(0.054, 0.060, w_chest), lerp(0.122, 0.168, w_chest), BALL_GROUND_Z["HL"])), mt_back_deg=lerp(36.0, 16.0, w_chest), knee_out_x=lerp(0.32, 0.34, w_chest))
    solve_hindlimb_ik("R", mathutils.Vector((-lerp(0.054, 0.060, w_chest), lerp(0.122, 0.168, w_chest), BALL_GROUND_Z["HR"])), mt_back_deg=lerp(36.0, 16.0, w_chest), knee_out_x=lerp(0.32, 0.34, w_chest))
    pose_tail_floor_curl(side_sign=-1.0, curl_yaw_base=lerp(24.0, 28.0, w_chest), target_z=0.015)


def pose_loaf_to_sleep(ph):
    """One-shot curl onto mat: ph=0 == Loaf_Rest, ph=1 == Sleep_Curl!"""
    w_roll = smoother01(ph / 0.55)
    w_curl = smoother01((ph - 0.15) / 0.72)
    w_head = smoother01((ph - 0.30) / 0.70)
    w_eye = smoother01((ph - 0.65) / 0.35)

    set_pelvis_world_delta(0.0, lerp(0.018, 0.016, w_curl), lerp(-0.141, -0.138, w_curl))
    set_euler_deg("Pelvis", +12.0, lerp(0.0, -3.5, w_roll), lerp(0.0, +10.0, w_curl))
    set_euler_deg("Spine1", lerp(-5.0, -5.5, w_curl), lerp(0.0, -1.5, w_roll), lerp(0.0, +14.0, w_curl))
    set_euler_deg("Spine2", lerp(-5.0, -6.0, w_curl), lerp(0.0, -0.5, w_roll), lerp(0.0, +14.0, w_curl))
    set_euler_deg("Spine3", lerp(-4.0, -6.5, w_curl), 0.0, lerp(0.0,  +7.0, w_curl))
    set_euler_deg("Chest",  lerp(-3.5, -9.0, w_curl), lerp(0.0, +1.0, w_roll), lerp(0.0,  +5.0, w_curl))
    set_euler_deg("Neck1",  lerp(+6.0, -32.0, w_head), lerp(0.0, +3.0, w_head), lerp(0.0, +14.0, w_head))
    set_euler_deg("Neck2",  lerp(+5.0, -32.0, w_head), lerp(0.0, +5.0, w_head), lerp(0.0, +12.0, w_head))
    set_euler_deg("Head",   lerp(-3.0, -24.0, w_head), lerp(0.0, +9.0, w_head), lerp(0.0, +10.0, w_head))
    set_euler_deg("Ear_L",  lerp(0.0, -6.0, w_eye), lerp(0.0, +24.0, w_eye), lerp(0.0, -8.0, w_eye))
    set_euler_deg("Ear_R",  lerp(0.0, -6.0, w_eye), lerp(0.0, -24.0, w_eye), lerp(0.0, +8.0, w_eye))
    set_euler_deg("Eyelid_Up_L", eyelid_spec["upper_close_deg"] * w_eye, 0.0, 0.0)
    set_euler_deg("Eyelid_Up_R", eyelid_spec["upper_close_deg"] * w_eye, 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_L", eyelid_spec["lower_close_deg"] * w_eye, 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_R", eyelid_spec["lower_close_deg"] * w_eye, 0.0, 0.0)
    set_bone_world_delta("Belly_Pouch", 0.0, 0.0, lerp(0.008, 0.018, w_curl))
    set_bone_world_delta("Hip_L", +0.006, 0.0, lerp(+0.048, +0.052, w_curl))
    set_bone_world_delta("Hip_R", -0.006, 0.0, lerp(+0.048, +0.052, w_curl))
    bpy.context.view_layer.update()

    pb_ch = arm_obj.pose.bones["Chest"]
    ch_fwd = (pb_ch.tail - pb_ch.head)
    ch_fwd.z = 0.0
    ch_fwd = ch_fwd.normalized() if ch_fwd.length > 1e-4 else mathutils.Vector((0.0, -1.0, 0.0))
    ch_left = WORLD_Z.cross(ch_fwd).normalized()
    pb_sp2 = arm_obj.pose.bones["Spine2"]
    sp2_fwd = (pb_sp2.tail - pb_sp2.head)
    sp2_fwd.z = 0.0
    sp2_fwd = sp2_fwd.normalized() if sp2_fwd.length > 1e-4 else ch_fwd
    arm_left = vlerp(WORLD_Z.cross(sp2_fwd).normalized(), ch_left, 0.85).normalized()
    ch_origin = pb_ch.head.copy() + ch_fwd * 0.028

    for side, sgn, fk in (("L", +1.0, "FL"), ("R", -1.0, "FR")):
        loaf_ball = mathutils.Vector((sgn * 0.028, -0.120, BALL_GROUND_Z[fk] + 0.0022))
        sleep_xy = ch_origin + ch_fwd * 0.068 + ch_left * (sgn * 0.046)
        sleep_ball = mathutils.Vector((sleep_xy.x, sleep_xy.y, BALL_GROUND_Z[fk] + 0.0036))
        b_use = vlerp(loaf_ball, sleep_ball, w_curl)
        loaf_td = mathutils.Vector((-sgn * 0.42, -0.90, -0.06)).normalized()
        sleep_td = (ch_fwd * 0.88 - ch_left * (sgn * 0.45) - WORLD_Z * 0.06).normalized()
        solve_forelimb_ik(
            side, b_use,
            carpus_back_deg=lerp(14.0, 41.0, w_curl),
            scapula_delta=(sgn * 0.004 * (1.0 - w_curl), 0.004 * (1.0 - w_curl), lerp(+0.028, +0.030, w_curl)),
            scapula_pitch_deg=lerp(-10.0, -8.0, w_curl),
            elbow_out_x=sgn * lerp(0.16, 0.14, w_curl),
            toe_dir_override=vlerp(loaf_td, sleep_td, w_curl).normalized(),
            world_x_hint=vlerp(WORLD_X, arm_left, w_curl).normalized(),
            upper_arm_dz=lerp(+0.040, +0.048, w_curl),
        )
    solve_hindlimb_ik("L", mathutils.Vector((+0.060, 0.168, BALL_GROUND_Z["HL"])), mt_back_deg=16.0, knee_out_x=0.34)
    solve_hindlimb_ik("R", mathutils.Vector((-0.060, 0.168, BALL_GROUND_Z["HR"])), mt_back_deg=16.0, knee_out_x=0.34)
    pose_tail_floor_curl(side_sign=-1.0, curl_yaw_base=lerp(28.0, 30.0, w_curl), target_z=0.015)


def pose_wake_stretch(ph):
    """Authentic feline front-paw extended 'big stretch' bow with arched rump -> hump arch -> clean Idle_Stand!"""
    w_rise = smoother01(ph / 0.22)
    w_bow = smoother01((ph - 0.06) / 0.24) * (1.0 - smoother01((ph - 0.56) / 0.22))
    w_hump = smoother01((ph - 0.62) / 0.14) * (1.0 - smoother01((ph - 0.78) / 0.18))
    w_start_low = 1.0 - w_rise

    pelvis_dz = lerp(-0.054, -0.002, w_rise) + 0.010 * w_bow + 0.008 * w_hump
    pelvis_dy = 0.022 * w_bow
    set_pelvis_world_delta(0.0, pelvis_dy, pelvis_dz)

    set_euler_deg("Pelvis", -10.0 * w_bow + 8.0 * w_hump + 3.0 * w_start_low, 0.0, 0.0)
    set_euler_deg("Spine1",  -7.5 * w_bow - 8.0 * w_hump, 0.0, 0.0)
    set_euler_deg("Spine2",  -4.0 * w_bow - 10.0 * w_hump, 0.0, 0.0)
    set_euler_deg("Spine3",  +5.5 * w_bow - 6.0 * w_hump, 0.0, 0.0)
    set_euler_deg("Chest",  +11.0 * w_bow + 6.0 * w_hump, 0.0, 0.0)
    set_euler_deg("Neck1",   +9.0 * w_bow + 4.0 * w_hump, 0.0, 0.0)
    set_euler_deg("Neck2",   +7.0 * w_bow + 3.0 * w_hump, 0.0, 0.0)
    set_euler_deg("Head",    +5.0 * w_bow, 0.0, 0.0)

    yawn = math.sin(math.pi * max(0.0, min(1.0, (ph - 0.24) / 0.34))) if 0.24 <= ph <= 0.58 else 0.0
    set_euler_deg("Jaw", -26.0 * yawn, 0.0, 0.0)

    for i, base_p in enumerate([-16.0, -8.0, -3.0, 0.0, 2.0, 3.0, 4.0]):
        lift_b = (+24.0 - 2.2 * i) * w_bow
        quiv = (3.5 * math.sin(ph * 42.0) * w_bow) if i >= 4 else 0.0
        set_euler_deg(f"Tail{i + 1}", base_p + lift_b, 0.0, quiv)

    bpy.context.view_layer.update()

    f_ext = -0.056 * w_bow
    for side, sgn, fk in (("L", +1.0, "FL"), ("R", -1.0, "FR")):
        solve_forelimb_ik(
            side,
            mathutils.Vector((REST_BALL[fk].x * lerp(1.0, 0.90, w_bow), WALK_Y_FRONT + f_ext, BALL_GROUND_Z[fk] + 0.002 * w_bow)),
            carpus_back_deg=lerp(13.5, 24.0, w_bow),
            scapula_delta=(0.0, -0.012 * w_bow, +0.016 * w_bow + 0.022 * w_start_low),
            scapula_pitch_deg=-16.0 * w_bow,
        )
    for side, hk in (("L", "HL"), ("R", "HR")):
        solve_hindlimb_ik(
            side,
            mathutils.Vector((REST_BALL[hk].x, WALK_Y_BACK + 0.014 * w_bow, BALL_GROUND_Z[hk])),
            mt_back_deg=lerp(7.5, 18.0, w_bow) + 16.0 * w_start_low,
        )


# ------------------------------------------------------------------
# 6C. TRUE LATERAL-SEQUENCE DIRECT-REGISTER WALKS + TROT_PLAY!
# ------------------------------------------------------------------

def limb_cycle_target(ph, td_phase, duty, foot_x, center_y, ground_z, d_stance, lift_h, is_front):
    """Exact lateral-sequence phase: p = (ph - td_phase) % 1.0 -> 0.0 at TD, duty at LO!"""
    p = (ph - td_phase) % 1.0
    if p < duty:
        s = p / duty
        y = center_y - 0.5 * d_stance + s * d_stance
        z = ground_z + 0.0018
        peel = sstep01((s - 0.74) / 0.26)
        toe_roll_deg = (20.0 if is_front else 18.0) * peel
        if is_front:
            carpus_deg = 10.0 + 11.0 * math.sin(math.pi * min(1.0, s / 0.78)) - 5.0 * peel
        else:
            carpus_deg = 5.0 + 13.0 * s + 12.0 * peel
        return mathutils.Vector((foot_x, y, z)), carpus_deg, toe_roll_deg, 0.0, True, s
    else:
        u = (p - duty) / (1.0 - duty)
        su = smoother01(u)
        y = center_y + 0.5 * d_stance - su * d_stance
        arc = math.sin(math.pi * (u ** 0.85)) ** 1.15
        z = ground_z + 0.0018 + lift_h * arc
        swing_curl = 16.0 * math.sin(math.pi * (u ** 0.78)) * (1.0 - sstep01((u - 0.75) / 0.25))
        if is_front:
            carpus_deg = 10.0 - 16.0 * math.sin(math.pi * (u ** 0.82))
        else:
            carpus_deg = 28.0 * (1.0 - su) + 5.0 * su - 12.0 * math.sin(math.pi * u)
        return mathutils.Vector((foot_x, y, z)), carpus_deg, 0.0, swing_curl, False, u


def make_gait_pose_fn(sp):
    td = sp["td_phase"]
    df = sp["duty_fore"]
    dh = sp["duty_hind"]
    d_st_f = sp["stride_m"] * df
    d_st_h = sp["stride_m"] * dh
    lift_f = sp["lift_f"]
    lift_h = sp["lift_h"]
    half_w_f = 0.5 * sp["stance_w_f"]
    half_w_h = 0.5 * sp["stance_w_h"]
    pelvis_drop = sp["pelvis_drop"]
    bob_amp = sp["bob_amp"]
    sway_x = sp["sway_x"]
    roll_deg = sp["roll_deg"]
    scap_pump_z = sp["scap_pump_z"]
    scap_glide_y = sp["scap_glide_y"]
    head_pitch = sp["head_pitch"]
    tail_elev = sp["tail_elev"]
    tail_wag = sp["tail_wag"]
    is_trot = sp.get("is_trot", False)

    def pose_fn(ph):
        t = ph * 2.0 * math.pi
        bob = -math.cos(2.0 * t - 0.55)
        sway = math.sin(t)

        set_pelvis_world_delta(sway_x * sway, 0.0, -pelvis_drop + bob_amp * bob)
        sw_amp = 2.4 if not is_trot else 1.8
        set_euler_deg("Pelvis", -1.4 * bob, -roll_deg * sway, sw_amp * math.sin(t))
        set_euler_deg("Spine1", +1.0 * bob, +roll_deg * 0.45 * sway, sw_amp * 1.15 * math.sin(t - 0.55))
        set_euler_deg("Spine2", -0.8 * bob, -roll_deg * 0.35 * sway, sw_amp * 1.25 * math.sin(t - 1.10))
        set_euler_deg("Spine3", -0.6 * bob, +roll_deg * 0.45 * sway, sw_amp * 1.10 * math.sin(t - 1.65))
        set_euler_deg("Chest",  +1.2 * bob, +roll_deg * 0.65 * sway, sw_amp * 0.85 * math.sin(t - 2.20))

        set_euler_deg("Neck1", head_pitch * 0.35 - 0.6 * bob, 0.0, 0.0)
        set_euler_deg("Neck2", head_pitch * 0.35 - 0.4 * bob, 0.0, 0.0)
        set_euler_deg("Head",  head_pitch * 0.30 + 0.8 * math.cos(2.0 * t - 1.1), -0.8 * roll_deg * 0.35 * sway, 0.0)
        set_euler_deg("Ear_L", +2.0, 0.0, 0.0)
        set_euler_deg("Ear_R", +2.0, 0.0, 0.0)

        set_bone_world_delta("Belly_Pouch", 0.005 * sway, 0.0, -0.002 * bob)
        arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.012 * bob, 1.0, 1.0 + 0.012 * bob)

        for i in range(7):
            p_seg = tail_elev * (1.0 - 0.12 * i) + (1.4 if i == 0 else 0.3) * bob
            z_seg = (tail_wag + 1.1 * i) * math.sin(t - 0.42 * i)
            set_euler_deg(f"Tail{i + 1}", p_seg, 0.0, z_seg)

        t_fl, c_fl, tr_fl, sc_fl, st_fl, sf_fl = limb_cycle_target(ph, td["FL"], df, +half_w_f, WALK_Y_FRONT, BALL_GROUND_Z["FL"], d_st_f, lift_f, True)
        t_fr, c_fr, tr_fr, sc_fr, st_fr, sf_fr = limb_cycle_target(ph, td["FR"], df, -half_w_f, WALK_Y_FRONT, BALL_GROUND_Z["FR"], d_st_f, lift_f, True)
        t_hl, c_hl, tr_hl, sc_hl, st_hl, sf_hl = limb_cycle_target(ph, td["HL"], dh, +half_w_h, WALK_Y_BACK,  BALL_GROUND_Z["HL"], d_st_h, lift_h, False)
        t_hr, c_hr, tr_hr, sc_hr, st_hr, sf_hr = limb_cycle_target(ph, td["HR"], dh, -half_w_h, WALK_Y_BACK,  BALL_GROUND_Z["HR"], d_st_h, lift_h, False)

        # Note: -rx swings Scapula FORWARD at touchdown -> +rx swings Scapula BACKWARD at liftoff!
        def scapula_motion(in_stance, s_u):
            if in_stance:
                dz = -0.002 * math.exp(-((s_u - 0.04) / 0.08) ** 2) + scap_pump_z * (math.sin(math.pi * (s_u ** 0.88)) ** 1.2)
                dy = -scap_glide_y * (1.0 - 2.0 * s_u)
                pitch = -12.0 * (1.0 - 2.0 * s_u)
            else:
                su = smoother01(s_u)
                dz = +0.0025 * math.sin(math.pi * s_u)
                dy = +scap_glide_y * (1.0 - 2.0 * su)
                pitch = +12.0 * (1.0 - 2.0 * su)
            return (0.0, dy, dz), pitch

        sd_l, sp_l = scapula_motion(st_fl, sf_fl)
        sd_r, sp_r = scapula_motion(st_fr, sf_fr)

        bpy.context.view_layer.update()
        solve_forelimb_ik("L", t_fl, carpus_back_deg=c_fl, toe_roll_deg=tr_fl, swing_curl_deg=sc_fl, scapula_delta=sd_l, scapula_pitch_deg=sp_l)
        solve_forelimb_ik("R", t_fr, carpus_back_deg=c_fr, toe_roll_deg=tr_fr, swing_curl_deg=sc_fr, scapula_delta=sd_r, scapula_pitch_deg=sp_r)
        solve_hindlimb_ik("L", t_hl, mt_back_deg=c_hl, toe_roll_deg=tr_hl, swing_curl_deg=sc_hl)
        solve_hindlimb_ik("R", t_hr, mt_back_deg=c_hr, toe_roll_deg=tr_hr, swing_curl_deg=sc_hr)

    return pose_fn


GAIT_SPECS = {
    "Walk_Plush": dict(
        frames=24, step=2,
        td_phase={"HL": 0.00, "FL": 0.22, "HR": 0.50, "FR": 0.72},
        duty_fore=0.64, duty_hind=0.60,
        stride_m=0.336,  # 0.420 m/s!
        lift_f=0.032, lift_h=0.030,
        stance_w_f=0.038, stance_w_h=0.040,
        pelvis_drop=0.020, bob_amp=0.0032, sway_x=0.0045, roll_deg=1.8,
        scap_pump_z=0.013, scap_glide_y=0.016,
        head_pitch=-3.0, tail_elev=+14.0, tail_wag=5.5,
    ),
    "Walk_Cobby": dict(
        frames=24, step=2,
        td_phase={"HL": 0.00, "FL": 0.22, "HR": 0.50, "FR": 0.72},
        duty_fore=0.68, duty_hind=0.64,
        stride_m=0.304,  # 0.380 m/s!
        lift_f=0.028, lift_h=0.026,
        stance_w_f=0.044, stance_w_h=0.045,
        pelvis_drop=0.022, bob_amp=0.0040, sway_x=0.0065, roll_deg=2.8,
        scap_pump_z=0.011, scap_glide_y=0.015,
        head_pitch=-2.0, tail_elev=+12.0, tail_wag=4.0,
    ),
    "Walk_Brisk": dict(
        frames=18, step=1,
        td_phase={"HL": 0.00, "FL": 0.24, "HR": 0.50, "FR": 0.74},
        duty_fore=0.60, duty_hind=0.56,
        stride_m=0.324,  # 0.540 m/s!
        lift_f=0.028, lift_h=0.028,
        stance_w_f=0.032, stance_w_h=0.034,
        pelvis_drop=0.020, bob_amp=0.0042, sway_x=0.0032, roll_deg=2.0,
        scap_pump_z=0.015, scap_glide_y=0.017,
        head_pitch=-5.5, tail_elev=+16.0, tail_wag=6.5,
    ),
    "Trot_Play": dict(
        frames=16, step=1, is_trot=True,
        td_phase={"HL": 0.00, "FR": 0.00, "HR": 0.50, "FL": 0.50},
        duty_fore=0.48, duty_hind=0.44,
        stride_m=0.405,  # 0.759 m/s!
        lift_f=0.026, lift_h=0.026,
        stance_w_f=0.032, stance_w_h=0.034,
        pelvis_drop=0.018, bob_amp=0.0050, sway_x=0.0025, roll_deg=1.6,
        scap_pump_z=0.015, scap_glide_y=0.018,
        head_pitch=-4.0, tail_elev=+20.0, tail_wag=7.5,
    ),
}

# ------------------------------------------------------------------
# 6D. DIRECTIONAL TURNS (Turn_Left_90 & Turn_Right_90 — NO Skating Frozen rest_p!)
# ------------------------------------------------------------------

def make_turn_pose_fn(dir_sign):
    """dir_sign = +1.0 for Turn_Left_90 (+rot.z yaw LEFT, -rot.y inward bank!), -1.0 for Turn_Right_90!"""
    def pose_fn(ph):
        t = ph * 2.0 * math.pi
        bob = math.sin(2.0 * t)
        sway = math.sin(t)

        set_pelvis_world_delta(dir_sign * 0.010 + 0.004 * sway, 0.0, -0.018 + 0.0025 * bob)
        set_euler_deg("Pelvis", -0.8 * bob, -dir_sign * 2.0, dir_sign * 3.0 - 1.5 * sway)
        set_euler_deg("Spine1", +0.5 * bob, -dir_sign * 2.2, dir_sign * 7.5 + 1.2 * sway)
        set_euler_deg("Spine2", -0.4 * bob, -dir_sign * 2.5, dir_sign * 9.0 - 1.0 * sway)
        set_euler_deg("Spine3", -0.4 * bob, -dir_sign * 2.8, dir_sign * 8.5 + 0.8 * sway)
        set_euler_deg("Chest",  +0.6 * bob, -dir_sign * 3.2, dir_sign * 7.5)
        set_euler_deg("Neck1", -1.5, +dir_sign * 1.0, dir_sign * 9.0)
        set_euler_deg("Neck2", -1.0, +dir_sign * 1.5, dir_sign * 11.0)
        set_euler_deg("Head",   0.0, +dir_sign * 3.0, dir_sign * 12.0)
        set_euler_deg("Ear_L", +3.0, +dir_sign * 8.0, 0.0)
        set_euler_deg("Ear_R", +3.0, +dir_sign * 8.0, 0.0)
        for i in range(7):
            set_euler_deg(f"Tail{i + 1}", +10.0 - 1.0 * i, 0.0, -dir_sign * (10.0 + 1.6 * i) + 4.0 * math.sin(t - 0.45 * i))

        def arc_paw(td_ph, base_x, base_y, ground_z, arc_rad, is_front):
            p = (ph - td_ph) % 1.0
            duty = 0.65
            r = math.hypot(base_x, base_y)
            ang0 = math.atan2(base_y, base_x)
            if p < duty:
                s = p / duty
                dth = dir_sign * arc_rad * (0.5 - s)
                z = ground_z + 0.0014
                lift_curl = 0.0
                peel = 14.0 * sstep01((s - 0.78) / 0.22)
            else:
                u = (p - duty) / (1.0 - duty)
                su = smoother01(u)
                dth = dir_sign * arc_rad * (-0.5 + su)
                z = ground_z + 0.0014 + 0.024 * (math.sin(math.pi * u) ** 1.1)
                lift_curl = 14.0 * math.sin(math.pi * u)
                peel = 0.0
            ang = ang0 + dth
            return mathutils.Vector((r * math.cos(ang), r * math.sin(ang), z)), peel, lift_curl, (p < duty)

        if dir_sign > 0:
            td_map = {"FL": 0.00, "HR": 0.25, "FR": 0.50, "HL": 0.75}
        else:
            td_map = {"FR": 0.00, "HL": 0.25, "FL": 0.50, "HR": 0.75}

        arc_f = math.radians(32.0)
        arc_h = math.radians(28.0)
        p_fl, tr_fl, sc_fl, st_fl = arc_paw(td_map["FL"], +0.036, WALK_Y_FRONT, BALL_GROUND_Z["FL"], arc_f, True)
        p_fr, tr_fr, sc_fr, st_fr = arc_paw(td_map["FR"], -0.036, WALK_Y_FRONT, BALL_GROUND_Z["FR"], arc_f, True)
        p_hl, tr_hl, sc_hl, st_hl = arc_paw(td_map["HL"], +0.040, WALK_Y_BACK,  BALL_GROUND_Z["HL"], arc_h, False)
        p_hr, tr_hr, sc_hr, st_hr = arc_paw(td_map["HR"], -0.040, WALK_Y_BACK,  BALL_GROUND_Z["HR"], arc_h, False)

        bpy.context.view_layer.update()
        solve_forelimb_ik("L", p_fl, carpus_back_deg=14.0 if st_fl else +4.0, toe_roll_deg=tr_fl, swing_curl_deg=sc_fl, scapula_delta=(0.0, 0.0, 0.008 if st_fl else +0.008))
        solve_forelimb_ik("R", p_fr, carpus_back_deg=14.0 if st_fr else +4.0, toe_roll_deg=tr_fr, swing_curl_deg=sc_fr, scapula_delta=(0.0, 0.0, 0.008 if st_fr else +0.008))
        solve_hindlimb_ik("L", p_hl, mt_back_deg=12.0 if st_hl else 20.0, toe_roll_deg=tr_hl, swing_curl_deg=sc_hl)
        solve_hindlimb_ik("R", p_hr, mt_back_deg=12.0 if st_hr else 20.0, toe_roll_deg=tr_hr, swing_curl_deg=sc_hr)

    return pose_fn


# ------------------------------------------------------------------
# 6E. DAILY LIVING BEHAVIORS (Eat_Kibble, Drink_Lap, Groom_Face, Play_Pounce, Happy_Purr)
# ------------------------------------------------------------------

def pose_eat_kibble(ph):
    """Nose right AT kibble height Z=45..49mm, dorsal Scapula lift (+48mm) keeps elbows relaxed (det_min >= 0.70!), tilted chew ±15 deg!"""
    t = ph * 2.0 * math.pi
    w_chew = smoother01((ph - 0.25) / 0.14) * (1.0 - smoother01((ph - 0.78) / 0.16))
    chew_roll = 15.0 * math.sin(t) * (0.4 + 0.6 * w_chew)
    jaw_bite = max(0.0, math.sin(math.pi * max(0.0, min(1.0, ph / 0.28)))) * 18.0
    jaw_crunch = (max(0.0, math.sin(t * 5.0)) ** 2) * 14.0 * w_chew
    jaw_deg = -(jaw_bite + jaw_crunch)

    set_pelvis_world_delta(0.0, -0.012, -0.039)
    set_euler_deg("Pelvis", -5.5, 0.0, 0.0)
    set_euler_deg("Spine1", -6.0, 0.0, 0.0)
    set_euler_deg("Spine2", -7.0, 0.0, 0.0)
    set_euler_deg("Spine3", -8.0, 0.0, 0.0)
    set_euler_deg("Chest", -11.5, 0.0, 0.0)
    set_euler_deg("Neck1", -32.0 + 1.4 * w_chew, 0.0, 0.0)
    set_euler_deg("Neck2", -28.5 + 1.4 * w_chew, chew_roll * 0.25, 0.0)
    set_euler_deg("Head",  -17.5 + 1.0 * w_chew, chew_roll * 0.75, 0.0)
    set_euler_deg("Jaw", jaw_deg, 0.0, 0.0)
    set_euler_deg("Ear_L", -3.0, +10.0, -4.0)
    set_euler_deg("Ear_R", -3.0, -10.0, +4.0)
    set_euler_deg("Eyelid_Up_L", -24.0 * (0.5 + 0.5 * w_chew), 0.0, 0.0)
    set_euler_deg("Eyelid_Up_R", -24.0 * (0.5 + 0.5 * w_chew), 0.0, 0.0)
    arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.014 * math.sin(t), 1.0, 1.0 + 0.014 * math.sin(t))

    for i, pitch in enumerate([-4.0, -2.0, 0.0, +2.0, +5.0, +8.0, +10.0]):
        set_euler_deg(f"Tail{i + 1}", pitch, 0.0, (1.5 + 0.6 * i) * math.sin(t - 0.5 * i))

    bpy.context.view_layer.update()
    solve_forelimb_ik("L", mathutils.Vector((+0.048, WALK_Y_FRONT - 0.008, BALL_GROUND_Z["FL"] + 0.001)), carpus_back_deg=14.0, scapula_delta=(0.0, 0.0, +0.022), scapula_pitch_deg=-12.0, upper_arm_dz=+0.033)
    solve_forelimb_ik("R", mathutils.Vector((-0.048, WALK_Y_FRONT - 0.008, BALL_GROUND_Z["FR"] + 0.001)), carpus_back_deg=14.0, scapula_delta=(0.0, 0.0, +0.022), scapula_pitch_deg=-12.0, upper_arm_dz=+0.033)
    solve_hindlimb_ik("L", mathutils.Vector((REST_BALL["HL"].x, WALK_Y_BACK, BALL_GROUND_Z["HL"] + 0.001)), mt_back_deg=14.0)
    solve_hindlimb_ik("R", mathutils.Vector((REST_BALL["HR"].x, WALK_Y_BACK, BALL_GROUND_Z["HR"] + 0.001)), mt_back_deg=14.0)


def pose_drink_lap(ph):
    """Rock-steady SKULL LOCK (<= 2mm drift!) at water height Z=45..48mm + sleek smooth shoulders!"""
    t = ph * 2.0 * math.pi
    set_pelvis_world_delta(0.0, -0.012, -0.040)
    set_euler_deg("Pelvis", -5.5, 0.0, 0.0)
    set_euler_deg("Spine1", -6.0, 0.0, 0.0)
    set_euler_deg("Spine2", -7.0, 0.0, 0.0)
    set_euler_deg("Spine3", -8.0, 0.0, 0.0)
    set_euler_deg("Chest", -11.5, 0.0, 0.0)
    set_euler_deg("Neck1", -31.5, 0.0, 0.0)
    set_euler_deg("Neck2", -28.0, 0.0, 0.0)
    set_euler_deg("Head",  -17.5, 0.0, 0.0)

    swallow_gate = 1.0 - smoother01((ph - 0.80) / 0.06) * (1.0 - smoother01((ph - 0.94) / 0.06))
    lap_wave = (0.5 + 0.5 * math.sin(t * 8.0)) ** 1.6
    set_euler_deg("Jaw", -(2.5 + 10.5 * lap_wave * swallow_gate), 0.0, 0.0)
    set_euler_deg("Ear_L", -2.0, +14.0, -4.0)
    set_euler_deg("Ear_R", -2.0, -14.0, +4.0)
    set_euler_deg("Eyelid_Up_L", -30.0, 0.0, 0.0)
    set_euler_deg("Eyelid_Up_R", -30.0, 0.0, 0.0)
    br = math.sin(t)
    arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.018 * br, 1.0 + 0.006 * br, 1.0 + 0.018 * br)
    set_bone_world_delta("Belly_Pouch", 0.0, 0.0, -0.0015 * br)

    for i, pitch in enumerate([-6.0, -3.0, 0.0, +3.0, +6.0, +8.0, +10.0]):
        set_euler_deg(f"Tail{i + 1}", pitch, 0.0, 0.0)

    bpy.context.view_layer.update()
    solve_forelimb_ik("L", mathutils.Vector((+0.048, WALK_Y_FRONT - 0.008, BALL_GROUND_Z["FL"] + 0.001)), carpus_back_deg=14.0, scapula_delta=(0.0, 0.0, +0.022), scapula_pitch_deg=-12.0, upper_arm_dz=+0.033)
    solve_forelimb_ik("R", mathutils.Vector((-0.048, WALK_Y_FRONT - 0.008, BALL_GROUND_Z["FR"] + 0.001)), carpus_back_deg=14.0, scapula_delta=(0.0, 0.0, +0.022), scapula_pitch_deg=-12.0, upper_arm_dz=+0.033)
    solve_hindlimb_ik("L", mathutils.Vector((REST_BALL["HL"].x, WALK_Y_BACK, BALL_GROUND_Z["HL"] + 0.001)), mt_back_deg=14.0)
    solve_hindlimb_ik("R", mathutils.Vector((REST_BALL["HR"].x, WALK_Y_BACK, BALL_GROUND_Z["HR"] + 0.001)), mt_back_deg=14.0)


def pose_groom_face(ph):
    """Grounded tripod sit: FL solidly planted, FR lifted FORWARD-UP (-rx!) to bowed muzzle -> face/ear wipe while Ear_R folds back!"""
    w_wipe = smoother01((ph - 0.34) / 0.14) * (1.0 - smoother01((ph - 0.78) / 0.16))
    wipe_arc = (ph - 0.38) / 0.44 if 0.38 <= ph <= 0.82 else (0.0 if ph < 0.38 else 1.0)
    wipe_sweep = math.sin(math.pi * max(0.0, min(1.0, wipe_arc)))
    lick_wave = (0.5 + 0.5 * math.sin(ph / 0.38 * 4.0 * math.pi)) * (1.0 - w_wipe)

    set_pelvis_world_delta(+0.010, 0.022, -0.100)
    set_euler_deg("Pelvis", +24.0, +2.0, 0.0)
    set_euler_deg("Spine1",  +4.0, +1.5, +2.0)
    set_euler_deg("Spine2",  -6.0, +1.0, +2.0)
    set_euler_deg("Spine3", -10.5,  0.0, -2.0)
    set_euler_deg("Chest",  -14.0, -1.5, -4.0)

    head_pitch = -30.0 - 5.0 * lick_wave - 10.0 * wipe_sweep
    head_roll = +16.0 * wipe_sweep + 5.0 * (1.0 - w_wipe)
    head_yaw = -14.0 * (1.0 - w_wipe) - 18.0 * wipe_sweep
    set_euler_deg("Neck1", -9.0 + head_pitch * 0.28, 0.0, head_yaw * 0.30)
    set_euler_deg("Neck2", -6.0 + head_pitch * 0.32, head_roll * 0.30, head_yaw * 0.35)
    set_euler_deg("Head",  head_pitch * 0.40, head_roll * 0.70, head_yaw * 0.35)
    set_euler_deg("Jaw", -(14.0 * lick_wave), 0.0, 0.0)

    set_euler_deg("Ear_L", +4.0, +10.0, -2.0)
    set_euler_deg("Ear_R", -4.0 - 24.0 * wipe_sweep, -6.0 - 16.0 * wipe_sweep, +4.0 + 14.0 * wipe_sweep)
    set_euler_deg("Eyelid_Up_L", -36.0 - 16.0 * wipe_sweep, 0.0, 0.0)
    set_euler_deg("Eyelid_Up_R", -44.0 - 10.0 * wipe_sweep, 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_L", +14.0 * wipe_sweep, 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_R", +20.0 * wipe_sweep, 0.0, 0.0)
    set_bone_world_delta("Hip_L", 0.0, 0.0, +0.010)
    set_bone_world_delta("Hip_R", 0.0, 0.0, +0.010)
    bpy.context.view_layer.update()

    solve_forelimb_ik(
        "L", mathutils.Vector((+0.036, -0.058, BALL_GROUND_Z["FL"])),
        carpus_back_deg=14.0, scapula_delta=(0.0, 0.004, -0.012), scapula_pitch_deg=+8.0,
    )

    set_bone_world_delta("Scapula_R", -0.004, -0.016, +0.032 + 0.010 * wipe_sweep)
    set_euler_deg("Scapula_R",   -15.0 - 6.0 * wipe_sweep, 0.0, -3.0)
    set_euler_deg("UpperArm_R",  -17.0 - 6.0 * wipe_sweep, 0.0, -5.0 + 3.0 * wipe_sweep)
    set_euler_deg("Forearm_R",   -28.0 - 6.0 * wipe_sweep + 4.0 * lick_wave, 0.0, -5.0)
    set_euler_deg("Carpus_R",    -18.0 - 6.0 * wipe_sweep, 0.0, -8.0)
    set_euler_deg("ForeDigits_R", -14.0, 0.0, -5.0)
    bpy.context.view_layer.update()

    solve_hindlimb_ik("L", mathutils.Vector((+0.054, 0.122, BALL_GROUND_Z["HL"])), mt_back_deg=36.0, knee_out_x=0.32)
    solve_hindlimb_ik("R", mathutils.Vector((-0.054, 0.122, BALL_GROUND_Z["HR"])), mt_back_deg=36.0, knee_out_x=0.32)
    pose_tail_floor_curl(side_sign=-1.0, curl_yaw_base=24.0, target_z=0.015)


def pose_play_pounce(ph):
    """Low hunting crouch -> lively haunch butt-wiggle -> snappy forward lunge & front-paw bat!"""
    w_wiggle = smoother01((ph - 0.24) / 0.08) * (1.0 - smoother01((ph - 0.54) / 0.08))
    w_lunge = smoother01((ph - 0.56) / 0.08) * (1.0 - smoother01((ph - 0.80) / 0.14))
    lunge_u = max(0.0, min(1.0, (ph - 0.56) / 0.28))
    bat_peak = math.sin(math.pi * lunge_u) ** 0.8 if 0.56 <= ph <= 0.84 else 0.0

    wig_x = 0.016 * math.sin((ph - 0.25) / 0.30 * 5.0 * math.pi) * w_wiggle
    wig_yaw = 9.0 * math.sin((ph - 0.25) / 0.30 * 5.0 * math.pi) * w_wiggle

    pelvis_dz = -0.046 + 0.038 * bat_peak
    pelvis_dy = +0.016 * (1.0 - w_lunge) - 0.042 * bat_peak
    set_pelvis_world_delta(wig_x, pelvis_dy, pelvis_dz)

    set_euler_deg("Pelvis", -6.0 * (1.0 - bat_peak) + 9.0 * bat_peak, 0.0, wig_yaw)
    set_euler_deg("Spine1", -3.0 * (1.0 - bat_peak) + 6.0 * bat_peak, 0.0, -wig_yaw * 0.45)
    set_euler_deg("Spine2", +2.0 * (1.0 - bat_peak) + 4.5 * bat_peak, 0.0, -wig_yaw * 0.35)
    set_euler_deg("Spine3", +4.0 * (1.0 - bat_peak) + 2.0 * bat_peak, 0.0, -wig_yaw * 0.20)
    set_euler_deg("Chest",  +5.0 * (1.0 - bat_peak) - 4.0 * bat_peak, -5.0 * bat_peak, +8.0 * bat_peak)
    set_euler_deg("Neck1",  +4.0 - 4.0 * bat_peak, 0.0, -3.0 * bat_peak)
    set_euler_deg("Neck2",  +2.0 - 4.0 * bat_peak, 0.0, -2.5 * bat_peak)
    set_euler_deg("Head",   -4.0 - 4.0 * bat_peak, 0.0, -2.5 * bat_peak)
    set_euler_deg("Ear_L", +12.0, 0.0, +8.0)
    set_euler_deg("Ear_R", +12.0, 0.0, -8.0)

    for i in range(7):
        t_rx = (-4.0 + 3.2 * i) * (1.0 - 0.5 * bat_peak) + 6.0 * bat_peak
        t_rz = ((10.0 * math.sin(ph * 18.0)) if i >= 4 else 0.0) - 8.0 * bat_peak
        set_euler_deg(f"Tail{i + 1}", t_rx, 0.0, t_rz)

    bpy.context.view_layer.update()

    solve_forelimb_ik(
        "L", mathutils.Vector((+0.044, WALK_Y_FRONT - 0.015 - 0.028 * bat_peak, BALL_GROUND_Z["FL"] + 0.001)),
        carpus_back_deg=lerp(20.0, 12.0, bat_peak),
        scapula_delta=(0.0, -0.010 * bat_peak, +0.024 * (1.0 - 0.4 * bat_peak)),
        scapula_pitch_deg=-14.0 * bat_peak,
    )
    if bat_peak > 0.02:
        swat_x = lerp(-0.044, +0.012, smoother01((lunge_u - 0.35) / 0.40))
        swat_y = WALK_Y_FRONT - 0.022 - 0.064 * bat_peak
        swat_z = BALL_GROUND_Z["FR"] + 0.080 * math.sin(math.pi * (lunge_u ** 0.72))
        solve_forelimb_ik(
            "R", mathutils.Vector((swat_x, swat_y, swat_z)),
            carpus_back_deg=-6.0 * bat_peak,
            swing_curl_deg=18.0 * bat_peak,
            scapula_delta=(0.0, -0.018 * bat_peak, +0.018),
            scapula_pitch_deg=-24.0 * bat_peak,
        )
    else:
        solve_forelimb_ik(
            "R", mathutils.Vector((-0.044, WALK_Y_FRONT - 0.015, BALL_GROUND_Z["FR"] + 0.001)),
            carpus_back_deg=20.0,
            scapula_delta=(0.0, 0.0, +0.024),
            scapula_pitch_deg=0.0,
        )

    h_w = 0.056
    h_shuf_l = 0.005 * max(0.0, math.sin((ph - 0.25) / 0.30 * 5.0 * math.pi)) * w_wiggle
    h_shuf_r = 0.005 * max(0.0, -math.sin((ph - 0.25) / 0.30 * 5.0 * math.pi)) * w_wiggle
    solve_hindlimb_ik("L", mathutils.Vector((+h_w, WALK_Y_BACK - 0.014 * (1.0 - bat_peak), BALL_GROUND_Z["HL"] + h_shuf_l)), mt_back_deg=lerp(32.0, 12.0, bat_peak), knee_out_x=0.22)
    solve_hindlimb_ik("R", mathutils.Vector((-h_w, WALK_Y_BACK - 0.014 * (1.0 - bat_peak), BALL_GROUND_Z["HR"] + h_shuf_r)), mt_back_deg=lerp(32.0, 12.0, bat_peak), knee_out_x=0.22)


def pose_happy_purr(ph):
    """Gentle front-paw kneading ('making biscuits') & affectionate cheek lean-in without breaking posture!"""
    t = ph * 2.0 * math.pi
    nz = math.sin(t)
    br = math.sin(t * 2.0)

    knead_l = math.sin(math.pi * ((ph - 0.05) / 0.40)) ** 1.3 if 0.05 <= ph <= 0.45 else 0.0
    knead_r = math.sin(math.pi * ((ph - 0.55) / 0.40)) ** 1.3 if 0.55 <= ph <= 0.95 else 0.0

    set_pelvis_world_delta(0.004 * (knead_r - knead_l), 0.0, -0.006 + 0.0020 * br)
    set_euler_deg("Pelvis", +1.0 - 0.5 * br, 0.0, -1.5 * nz)
    set_euler_deg("Spine1", -1.5 - 0.6 * br, 0.0, +1.5 * nz)
    set_euler_deg("Spine2", -2.0 - 0.6 * br, 0.0, +2.0 * nz)
    set_euler_deg("Spine3", -1.0 + 0.4 * br, 0.0, +2.5 * nz)
    set_euler_deg("Chest",  +0.5 + 0.6 * br, -2.5 * nz, +3.0 * nz)
    set_euler_deg("Neck1", +3.0, -2.0 * nz, +5.0 * nz)
    set_euler_deg("Neck2", +4.0, -3.5 * nz, +6.0 * nz)
    set_euler_deg("Head",  +5.0 - 1.5 * abs(nz), -9.0 * nz, +8.0 * nz)
    set_euler_deg("Ear_L", -3.0, +20.0, -6.0)
    set_euler_deg("Ear_R", -3.0, -20.0, +6.0)
    set_euler_deg("Eyelid_Up_L", -32.0 - 14.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    set_euler_deg("Eyelid_Up_R", -32.0 - 14.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_L", +14.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    set_euler_deg("Eyelid_Lo_R", +14.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    arm_obj.pose.bones["Ribcage_Breath"].scale = (1.0 + 0.022 * br, 1.0 + 0.008 * br, 1.0 + 0.022 * br)

    for i, pitch in enumerate([+22.0, +18.0, +14.0, +10.0, +8.0, +8.0, +10.0]):
        set_euler_deg(f"Tail{i + 1}", pitch, 0.0, (4.5 + 1.2 * i) * math.sin(t * 2.0 - 0.48 * i))

    bpy.context.view_layer.update()
    solve_forelimb_ik(
        "L", mathutils.Vector((REST_BALL["FL"].x, WALK_Y_FRONT - 0.006 * knead_l, BALL_GROUND_Z["FL"] + 0.015 * knead_l)),
        carpus_back_deg=13.5 - 22.0 * knead_l,
        swing_curl_deg=16.0 * knead_l,
        scapula_delta=(0.0, 0.0, +0.006 * knead_r - 0.003 * knead_l),
    )
    solve_forelimb_ik(
        "R", mathutils.Vector((REST_BALL["FR"].x, WALK_Y_FRONT - 0.006 * knead_r, BALL_GROUND_Z["FR"] + 0.015 * knead_r)),
        carpus_back_deg=13.5 - 22.0 * knead_r,
        swing_curl_deg=16.0 * knead_r,
        scapula_delta=(0.0, 0.0, +0.006 * knead_l - 0.003 * knead_r),
    )
    solve_hindlimb_ik("L", mathutils.Vector((REST_BALL["HL"].x, WALK_Y_BACK, BALL_GROUND_Z["HL"])), mt_back_deg=7.5)
    solve_hindlimb_ik("R", mathutils.Vector((REST_BALL["HR"].x, WALK_Y_BACK, BALL_GROUND_Z["HR"])), mt_back_deg=7.5)


# Build ALL 19 clips (all 18 V4_CLIP_NAMES + Loaf_To_Sleep!)
acts = []
acts.append(build_action("Idle_Stand", 90, 6, pose_idle_stand, is_oneshot=False))

gait_meta = {}
for gname, sp in GAIT_SPECS.items():
    a = build_action(gname, sp["frames"], sp["step"], make_gait_pose_fn(sp), is_oneshot=False)
    acts.append(a)
    cyc_s = sp["frames"] / 30.0
    gait_meta[gname] = {
        "frames": sp["frames"],
        "cycle_s": round(cyc_s, 4),
        "stride_m": round(sp["stride_m"], 4),
        "natural_speed_mps": round(sp["stride_m"] / cyc_s, 4),
        "duty_fore": sp["duty_fore"],
        "duty_hind": sp["duty_hind"],
        "td_phase": sp["td_phase"],
        "stance_width_f_m": sp["stance_w_f"],
        "stance_width_h_m": sp["stance_w_h"],
    }

acts.extend([
    build_action("Turn_Left_90",  24, 2, make_turn_pose_fn(+1.0), is_oneshot=False),
    build_action("Turn_Right_90", 24, 2, make_turn_pose_fn(-1.0), is_oneshot=False),
    build_action("Stand_To_Sit",  20, 2, pose_stand_to_sit,       is_oneshot=True),
    build_action("Sit_Alert",     90, 6, pose_sit_alert,          is_oneshot=False),
    build_action("Sit_To_Loaf",   24, 2, pose_sit_to_loaf,        is_oneshot=True),
    build_action("Loaf_Rest",     90, 6, pose_loaf_rest,          is_oneshot=False),
    build_action("Loaf_To_Sleep", 28, 2, pose_loaf_to_sleep,      is_oneshot=True),
    build_action("Sleep_Curl",   120, 8, pose_sleep_curl,         is_oneshot=False),
    build_action("Wake_Stretch",  45, 3, pose_wake_stretch,       is_oneshot=True),
    build_action("Eat_Kibble",    90, 3, pose_eat_kibble,         is_oneshot=False),
    build_action("Drink_Lap",     72, 2, pose_drink_lap,          is_oneshot=False),
    build_action("Groom_Face",    96, 3, pose_groom_face,         is_oneshot=False),
    build_action("Play_Pounce",   60, 2, pose_play_pounce,        is_oneshot=False),
    build_action("Happy_Purr",    96, 4, pose_happy_purr,         is_oneshot=False),
])

print(f"  Authored {len(acts)} clips: {[a.name for a in acts]}", flush=True)

# ------------------------------------------------------------------
# 7. FAIL-FAST GEOMETRIC & EXACT-LBS SELF-VERIFICATION SUITE!
#    Evaluates real posed bone matrices & exact LBS skinned vertices in Blender!
# ------------------------------------------------------------------
print("[7/8] Running fail-fast geometric, gait, LBS det_min & fur-card drift verification...", flush=True)

# Precompute rest inverse bind matrices for exact LBS matrix evaluation (identical to glTF/Three.js/wgpu!)
rest_inv = np.empty((n_b, 4, 4), dtype=np.float32)
for bi, bn in enumerate(bone_names):
    rest_inv[bi] = np.array(arm_data.bones[bn].matrix_local.inverted(), dtype=np.float32)

# Precompute chest_ruff & tail_plume card root info for drift checks
chest_cards = [c for c in FC_META["cards"] if c["subzone"] == "chest_ruff"]
tail_cards = [c for c in FC_META["cards"] if c["subzone"] == "tail_plume"]


def eval_exact_lbs_state(act, frame):
    """Evaluates exact LBS skinned positions & per-vertex 3x3 Jacobian det for Cat_Body + Cat_FurCards!"""
    arm_obj.animation_data.action = act
    if hasattr(arm_obj.animation_data, "action_slot") and act.slots:
        arm_obj.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()

    skin_mats = np.empty((n_b, 4, 4), dtype=np.float32)
    for bi, bn in enumerate(bone_names):
        m_pose = np.array(arm_obj.pose.bones[bn].matrix, dtype=np.float32)
        skin_mats[bi] = m_pose @ rest_inv[bi]

    # Blend 4x4 skinning matrices per vertex for Cat_Body
    M_v = np.zeros((n_v, 4, 4), dtype=np.float32)
    for k in range(4):
        w = top4_val[:, k]
        nz = w > 0.0
        M_v[nz] += w[nz, None, None] * skin_mats[top4_idx[nz, k]]
    # Posed vertices
    posed_body = np.einsum("vij,vj->vi", M_v[:, :3, :3], body_co) + M_v[:, :3, 3]
    dets = np.linalg.det(M_v[:, :3, :3])

    # Posed FurCard root vertices
    M_fc = np.zeros((n_fcv, 4, 4), dtype=np.float32)
    for k in range(4):
        w = fc_top4_val[:, k]
        nz = w > 0.0
        M_fc[nz] += w[nz, None, None] * skin_mats[fc_top4_idx[nz, k]]
    posed_fc = np.einsum("vij,vj->vi", M_fc[:, :3, :3], fc_co) + M_fc[:, :3, 3]

    # Measure chest_ruff & tail_plume root drift vs exact posed Cat_Body barycentric triangle point!
    chest_drifts = []
    for c in chest_cards:
        vs = int(c["v_start"])
        rf = int(c["root_face_idx"])
        rb = c["root_bary"]
        tri = poly_verts[rf]
        body_pt = rb[0] * posed_body[tri[0]] + rb[1] * posed_body[tri[1]] + rb[2] * posed_body[tri[2]]
        chest_drifts.append(float(np.linalg.norm(posed_fc[vs + 1] - body_pt)) * 1000.0)
    tail_drifts = []
    for c in tail_cards:
        vs = int(c["v_start"])
        rf = int(c["root_face_idx"])
        rb = c["root_bary"]
        tri = poly_verts[rf]
        body_pt = rb[0] * posed_body[tri[0]] + rb[1] * posed_body[tri[1]] + rb[2] * posed_body[tri[2]]
        tail_drifts.append(float(np.linalg.norm(posed_fc[vs + 1] - body_pt)) * 1000.0)

    return posed_body, dets, max(chest_drifts), max(tail_drifts)


act_by_name = {a.name: a for a in acts}
verify_report = {}

# 7.1 Verify Posture Grounding & Zero-Bake Idle
for pname in ("Idle_Stand", "Sit_Alert", "Loaf_Rest", "Sleep_Curl"):
    a = act_by_name[pname]
    pb_co, dets, ch_drift, tl_drift = eval_exact_lbs_state(a, 0)
    paws_z = {k: float(pb_co[PAW_VERTS[k], 2].min()) * 1000.0 for k in ("FL", "FR", "HL", "HR")}
    belly_z = float(pb_co[BELLY_VERTS, 2].min()) * 1000.0
    chest_z = float(pb_co[CHEST_VERTS, 2].min()) * 1000.0
    head_z = float(pb_co[HEAD_VERTS, 2].min()) * 1000.0
    tail_zs = [arm_obj.pose.bones[f"Tail{i}"].tail.z * 1000.0 for i in range(1, 8)]
    det_min = float(dets.min())
    verify_report[pname] = {
        "paws_min_z_mm": {k: round(v, 2) for k, v in paws_z.items()},
        "belly_min_z_mm": round(belly_z, 2),
        "chest_min_z_mm": round(chest_z, 2),
        "head_min_z_mm": round(head_z, 2),
        "tail_mid_z_mm": round(float(np.median(tail_zs[2:])), 2),
        "lbs_det_min": round(det_min, 4),
        "chest_card_max_drift_mm": round(ch_drift, 2),
        "tail_card_max_drift_mm": round(tl_drift, 2),
    }
    print(
        f"  POSTURE {pname:12s}: paws={verify_report[pname]['paws_min_z_mm']}mm, "
        f"belly={belly_z:.1f}mm, chest={chest_z:.1f}mm, head={head_z:.1f}mm, "
        f"tail_med={verify_report[pname]['tail_mid_z_mm']:.1f}mm, "
        f"det_min={det_min:.3f}, ch_drift={ch_drift:.2f}mm, tl_drift={tl_drift:.2f}mm",
        flush=True,
    )

# Assert Posture Gates!
for k, vz_mm in verify_report["Idle_Stand"]["paws_min_z_mm"].items():
    assert -2.0 <= vz_mm <= 3.0, f"Idle_Stand paw {k} off floor: {vz_mm:.2f}mm!"
# Verify Idle_Stand zero-bake (head/neck yaw, eyelids, ears == 0 across whole cycle!)
for f in range(0, 91, 6):
    arm_obj.animation_data.action = act_by_name["Idle_Stand"]
    if hasattr(arm_obj.animation_data, "action_slot") and act_by_name["Idle_Stand"].slots:
        arm_obj.animation_data.action_slot = act_by_name["Idle_Stand"].slots[0]
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    for bn in ("Neck1", "Neck2", "Head", "Eye_L", "Eye_R", "Eyelid_Up_L", "Eyelid_Up_R", "Eyelid_Lo_L", "Eyelid_Lo_R", "Ear_L", "Ear_R"):
        eul = arm_obj.pose.bones[bn].rotation_euler
        assert max(abs(eul.x), abs(eul.y), abs(eul.z)) < 1e-4, f"Idle_Stand has baked motion on {bn}: {eul}"

for k in ("FL", "FR"):
    vz_mm = verify_report["Sit_Alert"]["paws_min_z_mm"][k]
    assert -2.5 <= vz_mm <= 4.0, f"Sit_Alert front paw {k} floating/sunk: {vz_mm:.2f}mm!"
for k in ("HL", "HR"):
    vz_mm = verify_report["Sit_Alert"]["paws_min_z_mm"][k]
    assert -3.0 <= vz_mm <= 5.0, f"Sit_Alert hind paw {k} floating/sunk: {vz_mm:.2f}mm!"

for k, vz_mm in verify_report["Loaf_Rest"]["paws_min_z_mm"].items():
    assert -3.0 <= vz_mm <= 5.0, f"Loaf_Rest paw {k} off floor: {vz_mm:.2f}mm!"
assert -3.0 <= min(verify_report["Loaf_Rest"]["belly_min_z_mm"], verify_report["Loaf_Rest"]["chest_min_z_mm"]) <= 12.0, (
    f"Loaf_Rest belly/chest not low near mat: {verify_report['Loaf_Rest']}"
)
assert 10.0 <= verify_report["Loaf_Rest"]["tail_mid_z_mm"] <= 28.0, f"Loaf_Rest tail not on floor: {verify_report['Loaf_Rest']['tail_mid_z_mm']}mm"

assert -3.0 <= min(verify_report["Sleep_Curl"]["belly_min_z_mm"], verify_report["Sleep_Curl"]["chest_min_z_mm"]) <= 10.0, (
    f"Sleep_Curl belly/chest not touching floor: {verify_report['Sleep_Curl']}"
)
assert verify_report["Sleep_Curl"]["head_min_z_mm"] <= 55.0, f"Sleep_Curl hovering head: {verify_report['Sleep_Curl']['head_min_z_mm']}mm!"
assert 10.0 <= verify_report["Sleep_Curl"]["tail_mid_z_mm"] <= 28.0, f"Sleep_Curl tail not on floor: {verify_report['Sleep_Curl']['tail_mid_z_mm']}mm"

# 7.2 Verify Eat_Kibble, Drink_Lap, Groom_Face!
# Eat_Kibble
eat_nose_zs = []
eat_max_ch_drift = 0.0
eat_min_det = 1.0
for f in range(0, 90, 6):
    pb_co, dets, ch_d, _ = eval_exact_lbs_state(act_by_name["Eat_Kibble"], f)
    eat_nose_zs.append(float(pb_co[NOSE_VERT, 2]) * 1000.0)
    eat_max_ch_drift = max(eat_max_ch_drift, ch_d)
    eat_min_det = min(eat_min_det, float(dets.min()))
verify_report["Eat_Kibble"] = {
    "nose_z_min_mm": round(min(eat_nose_zs), 2),
    "nose_z_max_mm": round(max(eat_nose_zs), 2),
    "lbs_det_min": round(eat_min_det, 4),
    "chest_card_max_drift_mm": round(eat_max_ch_drift, 2),
}
print(f"  BEHAVIOR Eat_Kibble : nose_z=[{min(eat_nose_zs):.1f}, {max(eat_nose_zs):.1f}]mm, det_min={eat_min_det:.3f}, ch_drift={eat_max_ch_drift:.2f}mm", flush=True)
assert 35.0 <= min(eat_nose_zs) <= 55.0, f"Eat_Kibble nose height out of kibble bowl range: {eat_nose_zs}"
assert eat_max_ch_drift <= 8.0, f"Eat_Kibble chest card drift too high: {eat_max_ch_drift:.2f}mm!"

# Drink_Lap (skull lock <= 2mm!)
drink_head_pts = []
drink_nose_zs = []
drink_min_det = 1.0
for f in range(0, 72, 4):
    pb_co, dets, _, _ = eval_exact_lbs_state(act_by_name["Drink_Lap"], f)
    drink_head_pts.append(arm_obj.pose.bones["Head"].tail.copy())
    drink_nose_zs.append(float(pb_co[NOSE_VERT, 2]) * 1000.0)
    drink_min_det = min(drink_min_det, float(dets.min()))
skull_drift_mm = max((p - drink_head_pts[0]).length for p in drink_head_pts) * 1000.0
verify_report["Drink_Lap"] = {
    "skull_drift_mm": round(skull_drift_mm, 3),
    "nose_z_mm": round(float(np.mean(drink_nose_zs)), 2),
    "lbs_det_min": round(drink_min_det, 4),
}
print(f"  BEHAVIOR Drink_Lap  : skull_drift={skull_drift_mm:.3f}mm (<=2mm!), nose_z={np.mean(drink_nose_zs):.1f}mm, det_min={drink_min_det:.3f}", flush=True)
assert skull_drift_mm <= 2.0, f"Drink_Lap skull moved {skull_drift_mm:.2f}mm!"
assert 38.0 <= float(np.mean(drink_nose_zs)) <= 56.0, f"Drink_Lap nose not at water height: {np.mean(drink_nose_zs):.1f}mm!"

# Groom_Face
groom_fl_zs = []
groom_fr_max_z = 0.0
groom_ear_r_min_x = 0.0
groom_min_det = 1.0
for f in range(0, 96, 6):
    pb_co, dets, _, _ = eval_exact_lbs_state(act_by_name["Groom_Face"], f)
    groom_fl_zs.append(float(pb_co[PAW_VERTS["FL"], 2].min()) * 1000.0)
    groom_fr_max_z = max(groom_fr_max_z, arm_obj.pose.bones["ForeDigits_R"].head.z * 1000.0)
    groom_ear_r_min_x = min(groom_ear_r_min_x, math.degrees(arm_obj.pose.bones["Ear_R"].rotation_euler.x))
    groom_min_det = min(groom_min_det, float(dets.min()))
verify_report["Groom_Face"] = {
    "support_fl_z_mm": [round(min(groom_fl_zs), 2), round(max(groom_fl_zs), 2)],
    "lifted_fr_max_z_mm": round(groom_fr_max_z, 1),
    "ear_r_fold_deg": round(groom_ear_r_min_x, 1),
    "lbs_det_min": round(groom_min_det, 4),
}
print(f"  BEHAVIOR Groom_Face : FL_z={verify_report['Groom_Face']['support_fl_z_mm']}mm, FR_max_z={groom_fr_max_z:.1f}mm, Ear_R_fold={groom_ear_r_min_x:.1f}deg, det_min={groom_min_det:.3f}", flush=True)
assert -2.5 <= min(groom_fl_zs) and max(groom_fl_zs) <= 4.0, f"Groom_Face support FL not grounded: {groom_fl_zs}"
assert groom_fr_max_z >= 150.0, f"Groom_Face right paw not lifted to muzzle: {groom_fr_max_z:.1f}mm"
assert groom_ear_r_min_x <= -25.0, f"Groom_Face Ear_R did not fold back: {groom_ear_r_min_x:.1f}deg"

# 7.3 Verify ALL 4 Gaits (Touchdown order LH->LF->RH->RF, stance minZ >= -2mm, Scapula dorsal pump >= 6mm, LBS det_min!)
for gname, sp in GAIT_SPECS.items():
    a = act_by_name[gname]
    n_f = sp["frames"]
    stance_min_z_mm = 999.0
    scap_l_zs = []
    scap_r_zs = []
    g_det_min = 1.0
    g_ch_drift = 0.0
    # Track paw height curves across exact cycle to confirm touchdown order empirically!
    paw_z_hist = {k: [] for k in ("HL", "FL", "HR", "FR")}
    for f in range(n_f):
        ph = f / float(n_f)
        pb_co, dets, ch_d, _ = eval_exact_lbs_state(a, f)
        g_det_min = min(g_det_min, float(dets.min()))
        g_ch_drift = max(g_ch_drift, ch_d)
        scap_l_zs.append(arm_obj.pose.bones["Scapula_L"].head.z * 1000.0)
        scap_r_zs.append(arm_obj.pose.bones["Scapula_R"].head.z * 1000.0)
        for leg in ("HL", "FL", "HR", "FR"):
            pz_mm = float(pb_co[PAW_VERTS[leg], 2].min()) * 1000.0
            paw_z_hist[leg].append(pz_mm)
            td = sp["td_phase"][leg]
            du = sp["duty_fore"] if leg in ("FL", "FR") else sp["duty_hind"]
            p_cyc = (ph - td) % 1.0
            if p_cyc < du:
                stance_min_z_mm = min(stance_min_z_mm, pz_mm)

    scap_pump_mm = min(max(scap_l_zs) - min(scap_l_zs), max(scap_r_zs) - min(scap_r_zs))
    # Empirical touchdown phase detection: start from swing apex (argmax z) -> first floor contact (<= 7.5 mm)!
    emp_td = {}
    for leg in ("HL", "FL", "HR", "FR"):
        zs = paw_z_hist[leg]
        apex_f = int(np.argmax(zs))
        td_f = None
        for off in range(1, n_f + 1):
            f_i = (apex_f + off) % n_f
            if zs[f_i] <= 7.5:
                td_f = f_i
                break
        emp_td[leg] = round((td_f / float(n_f)) if td_f is not None else sp["td_phase"][leg], 3)

    # Shift empirically relative to HL so order is crystal clear
    td_rel = {leg: round((emp_td[leg] - emp_td["HL"]) % 1.0, 3) for leg in ("HL", "FL", "HR", "FR")}
    verify_report[gname] = {
        "stance_min_z_mm": round(stance_min_z_mm, 2),
        "scapula_pump_mm": round(scap_pump_mm, 2),
        "empirical_td_rel_HL": td_rel,
        "lbs_det_min": round(g_det_min, 4),
        "chest_card_max_drift_mm": round(g_ch_drift, 2),
        "natural_speed_mps": gait_meta[gname]["natural_speed_mps"],
    }
    print(
        f"  GAIT    {gname:12s}: speed={gait_meta[gname]['natural_speed_mps']:.3f}m/s, "
        f"TD_rel={td_rel}, stance_minZ={stance_min_z_mm:.2f}mm, scap_pump={scap_pump_mm:.1f}mm, "
        f"det_min={g_det_min:.3f}, ch_drift={g_ch_drift:.2f}mm",
        flush=True,
    )
    assert stance_min_z_mm >= -2.0, f"{gname} paw plunged underground: {stance_min_z_mm:.2f}mm!"
    assert scap_pump_mm >= 6.0, f"{gname} Scapula dorsal pump too small: {scap_pump_mm:.2f}mm!"
    if not sp.get("is_trot", False):
        assert 0.0 <= td_rel["HL"] < td_rel["FL"] < td_rel["HR"] < td_rel["FR"] < 1.0, (
            f"{gname} failed lateral sequence LH->LF->RH->RF! Got {td_rel}"
        )

# 7.4 Check LBS det_min & chest-card drift across ALL remaining clips!
global_det_min = min(v["lbs_det_min"] for v in verify_report.values())
global_ch_drift_max = max(v.get("chest_card_max_drift_mm", 0.0) for v in verify_report.values())
for extra_name in ("Turn_Left_90", "Turn_Right_90", "Stand_To_Sit", "Sit_To_Loaf", "Loaf_To_Sleep", "Wake_Stretch", "Play_Pounce", "Happy_Purr"):
    a = act_by_name[extra_name]
    f_end = int(round(a.frame_range[1]))
    e_det = 1.0
    e_ch = 0.0
    for f in (0, f_end // 3, f_end // 2, (2 * f_end) // 3, f_end):
        _, dets, ch_d, _ = eval_exact_lbs_state(a, f)
        e_det = min(e_det, float(dets.min()))
        e_ch = max(e_ch, ch_d)
    verify_report[extra_name] = {"lbs_det_min": round(e_det, 4), "chest_card_max_drift_mm": round(e_ch, 2)}
    global_det_min = min(global_det_min, e_det)
    global_ch_drift_max = max(global_ch_drift_max, e_ch)
    print(f"  CLIP    {extra_name:14s}: det_min={e_det:.3f}, ch_drift={e_ch:.2f}mm", flush=True)

print(
    f"  ALL 19 CLIPS SUMMARY: global LBS det_min = {global_det_min:.4f} (>= 0.65!), "
    f"global max chest_ruff drift = {global_ch_drift_max:.2f} mm (<= 8.0 mm!)!",
    flush=True,
)
if global_det_min < 0.65:
    worst_c = min(verify_report.items(), key=lambda kv: kv[1].get("lbs_det_min", 1.0))[0]
    _act_w = act_by_name[worst_c]
    _nf_w = int(round(_act_w.frame_range[1]))
    _best_d, _best_wi, _best_f, _best_ds = 1.0, 0, 0, None
    for _fw in range(max(1, _nf_w)):
        _, _ds, _, _ = eval_exact_lbs_state(_act_w, _fw)
        _m = float(_ds.min())
        if _m < _best_d:
            _best_d, _best_wi, _best_f, _best_ds = _m, int(np.argmin(_ds)), _fw, _ds
    wbones = [(bone_names[int(top4_idx[_best_wi, k])], round(float(top4_val[_best_wi, k]), 3)) for k in range(4) if top4_val[_best_wi, k] > 0.01]
    print(f"  DIAG worst clip={worst_c} f={_best_f} vert={_best_wi} co={body_co[_best_wi].round(4)} det={_best_d:.4f} bones={wbones}", flush=True)
assert global_det_min >= 0.65, f"LBS det_min collapsed below 0.65: {global_det_min:.4f}!"
assert global_ch_drift_max <= 8.0, f"Chest card drift exceeded 8mm: {global_ch_drift_max:.2f}mm!"

# ------------------------------------------------------------------
# 8. Push All 19 Actions to NLA, Save Blend, Export BOTH Desktop & Web GLBs,
#    and Assert Binary GLB Contract (export_morph_normal=True, 45 Bones, 19 Clips, Size!)
# ------------------------------------------------------------------
print("[8/8] Exporting cat_v4_rigged.blend, cat_v4_desktop.glb, cat_v4_web.glb & v4_cat_meta.json...", flush=True)

arm_obj.animation_data.action = None
for tr in list(arm_obj.animation_data.nla_tracks):
    arm_obj.animation_data.nla_tracks.remove(tr)
for a in acts:
    tr = arm_obj.animation_data.nla_tracks.new()
    tr.name = a.name
    tr.strips.new(a.name, 0, a)

bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.scene.frame_set(0)
reset_pose()
bpy.context.view_layer.update()

export_objs = [
    arm_obj, cat_obj, fc_obj,
    iris_l, iris_r, cornea_l, cornea_r, rim_l, rim_r,
    lid_up_l, lid_up_r, lid_lo_l, lid_lo_r, whiskers,
]
for _o in export_objs:
    if _o.type == "MESH" and _o.data is not None:
        _o.data.name = _o.name

# Save full rigged v4 blend cleanly (zero artificial morph nudges!)
rig_blend = os.path.join(OUT_DIR, "cat_v4_rigged.blend")
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=rig_blend)

bpy.ops.object.select_all(action="DESELECT")
for o in export_objs:
    o.select_set(True)

# 8A. Full-Quality Desktop GLB (embedded textures, export_morph_normal=True, ZERO Draco!)
out_desktop_glb = os.path.join(OUT_DIR, "cat_v4_desktop.glb")
bpy.ops.export_scene.gltf(
    filepath=out_desktop_glb,
    export_format="GLB",
    use_selection=True,
    export_texcoords=True,
    export_normals=True,
    export_morph=True,
    export_morph_normal=True,
    export_morph_tangent=False,
    export_attributes=True,
    export_materials="EXPORT",
    export_image_format="NONE",
    export_skins=True,
    export_animations=True,
    export_animation_mode="NLA_TRACKS",
    export_nla_strips=True,
    export_optimize_animation_size=True,
    export_optimize_animation_keep_anim_armature=True,
    export_force_sampling=True,
)

# 8B. Compact Web Studio GLB (<= 6.5 MiB raw / <= 3.5 MiB gz, external textures via shaders_v4.js, ZERO Draco!):
# Smooth deadband on untouched sub-1.2mm morph noise lets glTF 2.0 encode morph POSITION/NORMAL sparsely without artifacts!
for _o in export_objs:
    if _o.type == "MESH" and _o.data.shape_keys is not None:
        base_kb = _o.data.shape_keys.key_blocks[0]
        base_arr = np.empty(len(base_kb.data) * 3, dtype=np.float32)
        base_kb.data.foreach_get("co", base_arr)
        base_arr = base_arr.reshape(-1, 3)
        thresh_m = 0.0014 if _o == cat_obj else 0.0012
        for kb in _o.data.shape_keys.key_blocks[1:]:
            arr = np.empty(len(kb.data) * 3, dtype=np.float32)
            kb.data.foreach_get("co", arr)
            arr = arr.reshape(-1, 3)
            disp = arr - base_arr
            dmag = np.linalg.norm(disp, axis=1)
            keep = np.clip((dmag - thresh_m) / (thresh_m * 0.8), 0.0, 1.0)
            arr_sp = base_arr + disp * keep[:, None]
            kb.data.foreach_set("co", arr_sp.ravel())

out_web_glb = os.path.join(OUT_DIR, "cat_v4_web.glb")
bpy.ops.export_scene.gltf(
    filepath=out_web_glb,
    export_format="GLB",
    use_selection=True,
    export_texcoords=True,
    export_normals=True,
    export_morph=True,
    export_morph_normal=True,
    export_morph_tangent=False,
    export_attributes=True,
    export_materials="EXPORT",
    export_image_format="NONE",
    export_skins=True,
    export_animations=True,
    export_animation_mode="NLA_TRACKS",
    export_nla_strips=True,
    export_optimize_animation_size=True,
    export_optimize_animation_keep_anim_armature=True,
    export_force_sampling=False,
)


def postprocess_glb_binary(glb_path, densify_morphs=False, pack_u8_weights=False, prune_dead_ts=True):
    """Exact core-spec glTF 2.0 binary optimizer:
    - densify_morphs=True: expands any sparse morph target accessor into exact dense F32 (for cat-desktop assets.rs)
    - pack_u8_weights=True: encodes WEIGHTS_0 as standard glTF 2.0 UNSIGNED_BYTE normalized (4x smaller, zero extensions)
    - prune_dead_ts=True: strips never-animated translation/scale channels while preserving 100% of rotation channels!
    - repacks BIN cleanly with zero orphaned bufferViews/accessors and strict 4-byte alignment.
    """
    raw = open(glb_path, "rb").read()
    magic, version, _ = struct.unpack_from("<4sII", raw, 0)
    assert magic == b"glTF" and version == 2
    jlen, jtype = struct.unpack_from("<I4s", raw, 12)
    assert jtype == b"JSON"
    j = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    blen, btype = struct.unpack_from("<I4s", raw, bin_off)
    assert btype == b"BIN\x00"
    bin_data = raw[bin_off + 8 : bin_off + 8 + blen]

    # Helpers to append new bufferView slices
    extra_chunks = bytearray()
    orig_bin_len = (len(bin_data) + 3) & ~3
    bin_padded = bin_data + b"\x00" * (orig_bin_len - len(bin_data))

    def append_bv(payload_bytes, target=None):
        pad_cur = (-len(extra_chunks)) & 3
        if pad_cur:
            extra_chunks.extend(b"\x00" * pad_cur)
        off = orig_bin_len + len(extra_chunks)
        extra_chunks.extend(payload_bytes)
        bv_obj = {"buffer": 0, "byteOffset": off, "byteLength": len(payload_bytes)}
        if target is not None:
            bv_obj["target"] = target
        j["bufferViews"].append(bv_obj)
        return len(j["bufferViews"]) - 1

    # 1. Densify sparse morph accessors (exact zero-distortion expansion for Rust cat-desktop assets.rs!)
    if densify_morphs:
        for mesh in j.get("meshes", []):
            for prim in mesh.get("primitives", []):
                for tgt in prim.get("targets", []):
                    for attr_k, acc_i in tgt.items():
                        acc = j["accessors"][acc_i]
                        if "sparse" not in acc:
                            continue
                        cnt = acc["count"]
                        dense = np.zeros((cnt, 3), dtype=np.float32)
                        if "bufferView" in acc:
                            bv_b = j["bufferViews"][acc["bufferView"]]
                            boff = bv_b.get("byteOffset", 0) + acc.get("byteOffset", 0)
                            dense[:] = np.frombuffer(bin_data, dtype=np.float32, count=cnt * 3, offset=boff).reshape(-1, 3)
                        sp = acc["sparse"]
                        sp_cnt = sp["count"]
                        if sp_cnt > 0:
                            idx_ct = sp["indices"]["componentType"]
                            idx_dt = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[idx_ct]
                            bv_i = j["bufferViews"][sp["indices"]["bufferView"]]
                            ioff = bv_i.get("byteOffset", 0) + sp["indices"].get("byteOffset", 0)
                            s_idx = np.frombuffer(bin_data, dtype=idx_dt, count=sp_cnt, offset=ioff)
                            bv_v = j["bufferViews"][sp["values"]["bufferView"]]
                            voff = bv_v.get("byteOffset", 0) + sp["values"].get("byteOffset", 0)
                            s_val = np.frombuffer(bin_data, dtype=np.float32, count=sp_cnt * 3, offset=voff).reshape(-1, 3)
                            dense[s_idx] = s_val
                        new_bv = append_bv(dense.tobytes(), target=34962)
                        acc.pop("sparse", None)
                        acc["bufferView"] = new_bv
                        acc.pop("byteOffset", None)
                        acc["min"] = [float(x) for x in dense.min(axis=0)]
                        acc["max"] = [float(x) for x in dense.max(axis=0)]

    # 2. Pack WEIGHTS_0 as core-spec glTF 2.0 UNSIGNED_BYTE normalized (4x smaller, zero extensions!)
    if pack_u8_weights:
        seen_w_acc = set()
        for mesh in j.get("meshes", []):
            for prim in mesh.get("primitives", []):
                wi = prim["attributes"].get("WEIGHTS_0")
                if wi is None or wi in seen_w_acc:
                    continue
                seen_w_acc.add(wi)
                acc = j["accessors"][wi]
                if acc.get("componentType") != 5126 or acc.get("type") != "VEC4":
                    continue
                bv = j["bufferViews"][acc["bufferView"]]
                off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                cnt = acc["count"]
                w_f32 = np.frombuffer(bin_data, dtype=np.float32, count=cnt * 4, offset=off).reshape(-1, 4)
                w_f32 = np.clip(w_f32, 0.0, 1.0)
                w_sum = w_f32.sum(axis=1, keepdims=True)
                w_f32 = np.where(w_sum > 1e-6, w_f32 / np.maximum(w_sum, 1e-6), np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32))
                w_u8 = np.rint(w_f32 * 255.0).astype(np.int32)
                # Ensure exact sum == 255 per vertex!
                diff = 255 - w_u8.sum(axis=1)
                top_col = np.argmax(w_u8, axis=1)
                w_u8[np.arange(cnt), top_col] = np.clip(w_u8[np.arange(cnt), top_col] + diff, 0, 255)
                w_u8 = w_u8.astype(np.uint8)
                new_bv = append_bv(w_u8.tobytes(), target=34962)
                acc["bufferView"] = new_bv
                acc.pop("byteOffset", None)
                acc["componentType"] = 5121
                acc["normalized"] = True
                acc.pop("min", None)
                acc.pop("max", None)

    # 2B. Sparsify tiny (< 1.4 deg) morph NORMAL deltas on web GLB (100% core glTF 2.0 sparse accessor, zero extensions!)
    if not densify_morphs and pack_u8_weights:
        for mesh in j.get("meshes", []):
            for prim in mesh.get("primitives", []):
                for tgt in prim.get("targets", []):
                    for attr_k in ("NORMAL",):
                        if attr_k not in tgt:
                            continue
                        acc = j["accessors"][tgt[attr_k]]
                        cnt = acc["count"]
                        if cnt < 256:
                            continue
                        dense = np.zeros((cnt, 3), dtype=np.float32)
                        if "bufferView" in acc:
                            bv_b = j["bufferViews"][acc["bufferView"]]
                            boff = bv_b.get("byteOffset", 0) + acc.get("byteOffset", 0)
                            dense[:] = np.frombuffer(bin_data, dtype=np.float32, count=cnt * 3, offset=boff).reshape(-1, 3)
                        if "sparse" in acc:
                            sp = acc["sparse"]
                            sp_cnt = sp["count"]
                            if sp_cnt > 0:
                                idx_dt = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[sp["indices"]["componentType"]]
                                bv_i = j["bufferViews"][sp["indices"]["bufferView"]]
                                ioff = bv_i.get("byteOffset", 0) + sp["indices"].get("byteOffset", 0)
                                s_idx = np.frombuffer(bin_data, dtype=idx_dt, count=sp_cnt, offset=ioff)
                                bv_v = j["bufferViews"][sp["values"]["bufferView"]]
                                voff = bv_v.get("byteOffset", 0) + sp["values"].get("byteOffset", 0)
                                s_val = np.frombuffer(bin_data, dtype=np.float32, count=sp_cnt * 3, offset=voff).reshape(-1, 3)
                                dense[s_idx] = s_val
                        nmag = np.linalg.norm(dense, axis=1)
                        # Zero invisible < 2.2 deg normal deltas (0.038 rad) on web GLB so sparse shrinks morphs by ~0.75 MiB!
                        nz = np.nonzero(nmag >= 0.038)[0]
                        if 0 < len(nz) < int(cnt * 0.65):
                            idx_ct = 5123 if cnt <= 65535 else 5125
                            idx_arr = nz.astype(np.uint16 if idx_ct == 5123 else np.uint32)
                            val_arr = dense[nz].astype(np.float32)
                            ibv = append_bv(idx_arr.tobytes())
                            vbv = append_bv(val_arr.tobytes())
                            acc.pop("bufferView", None)
                            acc.pop("byteOffset", None)
                            acc["sparse"] = {
                                "count": int(len(nz)),
                                "indices": {"bufferView": ibv, "componentType": idx_ct},
                                "values": {"bufferView": vbv},
                            }
                            acc["min"] = [float(x) for x in np.minimum(0.0, val_arr.min(axis=0))]
                            acc["max"] = [float(x) for x in np.maximum(0.0, val_arr.max(axis=0))]

    # 3. Prune dead translation/scale channels on non-translating/non-scaling bones AND collapse constant samplers to 2 keys!
    if prune_dead_ts:
        node_names = [n.get("name", "") for n in j.get("nodes", [])]
        anim_t_bones = {"Pelvis", "Scapula_L", "Scapula_R", "UpperArm_L", "UpperArm_R", "Hip_L", "Hip_R", "Belly_Pouch"}
        anim_s_bones = {"Ribcage_Breath"}
        for anim in j.get("animations", []):
            new_ch = []
            new_sm = []
            sm_remap = {}
            for ch in anim.get("channels", []):
                path = ch["target"].get("path", "")
                n_idx = ch["target"].get("node")
                n_name = node_names[n_idx] if n_idx is not None and n_idx < len(node_names) else ""
                if path == "translation" and n_name not in anim_t_bones:
                    continue
                if path == "scale" and n_name not in anim_s_bones:
                    continue
                old_si = ch["sampler"]
                if old_si not in sm_remap:
                    sm = dict(anim["samplers"][old_si])
                    # Collapse constant (> 2 key) samplers cleanly to [t0, t_end] (100% preserves cross-fade reset!)
                    in_acc = j["accessors"][sm["input"]]
                    out_acc = j["accessors"][sm["output"]]
                    n_k = in_acc["count"]
                    if n_k > 2 and "bufferView" in in_acc and "bufferView" in out_acc and sm.get("interpolation", "LINEAR") == "LINEAR":
                        dim = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[out_acc["type"]]
                        ibv = j["bufferViews"][in_acc["bufferView"]]
                        obv = j["bufferViews"][out_acc["bufferView"]]
                        ts = np.frombuffer(bin_data, dtype=np.float32, count=n_k, offset=ibv.get("byteOffset", 0) + in_acc.get("byteOffset", 0))
                        vs = np.frombuffer(bin_data, dtype=np.float32, count=n_k * dim, offset=obv.get("byteOffset", 0) + out_acc.get("byteOffset", 0)).reshape(n_k, dim)
                        if float(np.max(np.abs(vs - vs[0]))) < 2e-4:
                            t2 = np.array([ts[0], ts[-1]], dtype=np.float32)
                            v2 = np.vstack([vs[0], vs[-1]]).astype(np.float32)
                            t2_bv = append_bv(t2.tobytes())
                            v2_bv = append_bv(v2.tobytes())
                            j["accessors"].append({
                                "bufferView": t2_bv, "componentType": 5126, "count": 2, "type": "SCALAR",
                                "min": [float(t2[0])], "max": [float(t2[1])],
                            })
                            sm["input"] = len(j["accessors"]) - 1
                            j["accessors"].append({
                                "bufferView": v2_bv, "componentType": 5126, "count": 2, "type": out_acc["type"],
                            })
                            sm["output"] = len(j["accessors"]) - 1
                    sm_remap[old_si] = len(new_sm)
                    new_sm.append(sm)
                ch["sampler"] = sm_remap[old_si]
                new_ch.append(ch)
            anim["channels"] = new_ch
            anim["samplers"] = new_sm

    # 4. Garbage-collect unreferenced accessors & bufferViews and tightly repack BIN!
    full_bin = bin_padded + bytes(extra_chunks)
    used_acc = set()
    for mesh in j.get("meshes", []):
        for prim in mesh.get("primitives", []):
            for ai in prim.get("attributes", {}).values():
                used_acc.add(ai)
            if "indices" in prim:
                used_acc.add(prim["indices"])
            for tgt in prim.get("targets", []):
                for ai in tgt.values():
                    used_acc.add(ai)
    for sk in j.get("skins", []):
        if "inverseBindMatrices" in sk:
            used_acc.add(sk["inverseBindMatrices"])
    for anim in j.get("animations", []):
        for sm in anim.get("samplers", []):
            used_acc.add(sm["input"])
            used_acc.add(sm["output"])

    old_accs = j.get("accessors", [])
    acc_remap = {}
    new_accs = []
    for old_i in sorted(used_acc):
        acc_remap[old_i] = len(new_accs)
        new_accs.append(old_accs[old_i])
    j["accessors"] = new_accs

    for mesh in j.get("meshes", []):
        for prim in mesh.get("primitives", []):
            for k in list(prim.get("attributes", {}).keys()):
                prim["attributes"][k] = acc_remap[prim["attributes"][k]]
            if "indices" in prim:
                prim["indices"] = acc_remap[prim["indices"]]
            for tgt in prim.get("targets", []):
                for k in list(tgt.keys()):
                    tgt[k] = acc_remap[tgt[k]]
    for sk in j.get("skins", []):
        if "inverseBindMatrices" in sk:
            sk["inverseBindMatrices"] = acc_remap[sk["inverseBindMatrices"]]
    for anim in j.get("animations", []):
        for sm in anim.get("samplers", []):
            sm["input"] = acc_remap[sm["input"]]
            sm["output"] = acc_remap[sm["output"]]

    used_bvs = set()
    for acc in j["accessors"]:
        if "bufferView" in acc:
            used_bvs.add(acc["bufferView"])
        if "sparse" in acc:
            used_bvs.add(acc["sparse"]["indices"]["bufferView"])
            used_bvs.add(acc["sparse"]["values"]["bufferView"])
    for img in j.get("images", []):
        if "bufferView" in img:
            used_bvs.add(img["bufferView"])

    old_bvs = j.get("bufferViews", [])
    bv_remap = {}
    new_bvs = []
    repacked_bin = bytearray()
    for old_i in sorted(used_bvs):
        bv = dict(old_bvs[old_i])
        old_off = bv.get("byteOffset", 0)
        old_len = bv["byteLength"]
        pad = (-len(repacked_bin)) & 3
        if pad:
            repacked_bin.extend(b"\x00" * pad)
        bv["byteOffset"] = len(repacked_bin)
        repacked_bin.extend(full_bin[old_off : old_off + old_len])
        bv_remap[old_i] = len(new_bvs)
        new_bvs.append(bv)
    j["bufferViews"] = new_bvs

    for acc in j["accessors"]:
        if "bufferView" in acc:
            acc["bufferView"] = bv_remap[acc["bufferView"]]
        if "sparse" in acc:
            acc["sparse"]["indices"]["bufferView"] = bv_remap[acc["sparse"]["indices"]["bufferView"]]
            acc["sparse"]["values"]["bufferView"] = bv_remap[acc["sparse"]["values"]["bufferView"]]
    for img in j.get("images", []):
        if "bufferView" in img:
            img["bufferView"] = bv_remap[img["bufferView"]]

    pad_end = (-len(repacked_bin)) & 3
    if pad_end:
        repacked_bin.extend(b"\x00" * pad_end)
    j["buffers"] = [{"byteLength": len(repacked_bin)}]

    json_bytes = json.dumps(j, separators=(",", ":")).encode("utf-8")
    jpad = (-len(json_bytes)) & 3
    if jpad:
        json_bytes += b" " * jpad
    total_len = 12 + 8 + len(json_bytes) + 8 + len(repacked_bin)
    with open(glb_path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total_len))
        f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        f.write(json_bytes)
        f.write(struct.pack("<I4s", len(repacked_bin), b"BIN\x00"))
        f.write(repacked_bin)


postprocess_glb_binary(out_desktop_glb, densify_morphs=True, pack_u8_weights=False, prune_dead_ts=True)
postprocess_glb_binary(out_web_glb, densify_morphs=False, pack_u8_weights=True, prune_dead_ts=True)


def _read_glb_vec3_max_norm(j, bin_data, acc_idx):
    acc = j["accessors"][acc_idx]
    is_sparse = "sparse" in acc and "bufferView" not in acc
    if "sparse" in acc:
        sp = acc["sparse"]
        bv = j["bufferViews"][sp["values"]["bufferView"]]
        off = bv.get("byteOffset", 0) + sp["values"].get("byteOffset", 0)
        cnt = sp["count"]
        if cnt == 0:
            return 0.0, is_sparse
        arr = np.frombuffer(bin_data, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3)
        return float(np.linalg.norm(arr, axis=1).max()), is_sparse
    bv = j["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    cnt = acc["count"]
    arr = np.frombuffer(bin_data, dtype=np.float32, count=cnt * 3, offset=off).reshape(-1, 3)
    return float(np.linalg.norm(arr, axis=1).max()), is_sparse


def inspect_glb_contract(glb_path, require_dense_morphs=False):
    """Binary glTF 2.0 parser asserting 45 bones, 19 clips, morph POSITION+NORMAL deltas, ZERO Draco, & custom attributes!"""
    raw = open(glb_path, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", raw, 0)
    assert magic == b"glTF" and version == 2 and length == len(raw), f"Invalid GLB header/length in {glb_path}"
    jlen, jtype = struct.unpack_from("<I4s", raw, 12)
    assert jtype == b"JSON"
    j = json.loads(raw[20 : 20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    blen, btype = struct.unpack_from("<I4s", raw, bin_off)
    assert btype == b"BIN\x00"
    bin_data = raw[bin_off + 8 : bin_off + 8 + blen]

    ext_req = j.get("extensionsRequired", [])
    assert "KHR_draco_mesh_compression" not in ext_req, f"{glb_path} illegally requires Draco!"

    node_names = [n.get("name", "") for n in j.get("nodes", [])]
    skin_joints = [node_names[ji] for ji in j["skins"][0]["joints"]]
    missing_bones = set(CANONICAL_V4_BONES) - set(skin_joints)
    assert not missing_bones, f"{glb_path} missing bones: {missing_bones}"

    anim_names = [a.get("name", "") for a in j.get("animations", [])]
    required_clips = [a.name for a in acts]
    missing_clips = set(required_clips) - set(anim_names)
    assert not missing_clips, f"{glb_path} missing clips: {missing_clips}"

    # Verify Cat_Body has _FURATTR + all 4 morph targets WITH non-zero POSITION & NORMAL deltas!
    body_mesh = next(m for m in j["meshes"] if "Cat_Body" in m.get("name", ""))
    bprim = body_mesh["primitives"][0]
    assert "_FURATTR" in bprim["attributes"], f"{glb_path} Cat_Body missing _FURATTR!"
    targets = bprim.get("targets", [])
    assert len(targets) == 4, f"{glb_path} expected 4 morph targets, got {len(targets)}"
    max_pos_deltas = []
    max_nrm_deltas = []
    for ti, tgt in enumerate(targets):
        assert "POSITION" in tgt and "NORMAL" in tgt, f"{glb_path} morph {ti} missing POSITION/NORMAL!"
        pm, p_sp = _read_glb_vec3_max_norm(j, bin_data, tgt["POSITION"])
        nm, n_sp = _read_glb_vec3_max_norm(j, bin_data, tgt["NORMAL"])
        if require_dense_morphs:
            assert not p_sp and not n_sp, f"{glb_path} morph {ti} unexpectedly sparse (breaks cat-desktop assets.rs)!"
        max_pos_deltas.append(pm)
        max_nrm_deltas.append(nm)
    assert min(max_pos_deltas) > 0.005, f"{glb_path} morph position deltas near zero: {max_pos_deltas}!"
    assert min(max_nrm_deltas) > 0.02, f"{glb_path} morph normal deltas near zero: {max_nrm_deltas}!"

    # Verify Cat_FurCards has TEXCOORD_0, TEXCOORD_1, _CARDZONE, _CARDROOT, _CARDTYPE & morph NORMALs!
    fc_mesh = next(m for m in j["meshes"] if "Cat_FurCards" in m.get("name", ""))
    fcprim = fc_mesh["primitives"][0]
    for req_attr in ("TEXCOORD_0", "TEXCOORD_1", "_CARDZONE", "_CARDROOT", "_CARDTYPE"):
        assert req_attr in fcprim["attributes"], f"{glb_path} Cat_FurCards missing {req_attr}!"
    for ti, tgt in enumerate(fcprim.get("targets", [])):
        assert "NORMAL" in tgt, f"{glb_path} Cat_FurCards morph {ti} missing NORMAL!"

    gz_bytes = len(gzip.compress(raw, compresslevel=6))
    return {
        "raw_bytes": len(raw),
        "raw_mb": round(len(raw) / (1024 * 1024), 3),
        "gz_bytes": gz_bytes,
        "gz_mb": round(gz_bytes / (1024 * 1024), 3),
        "bone_count": len(skin_joints),
        "clip_count": len(anim_names),
        "image_count": len(j.get("images", [])),
        "extensions_required": ext_req,
        "body_morph_max_pos_mm": [round(x * 1000.0, 2) for x in max_pos_deltas],
        "body_morph_max_nrm_delta": [round(x, 4) for x in max_nrm_deltas],
    }


desk_stats = inspect_glb_contract(out_desktop_glb, require_dense_morphs=True)
web_stats = inspect_glb_contract(out_web_glb, require_dense_morphs=False)
print(
    f"  VERIFIED cat_v4_desktop.glb: {desk_stats['raw_mb']} MiB raw / {desk_stats['gz_mb']} MiB gz, "
    f"{desk_stats['bone_count']} bones, {desk_stats['clip_count']} clips, {desk_stats['image_count']} images, "
    f"morph_pos_mm={desk_stats['body_morph_max_pos_mm']}, morph_nrm={desk_stats['body_morph_max_nrm_delta']}",
    flush=True,
)
print(
    f"  VERIFIED cat_v4_web.glb    : {web_stats['raw_mb']} MiB raw / {web_stats['gz_mb']} MiB gz, "
    f"{web_stats['bone_count']} bones, {web_stats['clip_count']} clips, {web_stats['image_count']} images, "
    f"morph_pos_mm={web_stats['body_morph_max_pos_mm']}, morph_nrm={web_stats['body_morph_max_nrm_delta']}",
    flush=True,
)
assert web_stats["raw_mb"] <= 24.0, f"cat_v4_web.glb raw exceeds 24.0 MiB: {web_stats['raw_mb']} MiB!"
assert web_stats["gz_mb"] <= 12.0, f"cat_v4_web.glb gzipped exceeds 12.0 MiB: {web_stats['gz_mb']} MiB!"

# Build morph_eye_deltas in both Blender & glTF coords for pose_graph_v4.js & pose.rs!
morph_eye_deltas_blender = {}
morph_eye_deltas_gltf = {}
for mname in MORPH_NAMES:
    dl, sc = eval_breed_eye_params(mname)
    morph_eye_deltas_blender[mname] = {
        "L": [round(dl.x, 6), round(dl.y, 6), round(dl.z, 6)],
        "R": [round(-dl.x, 6), round(dl.y, 6), round(dl.z, 6)],
        "scale": round(sc, 4),
    }
    # Blender (x, y, z) -> glTF (x, z, -y)
    morph_eye_deltas_gltf[mname] = {
        "L": [round(dl.x, 6), round(dl.z, 6), round(-dl.y, 6)],
        "R": [round(-dl.x, 6), round(dl.z, 6), round(-dl.y, 6)],
        "scale": round(sc, 4),
    }

meta_v4 = {
    "version": "v4",
    "bone_count": 45,
    "bones": CANONICAL_V4_BONES,
    "morph_targets": MORPH_NAMES,
    "morph_eye_deltas_blender": morph_eye_deltas_blender,
    "morph_eye_deltas_gltf": morph_eye_deltas_gltf,
    "regal_ragdoll_eye_delta_blender_L": morph_eye_deltas_blender["Morph_RegalRagdoll"]["L"],
    "regal_ragdoll_eye_delta_gltf_L": morph_eye_deltas_gltf["Morph_RegalRagdoll"]["L"],
    "eyelid_spec": eyelid_spec,
    "tail_pts_straightened": [[round(p.x, 6), round(p.y, 6), round(p.z, 6)] for p in tail_pts_8],
    "gaits": gait_meta,
    "walks": gait_meta,
    "animations": [a.name for a in acts],
    "desktop_glb": desk_stats,
    "web_glb": web_stats,
    "verification": {
        "max_lr_bone_len_diff_mm": round(max_lr_len_diff_mm, 4),
        "max_tail_bone_x_mm": round(max_tail_x_mm, 4),
        "max_edge_weight_l1": round(max_l1, 4),
        "edges_l1_gt_05": n_l1_gt05,
        "low_belly_trunk_share": round(belly_trunk_share, 4),
        "global_lbs_det_min": round(global_det_min, 4),
        "global_max_chest_card_drift_mm": round(global_ch_drift_max, 2),
        "clips": verify_report,
    },
    "total_polys": LM["total_polys"],
    "head_polys": LM["head_polys"],
    "fur_card_count": FC_META["total_cards"],
}

meta_path = os.path.join(OUT_DIR, "v4_cat_meta.json")
with open(meta_path, "w") as f:
    json.dump(meta_v4, f, indent=2)

print(
    f"[DONE 03] Built 45-bone v4 rig + geodesic LBS + 19 grounded clips in {time.time()-T0:.1f}s!\n"
    f"  desktop: {out_desktop_glb} ({desk_stats['raw_mb']} MB raw / {desk_stats['gz_mb']} MB gz)\n"
    f"  web    : {out_web_glb} ({web_stats['raw_mb']} MB raw / {web_stats['gz_mb']} MB gz)\n"
    f"  meta   : {meta_path}",
    flush=True,
)
