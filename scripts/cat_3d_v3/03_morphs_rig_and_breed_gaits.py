import json
import math
import os
import bpy
import bmesh
import mathutils
from mathutils.kdtree import KDTree
import numpy as np

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
HERO_TEX = os.path.join(ART_DIR, "scratch/cat_3d_build/hero_cat_v1/textures")
OUT_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v3_cat_studio")
TEX_DIR = os.path.join(OUT_DIR, "textures")


def smoothstep(e0, e1, x):
    d = e1 - e0
    if abs(d) < 1e-8:
        return np.zeros_like(x, dtype=np.float32) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - e0) / d, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ------------------------------------------------------------------
# 1. Load Straightened High-Detail Cat + 3D Fur Cards + Landmarks
# ------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "cat_v3_with_furcards.blend"))
with open(os.path.join(OUT_DIR, "v3_landmarks.json")) as f:
    LM = json.load(f)

cat_obj = bpy.data.objects["Cat_Body"]
fc_obj = bpy.data.objects["Cat_FurCards"]
iris_l = bpy.data.objects["CatEye_Iris_L"]
iris_r = bpy.data.objects["CatEye_Iris_R"]
cornea_l = bpy.data.objects["CatEye_Cornea_L"]
cornea_r = bpy.data.objects["CatEye_Cornea_R"]
rim_l = bpy.data.objects["Cat_EyeRim_L"]
rim_r = bpy.data.objects["Cat_EyeRim_R"]
whiskers = bpy.data.objects["Cat_Whiskers"]

eye_l_pos = mathutils.Vector(LM["eye_L"])
eye_r_pos = mathutils.Vector(LM["eye_R"])
eye_mid = mathutils.Vector(LM["eye_mid"])
nose_pos = mathutils.Vector(LM["nose_tip"])
ear_l_base = mathutils.Vector(LM["ear_L_base"])
ear_l_tip = mathutils.Vector(LM["ear_L_tip"])
ear_r_base = mathutils.Vector(LM["ear_R_base"])
ear_r_tip = mathutils.Vector(LM["ear_R_tip"])
tail_lm = [mathutils.Vector(p) for p in LM["tail_pts"]]
paws_lm = LM["paws"]

# Canonical head axes (now mathematically 0.00 deg straight ahead!)
head_fwd = mathutils.Vector((0.0, -1.0, 0.0))
head_left = mathutils.Vector((1.0, 0.0, 0.0))
head_up = mathutils.Vector((0.0, 0.0, 1.0))

# ------------------------------------------------------------------
# 2. Clean PBR Materials (Ragdoll default coat, FurCards dual-UV,
#    Depth-Shaded Blue Iris, Dark Eyelid Rims & Whiskers)
# ------------------------------------------------------------------
def make_body_mat():
    mat = bpy.data.materials.new("Mat_CatV3Body")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    t_alb = nt.nodes.new("ShaderNodeTexImage")
    im_alb = bpy.data.images.load(os.path.join(TEX_DIR, "01_ragdoll.png"))
    im_alb.colorspace_settings.name = "sRGB"
    t_alb.image = im_alb
    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    im_nrm = bpy.data.images.load(os.path.join(HERO_TEX, "cat_normal_1k.jpg"))
    im_nrm.colorspace_settings.name = "Non-Color"
    t_nrm.image = im_nrm
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 0.34
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.88
    return mat


def make_iris_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    t = nt.nodes.new("ShaderNodeTexImage")
    im = bpy.data.images.load(os.path.join(TEX_DIR, "iris_blue.png"))
    im.colorspace_settings.name = "sRGB"
    t.image = im
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = 0.14
    return mat


def make_furcard_mat():
    mat = bpy.data.materials.new("Mat_CatV3FurCards")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # UVMap (TEXCOORD_0) -> fur_card_sheet alpha & silky strand luminance
    uv0 = nt.nodes.new("ShaderNodeUVMap")
    uv0.uv_map = "UVMap"
    t_card = nt.nodes.new("ShaderNodeTexImage")
    im_card = bpy.data.images.load(os.path.join(TEX_DIR, "fur_card_sheet.png"))
    im_card.colorspace_settings.name = "sRGB"
    t_card.image = im_card
    nt.links.new(uv0.outputs["UV"], t_card.inputs["Vector"])

    # UVMap_Coat (TEXCOORD_1) -> exact coat color at card root (kept exported in GLB!)
    uv1 = nt.nodes.new("ShaderNodeUVMap")
    uv1.uv_map = "UVMap_Coat"
    t_coat = nt.nodes.new("ShaderNodeTexImage")
    im_coat = bpy.data.images.load(os.path.join(TEX_DIR, "01_ragdoll.png"))
    im_coat.colorspace_settings.name = "sRGB"
    t_coat.image = im_coat
    nt.links.new(uv1.outputs["UV"], t_coat.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(t_coat.outputs["Color"], mix.inputs[6])
    nt.links.new(t_card.outputs["Color"], mix.inputs[7])

    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(t_card.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.86
    mat.blend_method = "CLIP" if hasattr(mat, "blend_method") else "HASHED"
    return mat


def make_whisker_mat():
    mat = bpy.data.materials.new("Mat_CatV3Whiskers")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.94, 0.92, 0.88, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.35
    return mat


cat_obj.data.materials.clear()
cat_obj.data.materials.append(make_body_mat())
iris_l.data.materials.clear()
iris_l.data.materials.append(make_iris_mat("Mat_IrisL"))
iris_r.data.materials.clear()
iris_r.data.materials.append(make_iris_mat("Mat_IrisR"))
fc_obj.data.materials.clear()
fc_obj.data.materials.append(make_furcard_mat())
whiskers.data.materials.clear()
whiskers.data.materials.append(make_whisker_mat())

# ------------------------------------------------------------------
# 3. Clean Curved Upper Eyelids (Tucked Inside Upper Socket When Open)
# ------------------------------------------------------------------
mat_lid = bpy.data.materials.new("Mat_CatV3Lid")
mat_lid.use_nodes = True
b_lid = mat_lid.node_tree.nodes["Principled BSDF"]
b_lid.inputs["Base Color"].default_value = (0.12, 0.08, 0.06, 1.0)
b_lid.inputs["Roughness"].default_value = 0.86


def build_eyelid(name, eye_obj, eye_center):
    rad = max((v.co - eye_center).length for v in eye_obj.data.vertices)
    r_lid = rad + 0.00028
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    n_u, n_v = 18, 9
    verts_grid = []
    for iv in range(n_v):
        elev = math.radians(65.0 + (72.0 * iv / (n_v - 1)))
        row = []
        for iu in range(n_u):
            az = math.radians(-82.0 + (164.0 * iu / (n_u - 1)))
            ld = (
                math.cos(elev) * math.cos(az) * head_fwd
                + math.cos(elev) * math.sin(az) * head_left
                + math.sin(elev) * head_up
            ).normalized()
            row.append(bm.verts.new(eye_center + ld * r_lid))
        verts_grid.append(row)
    for iv in range(n_v - 1):
        for iu in range(n_u - 1):
            f = bm.faces.new((verts_grid[iv][iu], verts_grid[iv][iu + 1], verts_grid[iv + 1][iu + 1], verts_grid[iv + 1][iu]))
            uvs = [
                (iu / (n_u - 1), iv / (n_v - 1)),
                ((iu + 1) / (n_u - 1), iv / (n_v - 1)),
                ((iu + 1) / (n_u - 1), (iv + 1) / (n_v - 1)),
                (iu / (n_u - 1), (iv + 1) / (n_v - 1)),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat_lid)
    return obj


eyelid_l = build_eyelid("Cat_Eyelid_L", cornea_l, eye_l_pos)
eyelid_r = build_eyelid("Cat_Eyelid_R", cornea_r, eye_r_pos)

# ------------------------------------------------------------------
# 4. Sculpt 4 Genuine 3D Breed Morph Targets (glTF Shape Keys!)
#    Shared C2 3D deformation field applied consistently to Cat_Body,
#    Cat_FurCards, Cat_Whiskers, and rigidly+uniformly to Eyes/Rims/Lids
#    so ZERO gaps, ZERO brow overhang, and 4 UNMISTAKABLE 3D silhouettes!
# ------------------------------------------------------------------
MORPH_NAMES = [
    "Morph_CobbyBSH",
    "Morph_DollPersian",
    "Morph_RegalRagdoll",
    "Morph_SleekTabby",
]

# Precompute tail spline array for radial plume expansion/slimming
tail_arr = np.array([[p.x, p.y, p.z] for p in tail_lm], dtype=np.float32)
ear_z_lo = min(ear_l_base.z, ear_r_base.z)
ear_z_hi = max(ear_l_tip.z, ear_r_tip.z)


def tail_closest_info(pts):
    """Returns (dist_to_spline, radial_unit_vec, t_along_tail) for Nx3 points."""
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
    """Returns (eye_center_delta_L, eye_uniform_scale) for Left eye (Right mirrors X!)."""
    if morph_name == "Morph_CobbyBSH":
        return mathutils.Vector((+0.0008, +0.0010, +0.0004)), 1.045
    elif morph_name == "Morph_DollPersian":
        return mathutils.Vector((+0.0012, +0.0022, +0.0002)), 1.065
    elif morph_name == "Morph_RegalRagdoll":
        return mathutils.Vector((+0.0004, -0.0045, +0.0020)), 1.035
    elif morph_name == "Morph_SleekTabby":
        return mathutils.Vector((-0.0006, -0.0012, +0.0005)), 0.99
    return mathutils.Vector((0.0, 0.0, 0.0)), 1.0


def eval_breed_deform(pts_nx3, morph_name):
    """Anatomically realistic, C2 smooth 3D feline breed sculpts — ZERO pancake squish, ZERO ear-crushing!"""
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

    # Smooth anatomical masks (wide, gentle transitions — zero pinched creases!)
    w_head = smoothstep(0.125, 0.072, d_head)
    # Ear tip rounding ONLY on top 45% of upright ear (never bends ear base sideways!)
    w_ear_tip = smoothstep(ear_z_lo + 0.014, ear_z_hi, z) * smoothstep(eye_mid.y + 0.095, eye_mid.y + 0.045, y)
    # Gentle lower-cheek / jowl roundness (broad smooth dome, never sharp pinched triangular frog cheeks!)
    w_jowl = (
        smoothstep(0.016, 0.048, ax)
        * smoothstep(0.118, 0.068, d_head)
        * smoothstep(0.016, -0.012, rel_h[:, 2])
        * smoothstep(-0.076, -0.032, rel_h[:, 2])
        * smoothstep(-0.028, 0.008, rel_h[:, 1])
    )
    # Soft muzzle mask (excludes eyes cleanly)
    w_muzzle = smoothstep(0.044, 0.012, d_nose) * smoothstep(0.018, 0.029, np.minimum(d_el, d_er))
    # Subtle full crown dome (keeps skull round and tall, NEVER flat!)
    w_crown = smoothstep(0.008, 0.042, rel_h[:, 2]) * smoothstep(0.092, 0.042, d_head) * (1.0 - w_ear_tip)
    # Chest ruff / bib mask
    w_ruff = smoothstep(-0.035, -0.140, y) * smoothstep(0.115, 0.190, z) * smoothstep(0.320, 0.250, z)
    # Sturdy barrel torso mask
    w_torso = smoothstep(0.100, 0.185, z) * smoothstep(0.285, 0.235, z) * smoothstep(-0.155, -0.075, y) * smoothstep(0.210, 0.130, y)
    # Tail plume radial mask
    t_dist, t_rad, t_u = tail_closest_info(p)
    w_tail = smoothstep(0.068, 0.022, t_dist) * smoothstep(0.155, 0.195, y) * smoothstep(0.265, 0.305, z)

    w_eye_l = smoothstep(0.024, 0.0155, d_el)
    w_eye_r = smoothstep(0.024, 0.0155, d_er)
    w_eye_any = np.maximum(w_eye_l, w_eye_r)

    eye_d_l, eye_sc = eval_breed_eye_params(morph_name)
    eye_d_r = mathutils.Vector((-eye_d_l.x, eye_d_l.y, eye_d_l.z))

    if morph_name == "Morph_CobbyBSH":
        # Authentic British Shorthair: gently fuller round teddy cheeks, tall round skull dome, softly rounded upright ears, broad plush chest & sturdy legs!
        dp[:, 0] += sx * (0.0058 * w_jowl + 0.0032 * w_crown + 0.0105 * w_torso + 0.0060 * w_ruff)
        dp[:, 1] += 0.0022 * w_muzzle - 0.0065 * w_ruff
        dp[:, 2] += -0.0042 * w_ear_tip + 0.0038 * w_crown - 0.0030 * w_jowl - 0.0050 * w_torso
        w_leg_up = smoothstep(0.055, 0.135, z) * smoothstep(0.230, 0.165, z)
        dp[:, 0] += sx * 0.0045 * w_leg_up
        dp += t_rad * (0.0050 * w_tail * (0.4 + 0.6 * np.sin(math.pi * t_u)))[:, None]

    elif morph_name == "Morph_DollPersian":
        # Authentic Doll-Face Persian: sweet subtly shorter nose, soft round apple cheeks, gentle smaller upright ears, huge cloud ruff & majestic bottle-brush tail!
        dp[:, 0] += sx * (0.0050 * w_jowl + 0.0030 * w_crown + 0.0095 * w_ruff + 0.0070 * w_torso)
        dp[:, 1] += 0.0048 * w_muzzle - 0.0135 * w_ruff
        dp[:, 2] += -0.0055 * w_ear_tip + 0.0042 * w_crown - 0.0028 * w_jowl - 0.0075 * w_ruff
        dp += t_rad * (0.0165 * w_tail * (0.30 + 0.70 * np.sin(math.pi * t_u)))[:, None]

    elif morph_name == "Morph_RegalRagdoll":
        # Authentic Ragdoll: proud slightly longer body & neck, lush sweeping chest bib, natural upright ears, dramatic feathery plume tail!
        w_front_stretch = smoothstep(-0.02, -0.14, y) * smoothstep(0.06, 0.16, z)
        w_rear_stretch = smoothstep(0.02, 0.14, y) * smoothstep(0.06, 0.16, z)
        dp[:, 0] += sx * (0.0040 * w_jowl + 0.0095 * w_ruff + 0.0035 * w_torso)
        dp[:, 1] += -0.0090 * w_front_stretch + 0.0095 * w_rear_stretch - 0.0125 * w_ruff
        dp[:, 2] += 0.0028 * w_ear_tip + 0.0035 * w_head - 0.0055 * w_ruff
        dp += t_rad * (0.0180 * w_tail * (0.28 + 0.72 * np.sin(math.pi * t_u)))[:, None]

    elif morph_name == "Morph_SleekTabby":
        # Authentic Sleek Tabby: leaner athletic torso & tucked waist, crisp alert upright ears, sleek tapered tail!
        dp[:, 0] += sx * (-0.0032 * w_jowl - 0.0085 * w_torso)
        dp[:, 1] += -0.0030 * w_muzzle + 0.0035 * w_ruff
        dp[:, 2] += 0.0062 * w_ear_tip + 0.0090 * w_torso * smoothstep(0.22, 0.12, z)
        dp += t_rad * (-0.0045 * w_tail)[:, None]

    # Blend eye socket vertices seamlessly to exact rigid+uniform eye transform (100% round spherical eyes!)
    dp_el = np.array(eye_d_l[:], dtype=np.float32)[None, :] + (p - el[None, :]) * (eye_sc - 1.0)
    dp_er = np.array(eye_d_r[:], dtype=np.float32)[None, :] + (p - er[None, :]) * (eye_sc - 1.0)
    dp = dp * (1.0 - w_eye_any[:, None]) + dp_el * w_eye_l[:, None] + dp_er * w_eye_r[:, None]

    # Strictly preserve floor plane (paws stay planted at z >= 0.0!)
    w_ground = smoothstep(0.012, 0.048, z)
    dp[:, 2] *= w_ground
    return p + dp


def add_morphs_to_mesh(obj, mode="deform", eye_center=None, is_left=True):
    """Adds Basis + 4 breed Shape Keys cleanly to any mesh object."""
    obj.shape_key_clear()
    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    n_v = len(obj.data.vertices)
    base_co = np.empty(n_v * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", base_co)
    base_pts = base_co.reshape(-1, 3)

    for mname in MORPH_NAMES:
        sk = obj.shape_key_add(name=mname, from_mix=False)
        sk.value = 0.0
        if mode == "deform":
            new_pts = eval_breed_deform(base_pts, mname)
        else:
            # Rigid translate + uniform scale around eyeball center!
            dl, sc = eval_breed_eye_params(mname)
            d = dl if is_left else mathutils.Vector((-dl.x, dl.y, dl.z))
            ec = np.array(eye_center[:], dtype=np.float32)[None, :]
            new_pts = ec + np.array(d[:], dtype=np.float32)[None, :] + (base_pts - ec) * sc
        sk.data.foreach_set("co", np.ascontiguousarray(new_pts, dtype=np.float32).ravel())


print("Sculpting 4 synchronized glTF breed morph targets across body, fur cards, rims, eyes & whiskers...", flush=True)
add_morphs_to_mesh(cat_obj, mode="deform")
add_morphs_to_mesh(fc_obj, mode="deform")
add_morphs_to_mesh(whiskers, mode="deform")
add_morphs_to_mesh(iris_l, mode="eye", eye_center=eye_l_pos, is_left=True)
add_morphs_to_mesh(cornea_l, mode="eye", eye_center=eye_l_pos, is_left=True)
add_morphs_to_mesh(rim_l, mode="eye", eye_center=eye_l_pos, is_left=True)
add_morphs_to_mesh(eyelid_l, mode="eye", eye_center=eye_l_pos, is_left=True)
add_morphs_to_mesh(iris_r, mode="eye", eye_center=eye_r_pos, is_left=False)
add_morphs_to_mesh(cornea_r, mode="eye", eye_center=eye_r_pos, is_left=False)
add_morphs_to_mesh(rim_r, mode="eye", eye_center=eye_r_pos, is_left=False)
add_morphs_to_mesh(eyelid_r, mode="eye", eye_center=eye_r_pos, is_left=False)

# Verify morph delta magnitudes!
for mname in MORPH_NAMES:
    b0 = np.array([v.co[:] for v in cat_obj.data.shape_keys.key_blocks["Basis"].data])
    b1 = np.array([v.co[:] for v in cat_obj.data.shape_keys.key_blocks[mname].data])
    max_d = float(np.linalg.norm(b1 - b0, axis=1).max())
    print(f"  {mname}: max vertex displacement = {max_d * 1000:.1f} mm", flush=True)

# ------------------------------------------------------------------
# 5. Build 100% Symmetrical Straight-Ahead 36-Bone Armature (Cat_Rig)
#    All Spine & Neck bones sit squarely on X=0.0 facing straight -Y!
# ------------------------------------------------------------------
arm_data = bpy.data.armatures.new("Cat_Rig")
arm_obj = bpy.data.objects.new("Cat_Rig", arm_data)
bpy.context.collection.objects.link(arm_obj)
bpy.context.view_layer.objects.active = arm_obj
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones

WORLD_X = mathutils.Vector((1.0, 0.0, 0.0))
WORLD_Z = mathutils.Vector((0.0, 0.0, 1.0))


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


add_bone("Root", (0.0, 0.0, 0.0), (0.0, -0.06, 0.0), align_z=WORLD_Z)

# Symmetrical spine & neck along X = 0.0 -> dead straight into eye_mid!
p_pelvis = (0.0,  0.140, 0.242)
p_sp1    = (0.0,  0.062, 0.234)
p_sp2    = (0.0, -0.018, 0.232)
p_chest  = (0.0, -0.098, 0.242)
p_neck1  = (0.0, -0.155, 0.278)
p_neck2  = (0.0, -0.192, 0.318)
p_head   = (0.0, eye_mid.y + 0.022, eye_mid.z - 0.004)
p_head_t = (0.0, eye_mid.y - 0.042, eye_mid.z - 0.004)

# Local +Z = World +Z (UP), Local +Y = -Y (FWD), Local +X = -X (RIGHT)!
# +rot.z yaws LEFT (+X), -rot.z yaws RIGHT (-X)! +rot.x pitches UP, -rot.x pitches DOWN!
add_bone("Pelvis", p_pelvis, p_sp1,   "Root",   False, align_z=WORLD_Z)
add_bone("Spine1", p_sp1,    p_sp2,   "Pelvis", True,  align_z=WORLD_Z)
add_bone("Spine2", p_sp2,    p_chest, "Spine1", True,  align_z=WORLD_Z)
add_bone("Chest",  p_chest,  p_neck1, "Spine2", True,  align_z=WORLD_Z)
add_bone("Neck1",  p_neck1,  p_neck2, "Chest",  True,  align_z=WORLD_Z)
add_bone("Neck2",  p_neck2,  p_head,  "Neck1",  True,  align_z=WORLD_Z)
add_bone("Head",   p_head,   p_head_t,"Neck2",  True,  align_z=WORLD_Z)

add_bone("Ear_L", ear_l_base, ear_l_tip, "Head", False, align_x=WORLD_X)
add_bone("Ear_R", ear_r_base, ear_r_tip, "Head", False, align_x=WORLD_X)


def add_h_bone(name, origin, length):
    b = eb.new(name)
    b.head = origin
    b.tail = origin + head_fwd * length
    b.parent = eb["Head"]
    b.use_connect = False
    b.align_roll(head_up)
    return b


add_h_bone("Eye_L", eye_l_pos, 0.018)
add_h_bone("Eye_R", eye_r_pos, 0.018)
add_h_bone("Eyelid_L", eye_l_pos, 0.022)
add_h_bone("Eyelid_R", eye_r_pos, 0.022)

# 6-bone tail chain from exact straightened tail landmarks!
# Prepend rump root + extend slightly to tip
t_chain = [mathutils.Vector((0.012, 0.172, 0.272))] + tail_lm
# Ensure strictly 7 points -> 6 bones!
while len(t_chain) > 7:
    t_chain.pop()
while len(t_chain) < 7:
    t_chain.append(t_chain[-1] + mathutils.Vector((0.0, 0.012, 0.022)))
for i in range(6):
    add_bone(
        f"Tail{i+1}",
        t_chain[i],
        t_chain[i + 1],
        "Pelvis" if i == 0 else f"Tail{i}",
        connect=(i > 0),
        align_x=WORLD_X,
    )

# Exact legs anchored to straightened paw landmarks!
pfl = paws_lm["FL"]
pfr = paws_lm["FR"]
phl = paws_lm["HL"]
phr = paws_lm["HR"]

# Front Legs (sagittal-aligned: local +X = World +X)
add_bone("Shoulder_L", (0.036, -0.092, 0.244), (pfl[0] + 0.008, pfl[1] - 0.012, 0.192), "Chest", False, align_x=WORLD_X)
add_bone("UpperArm_L", (pfl[0] + 0.008, pfl[1] - 0.012, 0.192), (pfl[0] + 0.006, pfl[1] + 0.004, 0.122), "Shoulder_L", True, align_x=WORLD_X)
add_bone("Forearm_L",  (pfl[0] + 0.006, pfl[1] + 0.004, 0.122), (pfl[0], pfl[1] + 0.004, 0.034), "UpperArm_L", True, align_x=WORLD_X)
add_bone("Paw_FL",     (pfl[0], pfl[1] + 0.004, 0.034), (pfl[0], pfl[1] - 0.028, 0.009), "Forearm_L", True, align_x=WORLD_X)

add_bone("Shoulder_R", (-0.036, -0.096, 0.244), (pfr[0] - 0.006, pfr[1] - 0.012, 0.192), "Chest", False, align_x=WORLD_X)
add_bone("UpperArm_R", (pfr[0] - 0.006, pfr[1] - 0.012, 0.192), (pfr[0] - 0.005, pfr[1] + 0.004, 0.122), "Shoulder_R", True, align_x=WORLD_X)
add_bone("Forearm_R",  (pfr[0] - 0.005, pfr[1] + 0.004, 0.122), (pfr[0], pfr[1] + 0.004, 0.034), "UpperArm_R", True, align_x=WORLD_X)
add_bone("Paw_FR",     (pfr[0], pfr[1] + 0.004, 0.034), (pfr[0], pfr[1] - 0.028, 0.009), "Forearm_R", True, align_x=WORLD_X)

# Hind Legs (sagittal-aligned: local +X = World +X)
add_bone("Hip_L",   (0.038, 0.132, 0.238), (phl[0] - 0.008, phl[1] - 0.056, 0.165), "Pelvis", False, align_x=WORLD_X)
add_bone("Thigh_L", (phl[0] - 0.008, phl[1] - 0.056, 0.165), (phl[0] - 0.008, phl[1] - 0.006, 0.095), "Hip_L", True, align_x=WORLD_X)
add_bone("Shin_L",  (phl[0] - 0.008, phl[1] - 0.006, 0.095), (phl[0], phl[1] + 0.004, 0.032), "Thigh_L", True, align_x=WORLD_X)
add_bone("Paw_BL",  (phl[0], phl[1] + 0.004, 0.032), (phl[0], phl[1] - 0.030, 0.009), "Shin_L", True, align_x=WORLD_X)

add_bone("Hip_R",   (-0.036, 0.124, 0.238), (phr[0] - 0.006, phr[1] - 0.054, 0.165), "Pelvis", False, align_x=WORLD_X)
add_bone("Thigh_R", (phr[0] - 0.006, phr[1] - 0.054, 0.165), (phr[0] - 0.004, phr[1] - 0.006, 0.095), "Hip_R", True, align_x=WORLD_X)
add_bone("Shin_R",  (phr[0] - 0.004, phr[1] - 0.006, 0.095), (phr[0], phr[1] + 0.004, 0.032), "Thigh_R", True, align_x=WORLD_X)
add_bone("Paw_BR",  (phr[0], phr[1] + 0.004, 0.032), (phr[0], phr[1] - 0.030, 0.009), "Shin_R", True, align_x=WORLD_X)

bpy.ops.object.mode_set(mode="OBJECT")
print(f"Built symmetrical 36-bone Cat_Rig ({len(arm_data.bones)} bones).", flush=True)

# ------------------------------------------------------------------
# 6. Clean Anatomical Skin Weighting for Cat_Body + Cat_FurCards + Face!
# ------------------------------------------------------------------
def bind_rigid(mesh_obj, bone_name):
    mesh_obj.vertex_groups.clear()
    vg = mesh_obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh_obj.data.vertices))), 1.0, "REPLACE")
    mesh_obj.parent = arm_obj
    m = mesh_obj.modifiers.new("Armature", "ARMATURE")
    m.object = arm_obj


for o, b in [
    (iris_l, "Eye_L"), (cornea_l, "Eye_L"),
    (iris_r, "Eye_R"), (cornea_r, "Eye_R"),
    (eyelid_l, "Eyelid_L"), (eyelid_r, "Eyelid_R"),
    (rim_l, "Head"), (rim_r, "Head"),
    (whiskers, "Head"),
]:
    bind_rigid(o, b)

cat_obj.vertex_groups.clear()
cat_obj.parent = arm_obj
amod = cat_obj.modifiers.new("Armature", "ARMATURE")
amod.object = arm_obj
amod.use_deform_preserve_volume = True

deform_bones = [b for b in arm_data.bones if b.name not in ("Root", "Eye_L", "Eye_R", "Eyelid_L", "Eyelid_R")]
bone_names = [b.name for b in deform_bones]
b_idx = {n: i for i, n in enumerate(bone_names)}
b_heads = np.array([b.head_local[:] for b in deform_bones], dtype=np.float32)
b_tails = np.array([b.tail_local[:] for b in deform_bones], dtype=np.float32)
n_v = len(cat_obj.data.vertices)
v_pos = np.array([v.co[:] for v in cat_obj.data.vertices], dtype=np.float32)
segs = b_tails - b_heads
seg_len2 = np.maximum(np.sum(segs * segs, axis=1), 1e-8)
n_b = len(deform_bones)
dists = np.empty((n_v, n_b), dtype=np.float32)
for bi in range(n_b):
    ap = v_pos - b_heads[bi]
    t = np.clip(np.dot(ap, segs[bi]) / seg_len2[bi], 0.0, 1.0)
    dists[:, bi] = np.linalg.norm(v_pos - (b_heads[bi] + t[:, None] * segs[bi]), axis=1)

is_tail = (v_pos[:, 2] > 0.270) & (v_pos[:, 1] > 0.160)
is_ear_zone = (v_pos[:, 2] > ear_z_lo - 0.004) & (v_pos[:, 1] < eye_mid.y + 0.095)
is_ear_l = is_ear_zone & (dists[:, b_idx["Ear_L"]] < 0.036) & (dists[:, b_idx["Ear_L"]] < dists[:, b_idx["Ear_R"]])
is_ear_r = is_ear_zone & (dists[:, b_idx["Ear_R"]] < 0.036) & (dists[:, b_idx["Ear_R"]] <= dists[:, b_idx["Ear_L"]])
is_face = (np.linalg.norm(v_pos - np.array(eye_mid[:], dtype=np.float32), axis=1) < 0.078) & ~is_ear_l & ~is_ear_r
is_low = v_pos[:, 2] < 0.165
is_fl = is_low & (v_pos[:, 0] > 0.0) & (v_pos[:, 1] < 0.02)
is_fr = is_low & (v_pos[:, 0] <= 0.0) & (v_pos[:, 1] < 0.02)
is_bl = is_low & (v_pos[:, 0] > 0.0) & (v_pos[:, 1] >= 0.02)
is_br = is_low & (v_pos[:, 0] <= 0.0) & (v_pos[:, 1] >= 0.02)

tail_ids = [b_idx[f"Tail{i}"] for i in range(1, 7)]
fl_ids = [b_idx[n] for n in ("Shoulder_L", "UpperArm_L", "Forearm_L", "Paw_FL")]
fr_ids = [b_idx[n] for n in ("Shoulder_R", "UpperArm_R", "Forearm_R", "Paw_FR")]
bl_ids = [b_idx[n] for n in ("Hip_L", "Thigh_L", "Shin_L", "Paw_BL")]
br_ids = [b_idx[n] for n in ("Hip_R", "Thigh_R", "Shin_R", "Paw_BR")]

d_eff = dists.copy()
INF = 10.0
d_eff[~is_tail[:, None] & np.isin(np.arange(n_b), tail_ids)[None, :]] += INF
d_eff[is_tail[:, None] & ~np.isin(np.arange(n_b), tail_ids + [b_idx["Pelvis"]])[None, :]] += INF
d_eff[~is_ear_l, b_idx["Ear_L"]] += INF
d_eff[~is_ear_r, b_idx["Ear_R"]] += INF
for mask, keep_ids in [(is_fl, fl_ids), (is_fr, fr_ids), (is_bl, bl_ids), (is_br, br_ids)]:
    d_eff[mask[:, None] & ~np.isin(np.arange(n_b), keep_ids)[None, :]] += INF
d_eff[(v_pos[:, 0] < -0.015)[:, None] & np.isin(np.arange(n_b), fl_ids + bl_ids)[None, :]] += INF
d_eff[(v_pos[:, 0] > 0.015)[:, None] & np.isin(np.arange(n_b), fr_ids + br_ids)[None, :]] += INF

W = np.exp(-((d_eff - d_eff.min(axis=1, keepdims=True)) / 0.028) ** 2)
W[W < 0.01] = 0.0
W /= np.maximum(W.sum(axis=1, keepdims=True), 1e-8)
W[is_face, :] = 0.0
W[is_face, b_idx["Head"]] = 1.0

edges = np.array([[e.vertices[0], e.vertices[1]] for e in cat_obj.data.edges], dtype=np.int32)
e0, e1 = edges[:, 0], edges[:, 1]
deg = np.zeros(n_v, dtype=np.float32)
np.add.at(deg, e0, 1.0)
np.add.at(deg, e1, 1.0)
deg = np.maximum(deg, 1.0)
for _ in range(16):
    acc = np.zeros_like(W)
    np.add.at(acc, e0, W[e1])
    np.add.at(acc, e1, W[e0])
    W = 0.55 * W + 0.45 * (acc / deg[:, None])
    W[is_face, :] = 0.0
    W[is_face, b_idx["Head"]] = 1.0

top4_idx = np.argpartition(W, -4, axis=1)[:, -4:]
top4_val = np.take_along_axis(W, top4_idx, axis=1)
top4_val[top4_val < 0.005] = 0.0
top4_val /= np.maximum(top4_val.sum(axis=1, keepdims=True), 1e-8)
vgs = [cat_obj.vertex_groups.new(name=n) for n in bone_names]
for vi in range(n_v):
    for k in range(4):
        w = float(top4_val[vi, k])
        if w > 0.0:
            vgs[int(top4_idx[vi, k])].add([vi], w, "REPLACE")

# Skin Cat_FurCards via exact nearest Cat_Body vertex weights (with rigid Ear_L/R & Head card lock!)
# Every single fur card is 12 vertices (4 rows x 3 cols) -> assign each card its root vertex weights so cards NEVER stretch/shear!
fc_obj.vertex_groups.clear()
fc_obj.parent = arm_obj
fc_mod = fc_obj.modifiers.new("Armature", "ARMATURE")
fc_mod.object = arm_obj
fc_mod.use_deform_preserve_volume = True
fc_vgs = [fc_obj.vertex_groups.new(name=n) for n in bone_names]

kd = KDTree(n_v)
for vi in range(n_v):
    kd.insert(cat_obj.data.vertices[vi].co, vi)
kd.balance()

card_zone_layer = fc_obj.data.attributes["_CARDZONE"].data
n_fcv = len(fc_obj.data.vertices)
# Each fur card has 12 sequential verts (row 0 = root: indices 0,1,2 -> center root is idx+1!)
verts_per_card = 12
n_cards = n_fcv // verts_per_card
for ci in range(n_cards):
    v_start = ci * verts_per_card
    root_co = fc_obj.data.vertices[v_start + 1].co
    zv = card_zone_layer[v_start + 1].vector
    card_v_indices = list(range(v_start, v_start + verts_per_card))
    if zv[0] > 0.5:
        # Ear furnishing card -> 100% rigid to Ear_L or Ear_R!
        bn = "Ear_L" if root_co.x >= 0.0 else "Ear_R"
        fc_vgs[b_idx[bn]].add(card_v_indices, 1.0, "REPLACE")
    elif zv[1] > 0.5:
        # Cheek/jawline card -> 100% rigid to Head!
        fc_vgs[b_idx["Head"]].add(card_v_indices, 1.0, "REPLACE")
    else:
        # Chest mane & bottle-brush tail cards -> exact nearest Cat_Body vertex weights!
        _co, nearest_vi, _d = kd.find(root_co)
        for k in range(4):
            w = float(top4_val[nearest_vi, k])
            if w > 0.0:
                fc_vgs[int(top4_idx[nearest_vi, k])].add(card_v_indices, w, "REPLACE")

print(f"Skinned Cat_Body ({n_v} verts) and Cat_FurCards ({n_cards} rigid-root cards, {n_fcv} verts)!", flush=True)

# ------------------------------------------------------------------
# 7. Exact World-Space 2-Bone Analytical IK & 9 Distinct Animations!
# ------------------------------------------------------------------
bpy.context.scene.render.fps = 30
bpy.context.view_layer.objects.active = arm_obj
bpy.ops.object.mode_set(mode="POSE")
for pb in arm_obj.pose.bones:
    pb.rotation_mode = "XYZ"

ALL_BONES = [
    "Pelvis", "Spine1", "Spine2", "Chest", "Neck1", "Neck2", "Head",
    "Ear_L", "Ear_R", "Eye_L", "Eye_R", "Eyelid_L", "Eyelid_R",
    "Shoulder_L", "UpperArm_L", "Forearm_L", "Paw_FL",
    "Shoulder_R", "UpperArm_R", "Forearm_R", "Paw_FR",
    "Hip_L", "Thigh_L", "Shin_L", "Paw_BL",
    "Hip_R", "Thigh_R", "Shin_R", "Paw_BR",
    "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6",
]


def reset_pose():
    for pb in arm_obj.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def set_pelvis_world_delta(dx, dy, dz):
    pb = arm_obj.pose.bones["Pelvis"]
    m_local = pb.bone.matrix_local.to_3x3().inverted()
    pb.location = m_local @ mathutils.Vector((dx, dy, dz))


def aim_bone_world(pb, target_dir, world_x_hint=WORLD_X):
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


def solve_leg_ik(upper_name, lower_name, paw_name, target_ankle, bend_dir, paw_curl_deg=0.0):
    bpy.context.view_layer.update()
    pb_u = arm_obj.pose.bones[upper_name]
    pb_l = arm_obj.pose.bones[lower_name]
    pb_p = arm_obj.pose.bones[paw_name]

    A = pb_u.head.copy()
    L1 = pb_u.bone.length
    L2 = pb_l.bone.length
    vec = target_ankle - A
    max_reach = (L1 + L2) * 0.996
    min_reach = abs(L1 - L2) + 0.008
    d = max(min_reach, min(max_reach, vec.length))
    u = vec.normalized()
    perp = bend_dir - u * bend_dir.dot(u)
    if perp.length < 1e-5:
        perp = mathutils.Vector((0.0, 1.0, 0.0))
    perp.normalize()
    along = (L1 * L1 + d * d - L2 * L2) / (2.0 * d)
    h = math.sqrt(max(0.0, L1 * L1 - along * along))
    J = A + u * along + perp * h
    T_clamped = A + u * d

    aim_bone_world(pb_u, J - A)
    aim_bone_world(pb_l, T_clamped - J)

    paw_rest_dir = (pb_p.bone.tail_local - pb_p.bone.head_local).normalized()
    r_x = mathutils.Matrix.Rotation(math.radians(paw_curl_deg), 3, "X")
    aim_bone_world(pb_p, r_x @ paw_rest_dir)


def set_euler_deg(bn, rx, ry, rz):
    arm_obj.pose.bones[bn].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def keyframe_all(frame):
    for bn in ALL_BONES:
        arm_obj.pose.bones[bn].keyframe_insert("rotation_euler", frame=frame)
    arm_obj.pose.bones["Pelvis"].keyframe_insert("location", frame=frame)


def build_action(name, n_frames, step_frames, pose_fn):
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    if hasattr(arm_obj.animation_data, "action_slot") and act.slots:
        arm_obj.animation_data.action_slot = act.slots[0]
    for f in range(0, n_frames + 1, step_frames):
        ph = (f % n_frames) / float(n_frames)
        reset_pose()
        pose_fn(ph)
        bpy.context.view_layer.update()
        keyframe_all(f)
    return act


REST_ANKLE = {
    "FL": arm_data.bones["Forearm_L"].tail_local.copy(),
    "FR": arm_data.bones["Forearm_R"].tail_local.copy(),
    "BL": arm_data.bones["Shin_L"].tail_local.copy(),
    "BR": arm_data.bones["Shin_R"].tail_local.copy(),
}
WALK_Y_FRONT = 0.5 * (REST_ANKLE["FL"].y + REST_ANKLE["FR"].y)
WALK_Y_BACK = 0.5 * (REST_ANKLE["BL"].y + REST_ANKLE["BR"].y)
WALK_Z_FRONT = REST_ANKLE["FL"].z
WALK_Z_BACK = REST_ANKLE["BL"].z
BEND_BACK = mathutils.Vector((0.0, 1.0, 0.0))


def sstep01(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def paw_cycle_target(ph, phase_off, rest_x, center_y, ground_z, stance_frac, d_stance, lift_h):
    p = (ph + phase_off) % 1.0
    if p <= stance_frac:
        s = p / stance_frac
        y = center_y - 0.5 * d_stance + s * d_stance
        z = ground_z
        toe_off = sstep01((s - 0.84) / 0.16)
        curl = 14.0 * toe_off
        return mathutils.Vector((rest_x, y, z)), curl, True
    else:
        u = (p - stance_frac) / (1.0 - stance_frac)
        su = sstep01(u)
        y = center_y + 0.5 * d_stance - su * d_stance
        arc = math.sin(math.pi * u) ** 1.15
        z = ground_z + lift_h * arc
        curl = 25.0 * math.sin(math.pi * (u ** 0.72)) - 6.0 * sstep01((u - 0.75) / 0.25)
        return mathutils.Vector((rest_x, y, z)), curl, False


def make_walk_pose_fn(stance_frac, d_stance, lift_h, pelvis_drop, bob_amp, sway_x, roll_deg, paw_x_scale, head_pitch, head_scan_deg, tail_lift_deg, tail_wag_deg):
    def pose_fn(ph):
        t = ph * 2.0 * math.pi
        bob = math.sin(2.0 * t + 0.35)
        sway = math.sin(t)

        set_pelvis_world_delta(sway_x * sway, 0.0, -pelvis_drop + bob_amp * bob)
        set_euler_deg("Pelvis", -1.4 * bob, -roll_deg * sway, -2.8 * sway)
        set_euler_deg("Spine1",  1.1 * bob,  roll_deg * 0.75 * sway,  3.2 * sway)
        set_euler_deg("Spine2", -0.9 * bob, -roll_deg * 0.75 * sway, -3.0 * sway)
        set_euler_deg("Chest",   1.1 * bob,  roll_deg * 0.90 * sway,  2.4 * sway)

        # Straight 0.00 deg rest head! Gentle natural curious micro-look left & right while walking!
        set_euler_deg("Neck1", head_pitch * 0.4, 0.0, head_scan_deg * 0.35 * sway)
        set_euler_deg("Neck2", head_pitch * 0.35, 0.0, head_scan_deg * 0.35 * sway)
        set_euler_deg("Head",  head_pitch * 0.25 - 0.7 * bob, 1.2 * sway, head_scan_deg * 0.30 * math.sin(t + 0.3))
        set_euler_deg("Ear_L", -2.5, 0.0, -2.5 * sway)
        set_euler_deg("Ear_R", -2.5, 0.0,  2.5 * sway)

        for i in range(6):
            set_euler_deg(
                f"Tail{i+1}",
                tail_lift_deg * (1.0 - 0.14 * i) + (2.0 if i == 0 else 0.5) * bob,
                0.0,
                -(tail_wag_deg + 1.2 * i) * math.sin(t - 0.52 * i),
            )

        t_fl, c_fl, _ = paw_cycle_target(ph, 0.24, REST_ANKLE["FL"].x * paw_x_scale, WALK_Y_FRONT, WALK_Z_FRONT, stance_frac, d_stance, lift_h)
        t_fr, c_fr, _ = paw_cycle_target(ph, 0.74, REST_ANKLE["FR"].x * paw_x_scale, WALK_Y_FRONT, WALK_Z_FRONT, stance_frac, d_stance, lift_h)
        t_bl, c_bl, _ = paw_cycle_target(ph, 0.00, REST_ANKLE["BL"].x * paw_x_scale, WALK_Y_BACK,  WALK_Z_BACK,  stance_frac, d_stance, lift_h)
        t_br, c_br, _ = paw_cycle_target(ph, 0.50, REST_ANKLE["BR"].x * paw_x_scale, WALK_Y_BACK,  WALK_Z_BACK,  stance_frac, d_stance, lift_h)

        set_euler_deg("Shoulder_L", (t_fl.y - WALK_Y_FRONT) * 235.0, 0.0, 0.0)
        set_euler_deg("Shoulder_R", (t_fr.y - WALK_Y_FRONT) * 235.0, 0.0, 0.0)
        set_euler_deg("Hip_L",      (t_bl.y - WALK_Y_BACK)  * 260.0, 0.0, 0.0)
        set_euler_deg("Hip_R",      (t_br.y - WALK_Y_BACK)  * 260.0, 0.0, 0.0)
        bpy.context.view_layer.update()

        solve_leg_ik("UpperArm_L", "Forearm_L", "Paw_FL", t_fl, BEND_BACK, c_fl)
        solve_leg_ik("UpperArm_R", "Forearm_R", "Paw_FR", t_fr, BEND_BACK, c_fr)
        solve_leg_ik("Thigh_L",    "Shin_L",    "Paw_BL", t_bl, BEND_BACK, c_bl)
        solve_leg_ik("Thigh_R",    "Shin_R",    "Paw_BR", t_br, BEND_BACK, c_br)

    return pose_fn


# 3 GENUINELY DISTINCT GROUNDED BREED WALK GAITS!
WALK_SPECS = {
    "Walk_Plush": dict(
        frames=42, stance_frac=0.68, d_stance=0.146, lift_h=0.032,
        pelvis_drop=0.015, bob_amp=0.0028, sway_x=0.005, roll_deg=1.6,
        paw_x_scale=0.96, head_pitch=2.5, head_scan_deg=6.0, tail_lift_deg=-8.0, tail_wag_deg=6.5,
    ),
    "Walk_Cobby": dict(
        frames=38, stance_frac=0.68, d_stance=0.118, lift_h=0.028,
        pelvis_drop=0.018, bob_amp=0.0042, sway_x=0.010, roll_deg=4.6,
        paw_x_scale=1.18, head_pitch=1.0, head_scan_deg=4.0, tail_lift_deg=-18.0, tail_wag_deg=4.5,
    ),
    "Walk_Brisk": dict(
        frames=30, stance_frac=0.62, d_stance=0.156, lift_h=0.042,
        pelvis_drop=0.016, bob_amp=0.0048, sway_x=0.004, roll_deg=2.2,
        paw_x_scale=0.78, head_pitch=-3.0, head_scan_deg=3.5, tail_lift_deg=-2.0, tail_wag_deg=9.0,
    ),
}

# Action: Idle_LookAround (180 frames = 6.0s — GENUINELY looks RIGHT, CENTER, LEFT + tilts head curiously!)
def pose_idle_lookaround(ph):
    t = ph * 2.0 * math.pi
    br = math.sin(t * 3.0)
    sw = math.sin(t)
    # Smooth symmetric gaze sweep: 0 -> RIGHT (-38 deg) -> CENTER (0) -> LEFT (+38 deg) -> CENTER (0)!
    # Using smooth sin(t) + 2nd harmonic dwell so the cat pauses naturally looking BOTH RIGHT and LEFT!
    look_yaw = -38.0 * math.sin(t) - 6.0 * math.sin(3.0 * t)
    look_pitch = 4.5 * math.sin(2.0 * t + 0.4)
    look_tilt = 7.5 * math.sin(t + 0.5)

    # Two natural blinks per 6s cycle!
    bl1 = math.sin(((ph - 0.28) / 0.055) * math.pi) if 0.28 <= ph <= 0.335 else 0.0
    bl2 = math.sin(((ph - 0.78) / 0.065) * math.pi) if 0.78 <= ph <= 0.845 else 0.0
    bl = max(bl1, bl2)
    # Independent right & left ear flicks!
    ear_l_tw = math.sin(((ph - 0.16) / 0.06) * math.pi) if 0.16 <= ph <= 0.22 else 0.0
    ear_r_tw = math.sin(((ph - 0.62) / 0.06) * math.pi) if 0.62 <= ph <= 0.68 else 0.0

    set_pelvis_world_delta(0.0, 0.0, -0.004 + 0.0014 * br)
    set_euler_deg("Pelvis", -0.4 * br, 0.0, -0.4 * sw)
    set_euler_deg("Spine1", -0.7 * br, 0.0,  0.5 * sw)
    set_euler_deg("Spine2", -1.0 * br, 0.0, -0.6 * sw)
    set_euler_deg("Chest",   0.7 * br, 0.0,  look_yaw * 0.10)
    set_euler_deg("Neck1",   look_pitch * 0.30, 0.0, look_yaw * 0.28)
    set_euler_deg("Neck2",   look_pitch * 0.35, look_tilt * 0.35, look_yaw * 0.32)
    set_euler_deg("Head",    look_pitch * 0.35, look_tilt * 0.65, look_yaw * 0.30)
    set_euler_deg("Ear_L",   2.0 * br + 12.0 * ear_l_tw, 0.0, -9.0 * ear_l_tw - 2.0 * sw)
    set_euler_deg("Ear_R",   1.6 * br + 12.0 * ear_r_tw, 0.0,  9.0 * ear_r_tw + 2.0 * sw)
    set_euler_deg("Eyelid_L", -68.0 * bl, 0.0, 0.0)
    set_euler_deg("Eyelid_R", -68.0 * bl, 0.0, 0.0)
    for i in range(6):
        set_euler_deg(f"Tail{i+1}", (1.8 + 0.4 * i) * math.sin(t * 2.0 - 0.45 * i), 0.0, (4.8 + 1.4 * i) * math.sin(t - 0.45 * i))

    bpy.context.view_layer.update()
    solve_leg_ik("UpperArm_L", "Forearm_L", "Paw_FL", REST_ANKLE["FL"], BEND_BACK, 0.0)
    solve_leg_ik("UpperArm_R", "Forearm_R", "Paw_FR", REST_ANKLE["FR"], BEND_BACK, 0.0)
    solve_leg_ik("Thigh_L",    "Shin_L",    "Paw_BL", REST_ANKLE["BL"], BEND_BACK, 0.0)
    solve_leg_ik("Thigh_R",    "Shin_R",    "Paw_BR", REST_ANKLE["BR"], BEND_BACK, 0.0)


# Action: Turn_Step (24 frames = 0.80s — Crisp Grounded 4-Paw Stepping Pivot!)
def pose_turn_step(ph):
    t = ph * 2.0 * math.pi
    bob = math.sin(2.0 * t)
    sway = math.sin(t)
    set_pelvis_world_delta(0.008 * sway, 0.0, -0.015 + 0.003 * bob)
    set_euler_deg("Pelvis", -1.0 * bob, -2.5 * sway, -3.5 * sway)
    set_euler_deg("Spine1",  0.8 * bob,  2.0 * sway,  3.5 * sway)
    set_euler_deg("Spine2", -0.8 * bob, -1.8 * sway, -3.0 * sway)
    set_euler_deg("Chest",   0.8 * bob,  2.0 * sway,  2.5 * sway)
    set_euler_deg("Neck1",   1.5, 0.0, 0.0)
    set_euler_deg("Neck2",   1.0, 0.0, 0.0)
    set_euler_deg("Head",    0.0, 0.0, 0.0)
    for i in range(6):
        set_euler_deg(f"Tail{i+1}", -10.0 + i * 1.5, 0.0, (7.0 + 1.5 * i) * math.sin(t - 0.5 * i))

    # Crisp diagonal-offset grounded stepping lift (always 2-3 paws planted!)
    def pivot_paw(phase_off, rest_p, lat_sign):
        p = (ph + phase_off) % 1.0
        if p <= 0.65:
            return rest_p.copy(), 0.0
        u = (p - 0.65) / 0.35
        lift = 0.028 * (math.sin(math.pi * u) ** 1.1)
        shift_x = lat_sign * 0.010 * math.sin(math.pi * u)
        shift_y = -0.018 * math.sin(math.pi * u)
        return mathutils.Vector((rest_p.x + shift_x, rest_p.y + shift_y, rest_p.z + lift)), 16.0 * math.sin(math.pi * u)

    t_fl, c_fl = pivot_paw(0.00, REST_ANKLE["FL"],  1.0)
    t_br, c_br = pivot_paw(0.25, REST_ANKLE["BR"], -1.0)
    t_fr, c_fr = pivot_paw(0.50, REST_ANKLE["FR"], -1.0)
    t_bl, c_bl = pivot_paw(0.75, REST_ANKLE["BL"],  1.0)
    bpy.context.view_layer.update()
    solve_leg_ik("UpperArm_L", "Forearm_L", "Paw_FL", t_fl, BEND_BACK, c_fl)
    solve_leg_ik("UpperArm_R", "Forearm_R", "Paw_FR", t_fr, BEND_BACK, c_fr)
    solve_leg_ik("Thigh_L",    "Shin_L",    "Paw_BL", t_bl, BEND_BACK, c_bl)
    solve_leg_ik("Thigh_R",    "Shin_R",    "Paw_BR", t_br, BEND_BACK, c_br)


# Action: Eat_Drink (90 frames = 3.0s — Straight centered head lowered smoothly to bowl!)
def pose_eat_drink(ph):
    t = ph * 2.0 * math.pi
    lap = math.sin(t * 4.0)
    sw = math.sin(t)
    set_pelvis_world_delta(0.0, -0.016, -0.028 + 0.002 * lap)
    set_euler_deg("Pelvis", -6.0, 0.0, -0.8 * sw)
    set_euler_deg("Spine1", -6.0, 0.0,  0.6 * sw)
    set_euler_deg("Spine2", -7.0, 0.0, -0.6 * sw)
    set_euler_deg("Chest", -12.0, 0.0,  0.0)
    set_euler_deg("Neck1", -24.0 - 2.0 * lap, 0.0, 0.0)
    set_euler_deg("Neck2", -22.0 - 2.8 * lap, 0.0, 0.0)
    set_euler_deg("Head",  -14.0 - 4.0 * lap, 1.5 * sw, 0.0)
    set_euler_deg("Ear_L",  -4.0, 0.0, -4.0)
    set_euler_deg("Ear_R",  -4.0, 0.0,  4.0)
    set_euler_deg("Eyelid_L", -36.0 - 10.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    set_euler_deg("Eyelid_R", -36.0 - 10.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    for i in range(6):
        set_euler_deg(f"Tail{i+1}", -14.0 + i * 2.5, 0.0, (5.0 + 1.4 * i) * math.sin(t - 0.5 * i))
    set_euler_deg("Shoulder_L", -12.0, 0.0, 0.0)
    set_euler_deg("Shoulder_R", -12.0, 0.0, 0.0)
    set_euler_deg("Hip_L", 8.0, 0.0, 0.0)
    set_euler_deg("Hip_R", 8.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    solve_leg_ik("UpperArm_L", "Forearm_L", "Paw_FL", mathutils.Vector((REST_ANKLE["FL"].x + 0.010, WALK_Y_FRONT - 0.010, WALK_Z_FRONT)), BEND_BACK, 0.0)
    solve_leg_ik("UpperArm_R", "Forearm_R", "Paw_FR", mathutils.Vector((REST_ANKLE["FR"].x - 0.010, WALK_Y_FRONT - 0.010, WALK_Z_FRONT)), BEND_BACK, 0.0)
    solve_leg_ik("Thigh_L",    "Shin_L",    "Paw_BL", REST_ANKLE["BL"], BEND_BACK, 0.0)
    solve_leg_ik("Thigh_R",    "Shin_R",    "Paw_BR", REST_ANKLE["BR"], BEND_BACK, 0.0)


# Action: Happy_Purr (120 frames = 4.0s — Symmetric left & right affectionate nuzzle!)
def pose_purr(ph):
    t = ph * 2.0 * math.pi
    sb = 0.55 + 0.38 * math.sin(t - 0.4)
    nz = math.sin(t)
    set_pelvis_world_delta(0.0, 0.0, -0.008 + 0.0025 * math.sin(t * 2.0))
    set_euler_deg("Pelvis", -0.8 * math.sin(t * 2.0), 0.0, -1.2 * nz)
    set_euler_deg("Spine1", -1.8 * math.sin(t * 2.0), 0.0, -1.5 * nz)
    set_euler_deg("Spine2", -2.2 - math.sin(t * 2.0), 0.0, -1.6 * nz)
    set_euler_deg("Chest",  -1.0, 0.0, -2.0 * nz)
    set_euler_deg("Neck1",   4.0 - 2.0 * nz, -3.5 * nz, 8.0 * nz)
    set_euler_deg("Neck2",   4.5 - 2.5 * nz, -4.5 * nz, 10.0 * nz)
    set_euler_deg("Head",    6.0 - 3.0 * nz, -8.5 * nz, 11.0 * math.cos(t))
    set_euler_deg("Ear_L",  -4.0, 0.0, -4.0)
    set_euler_deg("Ear_R",  -4.0, 0.0,  4.0)
    set_euler_deg("Eyelid_L", -74.0 * sb, 0.0, 0.0)
    set_euler_deg("Eyelid_R", -74.0 * sb, 0.0, 0.0)
    for i in range(6):
        set_euler_deg(f"Tail{i+1}", -2.0 + i * 1.8, 0.0, (5.0 + 1.5 * i) * math.sin(t * 2.0 - 0.5 * i))
    bpy.context.view_layer.update()
    solve_leg_ik("UpperArm_L", "Forearm_L", "Paw_FL", REST_ANKLE["FL"], BEND_BACK, 0.0)
    solve_leg_ik("UpperArm_R", "Forearm_R", "Paw_FR", REST_ANKLE["FR"], BEND_BACK, 0.0)
    solve_leg_ik("Thigh_L",    "Shin_L",    "Paw_BL", REST_ANKLE["BL"], BEND_BACK, 0.0)
    solve_leg_ik("Thigh_R",    "Shin_R",    "Paw_BR", REST_ANKLE["BR"], BEND_BACK, 0.0)


# Action: Sit_Loaf (120 frames = 4.0s — Grounded feline sit looking left & right!)
def pose_sit(ph):
    t = ph * 2.0 * math.pi
    br = math.sin(t * 2.0)
    sw = math.sin(t)
    bl = math.sin(((ph - 0.55) / 0.10) * math.pi) if 0.55 <= ph <= 0.65 else 0.0
    set_pelvis_world_delta(0.0, 0.025, -0.105 + 0.002 * br)
    set_euler_deg("Pelvis", 32.0 - 0.7 * br, 0.0, 0.0)
    set_euler_deg("Spine1", 10.0 - 0.8 * br, 0.0, 0.0)
    set_euler_deg("Spine2",  4.0 - 0.8 * br, 0.0, 0.0)
    set_euler_deg("Chest", -14.0, 0.0, 0.0)
    set_euler_deg("Neck1", -15.0, 0.0,  7.0 * sw)
    set_euler_deg("Neck2", -11.0, 0.0,  9.0 * sw)
    set_euler_deg("Head",   -5.0 - 1.4 * sw, -3.5 * sw, 10.0 * math.cos(t))
    set_euler_deg("Ear_L",  -2.5, 0.0, -3.0 * sw)
    set_euler_deg("Ear_R",  -2.5, 0.0,  3.0 * sw)
    set_euler_deg("Eyelid_L", -10.0 - 58.0 * bl, 0.0, 0.0)
    set_euler_deg("Eyelid_R", -10.0 - 58.0 * bl, 0.0, 0.0)
    set_euler_deg("Shoulder_L", -24.0, 0.0, 0.0)
    set_euler_deg("Shoulder_R", -24.0, 0.0, 0.0)
    set_euler_deg("Hip_L", -42.0, 0.0, -6.0)
    set_euler_deg("Hip_R", -42.0, 0.0,  6.0)
    bpy.context.view_layer.update()
    solve_leg_ik("UpperArm_L", "Forearm_L", "Paw_FL", mathutils.Vector((REST_ANKLE["FL"].x * 0.82, WALK_Y_FRONT + 0.030, WALK_Z_FRONT)), BEND_BACK, 0.0)
    solve_leg_ik("UpperArm_R", "Forearm_R", "Paw_FR", mathutils.Vector((REST_ANKLE["FR"].x * 0.82, WALK_Y_FRONT + 0.030, WALK_Z_FRONT)), BEND_BACK, 0.0)
    solve_leg_ik("Thigh_L",    "Shin_L",    "Paw_BL", mathutils.Vector((REST_ANKLE["BL"].x + 0.014, 0.095, WALK_Z_BACK)), BEND_BACK, 0.0)
    solve_leg_ik("Thigh_R",    "Shin_R",    "Paw_BR", mathutils.Vector((REST_ANKLE["BR"].x - 0.014, 0.095, WALK_Z_BACK)), BEND_BACK, 0.0)
    for i, pitch in enumerate([-48.0, -24.0, -8.0, 2.0, 6.0, 8.0]):
        set_euler_deg(f"Tail{i+1}", pitch, 0.0, (22.0 - 1.2 * i) + (2.5 + 0.4 * i) * sw)


# Action: Flop_Melt (120 frames = 4.0s — Cozy sunlit nap!)
def pose_flop(ph):
    t = ph * 2.0 * math.pi
    br = math.sin(t * 2.0)
    sw = math.sin(t)
    set_pelvis_world_delta(0.0, 0.010, -0.125 + 0.0025 * br)
    set_euler_deg("Pelvis",  6.0 - br, -5.0, 0.0)
    set_euler_deg("Spine1", -3.0 - 1.3 * br, -2.5, -4.0)
    set_euler_deg("Spine2", -4.0 - 1.5 * br, -2.0, -5.0)
    set_euler_deg("Chest",  -4.0,  2.5, -4.0)
    set_euler_deg("Neck1",  -8.0,  3.5,  3.0)
    set_euler_deg("Neck2",  -8.0,  3.5,  4.0)
    set_euler_deg("Head",   -6.0 - 1.5 * br, 7.0 - 2.0 * sw, 5.0)
    set_euler_deg("Ear_L",  -5.0, 0.0, -5.0)
    set_euler_deg("Ear_R",  -5.0, 0.0,  5.0)
    set_euler_deg("Eyelid_L", -62.0 - 12.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    set_euler_deg("Eyelid_R", -62.0 - 12.0 * (0.5 + 0.5 * math.sin(t)), 0.0, 0.0)
    set_euler_deg("Shoulder_L", -34.0, 0.0, -8.0)
    set_euler_deg("Shoulder_R", -34.0, 0.0,  8.0)
    set_euler_deg("Hip_L", -48.0, 0.0, -10.0)
    set_euler_deg("Hip_R", -48.0, 0.0,  10.0)
    bpy.context.view_layer.update()
    solve_leg_ik("UpperArm_L", "Forearm_L", "Paw_FL", mathutils.Vector((REST_ANKLE["FL"].x + 0.008, WALK_Y_FRONT - 0.052, WALK_Z_FRONT)), BEND_BACK, 0.0)
    solve_leg_ik("UpperArm_R", "Forearm_R", "Paw_FR", mathutils.Vector((REST_ANKLE["FR"].x - 0.008, WALK_Y_FRONT - 0.052, WALK_Z_FRONT)), BEND_BACK, 0.0)
    solve_leg_ik("Thigh_L",    "Shin_L",    "Paw_BL", mathutils.Vector((REST_ANKLE["BL"].x + 0.022, 0.098, WALK_Z_BACK)), BEND_BACK, 0.0)
    solve_leg_ik("Thigh_R",    "Shin_R",    "Paw_BR", mathutils.Vector((REST_ANKLE["BR"].x - 0.022, 0.098, WALK_Z_BACK)), BEND_BACK, 0.0)
    for i, pitch in enumerate([-56.0, -22.0, -6.0, 2.0, 6.0, 8.0]):
        set_euler_deg(f"Tail{i+1}", pitch, 0.0, (28.0 - 2.0 * i) + (2.5 + 0.4 * i) * sw)


acts = [build_action("Idle_LookAround", 180, 4, pose_idle_lookaround)]
walk_calib = {}
for wname, sp in WALK_SPECS.items():
    fn = make_walk_pose_fn(
        sp["stance_frac"], sp["d_stance"], sp["lift_h"],
        sp["pelvis_drop"], sp["bob_amp"], sp["sway_x"], sp["roll_deg"],
        sp["paw_x_scale"], sp["head_pitch"], sp["head_scan_deg"],
        sp["tail_lift_deg"], sp["tail_wag_deg"],
    )
    a = build_action(wname, sp["frames"], 2, fn)
    acts.append(a)
    dur = sp["frames"] / 30.0
    stride = sp["d_stance"] / sp["stance_frac"]
    spd = stride / dur
    walk_calib[wname] = {
        "duration_s": round(dur, 4),
        "stance_fraction": sp["stance_frac"],
        "stance_sweep_m": sp["d_stance"],
        "stride_per_cycle_m": round(stride, 4),
        "natural_speed_mps": round(spd, 4),
    }

acts.extend([
    build_action("Turn_Step",  24,  2, pose_turn_step),
    build_action("Eat_Drink",  90,  3, pose_eat_drink),
    build_action("Happy_Purr", 120, 4, pose_purr),
    build_action("Sit_Loaf",   120, 4, pose_sit),
    build_action("Flop_Melt",  120, 4, pose_flop),
])

# Verify floor grounding on ALL 3 walk clips!
deps = bpy.context.evaluated_depsgraph_get()
for a in acts:
    if not a.name.startswith("Walk_"):
        continue
    arm_obj.animation_data.action = a
    if hasattr(arm_obj.animation_data, "action_slot") and a.slots:
        arm_obj.animation_data.action_slot = a.slots[0]
    n_f = WALK_SPECS[a.name]["frames"]
    min_g = 4
    for f in range(0, n_f, 2):
        bpy.context.scene.frame_set(f)
        deps.update()
        ea = arm_obj.evaluated_get(deps)
        g = 0
        for pn, gz in [("Paw_FL", WALK_Z_FRONT), ("Paw_FR", WALK_Z_FRONT), ("Paw_BL", WALK_Z_BACK), ("Paw_BR", WALK_Z_BACK)]:
            h = ea.matrix_world @ ea.pose.bones[pn].head
            if abs(h.z - gz) < 0.005:
                g += 1
        min_g = min(min_g, g)
    print(f"GROUNDED CHECK {a.name}: min_paws_on_floor={min_g}, speed={walk_calib[a.name]['natural_speed_mps']} m/s", flush=True)
    assert min_g >= 2, f"{a.name} had fewer than 2 grounded paws!"

# Push all 9 actions into NLA strips for glTF export
arm_obj.animation_data.action = None
for a in acts:
    tr = arm_obj.animation_data.nla_tracks.new()
    tr.name = a.name
    tr.strips.new(a.name, 0, a)

bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.scene.frame_set(0)

# Save full rigged v3 blend
rig_blend = os.path.join(OUT_DIR, "cat_v3_studio_rigged.blend")
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=rig_blend)

# Export compact high-detail GLB with Shape Keys + Dual-UV Fur Cards + 9 IK Clips!
bpy.ops.object.select_all(action="DESELECT")
export_objs = [arm_obj, cat_obj, fc_obj, iris_l, iris_r, cornea_l, cornea_r, rim_l, rim_r, eyelid_l, eyelid_r, whiskers]
for o in export_objs:
    o.select_set(True)

out_glb = os.path.join(OUT_DIR, "cat_v3_studio.glb")
bpy.ops.export_scene.gltf(
    filepath=out_glb,
    export_format="GLB",
    use_selection=True,
    export_texcoords=True,
    export_normals=True,
    export_morph=True,
    export_morph_normal=True,
    export_attributes=True,
    export_materials="EXPORT",
    export_image_format="JPEG",
    export_image_quality=85,
    export_skins=True,
    export_animations=True,
    export_nla_strips=True,
    export_optimize_animation_size=True,
)

out_web_glb = os.path.join(OUT_DIR, "cat_v3_studio_web.glb")
bpy.ops.export_scene.gltf(
    filepath=out_web_glb,
    export_format="GLB",
    use_selection=True,
    export_texcoords=True,
    export_normals=True,
    export_morph=True,
    export_morph_normal=False,
    export_attributes=True,
    export_materials="EXPORT",
    export_image_format="NONE",
    export_skins=True,
    export_animations=True,
    export_nla_strips=True,
    export_optimize_animation_size=True,
)

meta_v3 = {
    "morph_targets": MORPH_NAMES,
    "walks": walk_calib,
    "animations": [a.name for a in acts],
    "glb_bytes": os.path.getsize(out_glb),
    "web_glb_bytes": os.path.getsize(out_web_glb),
    "head_polys": LM["head_polys"],
    "total_polys": LM["total_polys"],
    "fur_card_count": n_cards,
    "head_yaw_deg": LM["head_yaw_deg"],
}
with open(os.path.join(OUT_DIR, "v3_cat_meta.json"), "w") as f:
    json.dump(meta_v3, f, indent=2)

print(f"EXPORTED {out_glb} ({os.path.getsize(out_glb)/1024:.1f} KB) + {out_web_glb} ({os.path.getsize(out_web_glb)/1024:.1f} KB)!", flush=True)
