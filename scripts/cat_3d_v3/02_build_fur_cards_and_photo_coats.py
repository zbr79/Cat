import json
import math
import os
import bpy
import bmesh
import mathutils
from mathutils.bvhtree import BVHTree
import numpy as np

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
CAND_A = os.path.join(ART_DIR, "scratch/cat_3d_build/candidate_a")
HERO_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/hero_cat_v1")
OUT_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v3_cat_studio")
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def smoothstep(e0, e1, x):
    d = e1 - e0
    if abs(d) < 1e-8:
        return np.zeros_like(x, dtype=np.float32) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - e0) / d, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ------------------------------------------------------------------
# 1. Generate Crisp 512x512 Multi-Strand Tapered Alpha Fur-Card Texture
#    4 distinct silky clump columns (u in [0..0.25, 0.25..0.5, 0.5..0.75, 0.75..1.0])
#    v=0 is root (planted in skin), v=1 is feathered translucent hair tip!
# ------------------------------------------------------------------
def make_fur_card_sheet():
    W, H = 512, 512
    rng = np.random.default_rng(2026)
    alpha = np.zeros((H, W), dtype=np.float32)
    shade = np.zeros((H, W), dtype=np.float32)
    weight_sum = np.full((H, W), 1e-6, dtype=np.float32)

    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)  # 0=root -> 1=tip
    xs = np.linspace(0.0, 1.0, W, dtype=np.float32)

    for col in range(4):
        u0 = col * 0.25 + 0.022
        u1 = (col + 1) * 0.25 - 0.022
        uc = 0.5 * (u0 + u1)
        half_w = 0.5 * (u1 - u0)

        # Soft silky under-down feather cushion in center-root so wisps blend seamlessly into coat!
        du_c = (xs[None, :] - uc) / max(half_w * 0.72, 1e-4)
        down_y = np.clip((ys - 0.04) / 0.14, 0.0, 1.0) * np.clip((0.72 - ys) / 0.48, 0.0, 1.0) ** 1.4
        down_a = np.exp(-0.5 * (du_c * du_c) / 0.42) * down_y[:, None] * 0.55
        alpha = np.maximum(alpha, down_a)
        shade += down_a * 0.98
        weight_sum += down_a

        # 140 ultra-fine silky overlapping tapered hair fibers!
        for _ in range(140):
            r_off = max(-0.82, min(0.82, float(rng.normal(0.0, 0.34))))
            root_u = uc + r_off * half_w
            fan = r_off * float(rng.uniform(0.04, 0.16)) * half_w
            bend = float(rng.uniform(-0.10, 0.10)) * half_w
            h_len = float(rng.uniform(0.48, 0.96)) * (1.0 - 0.28 * abs(r_off))
            w_px = float(rng.uniform(1.1, 2.5)) / W
            bright = float(rng.uniform(0.92, 1.08))

            y_valid = ys <= h_len
            u_norm = np.clip(ys / max(h_len, 1e-4), 0.0, 1.0)
            u_curve = root_u + fan * (u_norm ** 1.15) + bend * (u_norm ** 2.0)
            rad_y = w_px * (1.0 - 0.80 * (u_norm ** 1.3))
            # Smooth feather fade at BOTH root and wispy tip!
            root_fade = np.clip(u_norm / 0.16, 0.0, 1.0) ** 0.85
            tip_fade = np.clip((1.0 - u_norm) / 0.38, 0.0, 1.0) ** 1.15

            du = np.abs(xs[None, :] - u_curve[:, None])
            contrib = np.clip(1.0 - du / np.maximum(rad_y[:, None], 1e-5), 0.0, 1.0) ** 1.25
            contrib *= (tip_fade * root_fade * y_valid)[:, None]
            tone = bright * (0.94 + 0.10 * u_norm)[:, None]

            alpha = np.maximum(alpha, contrib * 0.82)
            shade += contrib * tone
            weight_sum += contrib

    lum = np.clip(shade / weight_sum, 0.88, 1.08)
    lum = np.where(alpha > 0.01, lum, 1.0)
    alpha = np.clip(alpha, 0.0, 1.0)

    rgba = np.stack([lum, lum, lum, alpha], axis=-1).astype(np.float32)
    im = bpy.data.images.new("fur_card_sheet", width=W, height=H, alpha=True)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(np.ascontiguousarray(rgba).ravel())
    out_p = os.path.join(TEX_DIR, "fur_card_sheet.png")
    im.filepath_raw = out_p
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    print(f"Saved silky feathered {out_p}", flush=True)


make_fur_card_sheet()


# ------------------------------------------------------------------
# 2. Generate 5 Depth-Shaded Crystalline Radial Feline Irises (512x512)
#    Includes authentic upper-eyelid ambient shadow gradient like p4_macro!
# ------------------------------------------------------------------
def make_irises_v3():
    src = os.path.join(HERO_DIR, "textures/cat_iris_512.png")
    im = bpy.data.images.load(src)
    w, h = im.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(buf)
    bpy.data.images.remove(im)
    rgb = buf.reshape((h, w, 4))[..., :3]
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]

    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xs / (w - 1) - 0.5) * 2.0
    ny = (ys / (h - 1) - 0.5) * 2.0  # +ny is TOP of iris in Blender pixels!
    rad = np.hypot(nx, ny)

    is_pupil = (lum < 0.032) & (rad < 0.58)
    fib = np.power(np.clip((lum - 0.025) / 0.78, 0.0, 1.0), 0.78)
    inner_glow = np.clip((0.54 - rad) / 0.28, 0.0, 1.0)
    limbal = np.clip((rad - 0.78) / 0.18, 0.0, 1.0)
    outer_fade = np.clip((0.98 - rad) / 0.08, 0.0, 1.0)
    # Authentic upper-eyelid ambient occlusion depth shadow (makes eyes look deeply recessed & alive!)
    upper_ao = 1.0 - 0.28 * smoothstep(0.22, 0.88, ny)

    palettes = {
        "iris_amber":    ((0.92, 0.66, 0.15), (1.00, 0.88, 0.36), (0.30, 0.20, 0.04)),
        "iris_copper":   ((0.94, 0.46, 0.09), (1.00, 0.72, 0.22), (0.32, 0.12, 0.02)),
        "iris_blue":     ((0.16, 0.54, 0.94), (0.58, 0.88, 1.00), (0.05, 0.18, 0.42)),
        "iris_violet":   ((0.44, 0.38, 0.92), (0.76, 0.70, 1.00), (0.14, 0.10, 0.38)),
        "iris_bluegrey": ((0.36, 0.64, 0.76), (0.74, 0.92, 0.96), (0.10, 0.20, 0.26)),
    }

    for name, (mid_c, hi_c, rim_c) in palettes.items():
        mc = np.array(mid_c, dtype=np.float32)
        hc = np.array(hi_c, dtype=np.float32)
        rc = np.array(rim_c, dtype=np.float32)
        col = mc[None, None, :] * (0.30 + 0.82 * fib[..., None])
        col += (hc - mc)[None, None, :] * (0.46 * np.power(fib, 1.4) + 0.30 * inner_glow * fib)[..., None]
        col = col * (1.0 - 0.70 * limbal[..., None]) + rc[None, None, :] * (0.70 * limbal[..., None])
        col *= (outer_fade * upper_ao)[..., None]
        col = np.clip(col, 0.0, 1.0)
        col[is_pupil] = np.array([0.006, 0.007, 0.010], dtype=np.float32)

        out = np.concatenate([col, np.ones((*col.shape[:2], 1), dtype=np.float32)], axis=-1)
        im_out = bpy.data.images.new(name, width=w, height=h, alpha=False)
        im_out.colorspace_settings.name = "sRGB"
        im_out.pixels.foreach_set(np.ascontiguousarray(out, dtype=np.float32).ravel())
        im_out.filepath_raw = os.path.join(TEX_DIR, f"{name}.png")
        im_out.file_format = "PNG"
        im_out.save()
        bpy.data.images.remove(im_out)
    print("Generated 5 depth-shaded crystalline irises.", flush=True)


make_irises_v3()


# ------------------------------------------------------------------
# 3. Open Straightened Adaptive High-Detail Cat Base & Build:
#    (A) High-Detail Photo-Grain 1024x1024 Breed Coats (ZERO stripes,
#        REAL sub-pixel hair texture + whisker dots + pebbled wet nose!)
#    (B) 3D Groomed Alpha-Card Fur Geometry (ear furnishings, lynx tips,
#        cheek ruffs, chest mane & bottle-brush tail plume!)
# ------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "cat_v3_straight_base.blend"))
with open(os.path.join(OUT_DIR, "v3_landmarks.json")) as f:
    LM = json.load(f)

cat_obj = bpy.data.objects["Cat_Body"]
eye_l = mathutils.Vector(LM["eye_L"])
eye_r = mathutils.Vector(LM["eye_R"])
eye_mid = mathutils.Vector(LM["eye_mid"])
nose = mathutils.Vector(LM["nose_tip"])
ear_l_base = mathutils.Vector(LM["ear_L_base"])
ear_l_tip = mathutils.Vector(LM["ear_L_tip"])
ear_r_base = mathutils.Vector(LM["ear_R_base"])
ear_r_tip = mathutils.Vector(LM["ear_R_tip"])

# Extract ONLY ultra-fine 1-pixel individual hair grain (radius=1!) from 4K photo tabby
# -> Zero tabby forehead stripes! Pure fine sub-millimeter silky hair texture!
def load_px(path, size=(1024, 1024)):
    im = bpy.data.images.load(path)
    if tuple(im.size) != size:
        im.scale(size[0], size[1])
    w, h = im.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(buf)
    bpy.data.images.remove(im)
    return buf.reshape((h, w, 4))


def box_blur_2d(img, r=1):
    p2 = np.pad(img, ((r + 1, r), (r + 1, r)), mode="edge")
    c = np.cumsum(np.cumsum(p2, axis=0), axis=1)
    s = c[2 * r + 1 :, 2 * r + 1 :] - c[: -2 * r - 1, 2 * r + 1 :] - c[2 * r + 1 :, : -2 * r - 1] + c[: -2 * r - 1, : -2 * r - 1]
    return s / float((2 * r + 1) ** 2)


ref_tabby = load_px(os.path.join(CAND_A, "tex/albedo_orange_tabby_4k.png"), (1024, 1024))
ref_lum = 0.299 * ref_tabby[..., 0] + 0.587 * ref_tabby[..., 1] + 0.114 * ref_tabby[..., 2]
# Radius=1 micro-detail ONLY: captures individual hair sheen, rejects wide tabby stripes!
micro_hp = np.clip(ref_lum / np.maximum(box_blur_2d(ref_lum, r=1), 0.08), 0.86, 1.14)
micro_grain = 1.0 + (micro_hp - 1.0) * 0.65

orange_tabby = load_px(os.path.join(HERO_DIR, "textures/cat_albedo_1k.jpg"), (1024, 1024))

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 1
scene.render.bake.margin = 14
bpy.ops.object.select_all(action="DESELECT")
cat_obj.select_set(True)
bpy.context.view_layer.objects.active = cat_obj


def bake_coat_v3(coat_id, mode, c_light, c_mid, c_dark, c_nose=(0.82, 0.42, 0.44), c_ear=(0.84, 0.58, 0.56), tabby_tint=None):
    if mode == "tabby_direct":
        arr = orange_tabby[..., :3].copy()
        if tabby_tint is not None:
            sat = np.max(arr, axis=-1) - np.min(arr, axis=-1)
            is_color = np.clip((sat - 0.10) / 0.22, 0.0, 1.0)[..., None]
            tinted = np.clip(arr * np.array(tabby_tint, dtype=np.float32) + np.array([0.04, 0.035, 0.02], dtype=np.float32), 0.0, 1.0)
            arr = arr * (1.0 - is_color) + tinted * is_color
        out = np.concatenate([np.clip(arr, 0.0, 1.0), np.ones_like(arr[..., :1])], axis=-1)
        im_out = bpy.data.images.new(coat_id, width=1024, height=1024, alpha=False)
        im_out.colorspace_settings.name = "sRGB"
        im_out.pixels.foreach_set(np.ascontiguousarray(out, dtype=np.float32).ravel())
        im_out.filepath_raw = os.path.join(TEX_DIR, f"{coat_id}.png")
        im_out.file_format = "PNG"
        im_out.save()
        bpy.data.images.remove(im_out)
        print("Saved tabby coat:", coat_id, flush=True)
        return

    mat = bpy.data.materials.new(f"BakeV3_{coat_id}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    emit_n = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(emit_n.outputs["Emission"], out_n.inputs["Surface"])

    b_img = bpy.data.images.new(f"tmp_{coat_id}", width=1024, height=1024, alpha=False)
    b_img.colorspace_settings.name = "sRGB"
    b_tex = nt.nodes.new("ShaderNodeTexImage")
    b_tex.image = b_img
    nt.nodes.active = b_tex

    geom = nt.nodes.new("ShaderNodeNewGeometry")

    def vmath(op, a=None, b=None, a_val=None, b_val=None):
        n = nt.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        if a is not None:
            nt.links.new(a, n.inputs[0])
        elif a_val is not None:
            n.inputs[0].default_value = a_val
        if b is not None:
            nt.links.new(b, n.inputs[1])
        elif b_val is not None:
            n.inputs[1].default_value = b_val
        return n

    def smath(op, a=None, b=None, a_val=None, b_val=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        if a is not None:
            nt.links.new(a, n.inputs[0])
        elif a_val is not None:
            n.inputs[0].default_value = a_val
        if b is not None:
            nt.links.new(b, n.inputs[1])
        elif b_val is not None:
            n.inputs[1].default_value = b_val
        return n

    def mapr(val, fmin, fmax, tmin=0.0, tmax=1.0):
        n = nt.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        n.clamp = True
        nt.links.new(val, n.inputs["Value"])
        n.inputs["From Min"].default_value = fmin
        n.inputs["From Max"].default_value = fmax
        n.inputs["To Min"].default_value = tmin
        n.inputs["To Max"].default_value = tmax
        return n

    def mix_col(fac, ca, cb):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.clamp_factor = True
        nt.links.new(fac, n.inputs["Factor"])
        if isinstance(ca, tuple):
            n.inputs[6].default_value = (*ca, 1.0)
        else:
            nt.links.new(ca, n.inputs[6])
        if isinstance(cb, tuple):
            n.inputs[7].default_value = (*cb, 1.0)
        else:
            nt.links.new(cb, n.inputs[7])
        return n.outputs[2]

    # Anisotropic fur-strand feathering along hair growth flow (silky fine hair overlap, zero chunky edges!)
    mask_coord = vmath("MULTIPLY", geom.outputs["Position"], b_val=(1.9, 0.55, 1.4)).outputs["Vector"]
    nf_mask = nt.nodes.new("ShaderNodeTexNoise")
    nf_mask.inputs["Scale"].default_value = 145.0
    nf_mask.inputs["Detail"].default_value = 7.0
    nf_mask.inputs["Roughness"].default_value = 0.56
    nt.links.new(mask_coord, nf_mask.inputs["Vector"])

    # High-frequency directional combed fur streaks (visible tactile individual coat hairs!)
    fur_coord = vmath("MULTIPLY", geom.outputs["Position"], b_val=(1.4, 0.24, 0.78)).outputs["Vector"]
    nf_hair = nt.nodes.new("ShaderNodeTexNoise")
    nf_hair.inputs["Scale"].default_value = 380.0
    nf_hair.inputs["Detail"].default_value = 11.0
    nf_hair.inputs["Roughness"].default_value = 0.68
    nt.links.new(fur_coord, nf_hair.inputs["Vector"])

    # Secondary radial facial hair strokes radiating cleanly from nose bridge!
    rel_nose = vmath("SUBTRACT", geom.outputs["Position"], b_val=tuple(nose)).outputs["Vector"]
    radial_dir = vmath("NORMALIZE", rel_nose).outputs["Vector"]
    nf_face_hair = nt.nodes.new("ShaderNodeTexNoise")
    nf_face_hair.inputs["Scale"].default_value = 62.0
    nf_face_hair.inputs["Detail"].default_value = 9.0
    nf_face_hair.inputs["Roughness"].default_value = 0.65
    nt.links.new(radial_dir, nf_face_hair.inputs["Vector"])

    n_off = vmath("SUBTRACT", nf_mask.outputs["Color"], b_val=(0.5, 0.5, 0.5))
    n_sc = vmath("SCALE", n_off.outputs["Vector"])
    n_sc.inputs["Scale"].default_value = 0.0085
    pf = vmath("ADD", geom.outputs["Position"], n_sc.outputs["Vector"]).outputs["Vector"]
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pf, sp.inputs["Vector"])
    px, py, pz = sp.outputs["X"], sp.outputs["Y"], sp.outputs["Z"]

    # Straightened canonical head coordinates: +X=left, -Y=forward, +Z=up, X=0=exact centerline!
    rel = vmath("SUBTRACT", pf, b_val=tuple(eye_mid)).outputs["Vector"]
    sp_r = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(rel, sp_r.inputs["Vector"])
    hx, hy_neg, hz = sp_r.outputs["X"], sp_r.outputs["Y"], sp_r.outputs["Z"]
    hy = smath("MULTIPLY", hy_neg, b_val=-1.0).outputs["Value"]  # +hy = forward!
    abs_hx = smath("ABSOLUTE", hx).outputs["Value"]

    rel_ex = vmath("SUBTRACT", geom.outputs["Position"], b_val=tuple(eye_mid)).outputs["Vector"]
    sp_ex = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(rel_ex, sp_ex.inputs["Vector"])
    hx_ex, hy_ex_neg, hz_ex = sp_ex.outputs["X"], sp_ex.outputs["Y"], sp_ex.outputs["Z"]
    hy_ex = smath("MULTIPLY", hy_ex_neg, b_val=-1.0).outputs["Value"]
    abs_hx_ex = smath("ABSOLUTE", hx_ex).outputs["Value"]

    d_nose = vmath("DISTANCE", geom.outputs["Position"], b_val=tuple(nose)).outputs["Value"]
    d_head = vmath("DISTANCE", pf, b_val=tuple(eye_mid)).outputs["Value"]

    # Symmetric inverted-V bicolor mask (cleanly centered on X=0 with soft feathered hair edge!)
    head_zone = smath(
        "MULTIPLY",
        mapr(d_head, 0.112, 0.068).outputs["Result"],
        mapr(hz, -0.018, 0.018).outputs["Result"],
        clamp=True,
    ).outputs["Value"]
    v_drop = smath("MAXIMUM", smath("SUBTRACT", a_val=0.022, b=hz).outputs["Value"], b_val=0.0).outputs["Value"]
    v_w = smath("ADD", smath("MULTIPLY", v_drop, b_val=1.28).outputs["Value"], b_val=0.006).outputs["Value"]
    out_v = mapr(smath("SUBTRACT", abs_hx, v_w).outputs["Value"], -0.008, 0.014).outputs["Result"]
    above_v = mapr(hz, 0.018, 0.032).outputs["Result"]
    back_h = mapr(hy, 0.008, -0.024).outputs["Result"]
    bicolor_face = smath(
        "MULTIPLY",
        head_zone,
        smath("MAXIMUM", out_v, smath("MAXIMUM", above_v, back_h).outputs["Value"], clamp=True).outputs["Value"],
        clamp=True,
    ).outputs["Value"]

    saddle_y = smath("MULTIPLY", mapr(py, -0.095, -0.015).outputs["Result"], mapr(py, 0.22, 0.12).outputs["Result"]).outputs["Value"]
    saddle_m = smath("MULTIPLY", saddle_y, mapr(pz, 0.155, 0.255).outputs["Result"], clamp=True).outputs["Value"]
    tail_m = smath("MULTIPLY", mapr(py, 0.125, 0.172).outputs["Result"], mapr(pz, 0.245, 0.300).outputs["Result"], clamp=True).outputs["Value"]

    # Rich warm-ivory vs soft-shadow combed hair variation (NEVER flat white chalk!)
    c_light_lo = tuple(max(0.0, c * 0.87) for c in c_light)
    c_light_hi = tuple(min(1.0, c * 1.04) for c in c_light)
    coat = mix_col(nf_hair.outputs["Fac"], c_light_lo, c_light_hi)

    # Symmetrical soft pink inner-ear skin blush (anchored to exact straightened ear landmarks!)
    ear_z_lo = min(ear_l_base.z, ear_r_base.z)
    ear_z_hi = max(ear_l_tip.z, ear_r_tip.z)
    ear_z_mid = 0.5 * (ear_z_lo + ear_z_hi)
    ear_y_back = eye_mid.y + 0.095
    ear_mid_x = 0.5 * (abs(ear_l_base.x) + abs(ear_r_base.x))
    ear_mid_d = smath("ABSOLUTE", smath("SUBTRACT", abs_hx_ex, b_val=ear_mid_x).outputs["Value"]).outputs["Value"]
    in_ear = smath(
        "MULTIPLY",
        smath("MULTIPLY", mapr(pz, ear_z_lo - 0.004, ear_z_mid - 0.004).outputs["Result"], mapr(pz, ear_z_hi - 0.002, ear_z_mid + 0.004).outputs["Result"]).outputs["Value"],
        smath("MULTIPLY", mapr(hy_ex, -0.022, 0.004).outputs["Result"], mapr(ear_mid_d, 0.018, 0.004).outputs["Result"]).outputs["Value"],
        clamp=True,
    ).outputs["Value"]

    if mode == "bicolor_saddle":
        coat = mix_col(saddle_m, coat, c_mid)
        coat = mix_col(tail_m, coat, c_dark)
        coat = mix_col(bicolor_face, coat, c_dark)
        ear_tint = tuple(c_light[i] * 0.48 + c_ear[i] * 0.52 for i in range(3))
        coat = mix_col(in_ear, coat, ear_tint)
    elif mode == "white_grey_tail":
        coat = mix_col(tail_m, coat, c_dark)
        ear_tip = smath("MULTIPLY", mapr(pz, ear_z_mid, ear_z_hi).outputs["Result"], mapr(py, ear_y_back, eye_mid.y).outputs["Result"], clamp=True).outputs["Value"]
        coat = mix_col(ear_tip, coat, c_mid)
        coat = mix_col(smath("MULTIPLY", in_ear, b_val=0.72).outputs["Value"], coat, c_ear)
    elif mode == "chinchilla":
        coat = mix_col(smath("MULTIPLY", saddle_m, b_val=0.52).outputs["Value"], coat, c_mid)
        coat = mix_col(smath("MULTIPLY", tail_m, b_val=0.80).outputs["Value"], coat, c_mid)
        ear_tip = smath("MULTIPLY", mapr(pz, ear_z_mid - 0.004, ear_z_hi).outputs["Result"], mapr(py, ear_y_back, eye_mid.y).outputs["Result"], clamp=True).outputs["Value"]
        coat = mix_col(ear_tip, coat, c_dark)
        coat = mix_col(smath("MULTIPLY", in_ear, b_val=0.60).outputs["Value"], coat, c_ear)
    elif mode == "colorpoint":
        coat = mix_col(smath("MULTIPLY", saddle_m, b_val=0.38).outputs["Value"], coat, c_mid)
        coat = mix_col(tail_m, coat, c_dark)
        full_mask = mapr(d_head, 0.072, 0.036).outputs["Result"]
        ear_m = smath("MULTIPLY", mapr(pz, ear_z_lo - 0.008, ear_z_mid + 0.006).outputs["Result"], mapr(py, ear_y_back, eye_mid.y).outputs["Result"], clamp=True).outputs["Value"]
        paw_m = mapr(pz, 0.072, 0.022).outputs["Result"]
        pt_m = smath("MAXIMUM", smath("MAXIMUM", full_mask, ear_m).outputs["Value"], paw_m, clamp=True).outputs["Value"]
        coat = mix_col(pt_m, coat, c_dark)

    # Blend radial facial hair sheen + body combed hair variation (±10% crisp natural hair texture!)
    face_w = mapr(d_head, 0.11, 0.06).outputs["Result"]
    comb_fac = nt.nodes.new("ShaderNodeMix")
    comb_fac.data_type = "FLOAT"
    nt.links.new(face_w, comb_fac.inputs["Factor"])
    nt.links.new(nf_hair.outputs["Fac"], comb_fac.inputs[2])
    nt.links.new(nf_face_hair.outputs["Fac"], comb_fac.inputs[3])

    hair_mul = mapr(comb_fac.outputs[0], 0.0, 1.0, 0.87, 1.08).outputs["Result"]
    hair_v = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(hair_mul, hair_v.inputs["X"])
    nt.links.new(hair_mul, hair_v.inputs["Y"])
    nt.links.new(hair_mul, hair_v.inputs["Z"])
    coat_m = nt.nodes.new("ShaderNodeMix")
    coat_m.data_type = "RGBA"
    coat_m.blend_type = "MULTIPLY"
    coat_m.inputs["Factor"].default_value = 1.0
    nt.links.new(coat, coat_m.inputs[6])
    nt.links.new(hair_v.outputs["Vector"], coat_m.inputs[7])
    coat = coat_m.outputs[2]

    # Subtle realistic feline whisker-pad follicle dots (warm faint stippling on both muzzle pads!)
    wpad_mask = smath(
        "MULTIPLY",
        smath("MULTIPLY", mapr(abs_hx_ex, 0.009, 0.015).outputs["Result"], mapr(abs_hx_ex, 0.032, 0.024).outputs["Result"]).outputs["Value"],
        smath("MULTIPLY", mapr(hz_ex, -0.036, -0.028).outputs["Result"], mapr(hz_ex, -0.015, -0.021).outputs["Result"]).outputs["Value"],
        clamp=True,
    ).outputs["Value"]
    nf_dots = nt.nodes.new("ShaderNodeTexVoronoi")
    nf_dots.inputs["Scale"].default_value = 340.0
    nt.links.new(geom.outputs["Position"], nf_dots.inputs["Vector"])
    dot_m = smath("MULTIPLY", wpad_mask, mapr(nf_dots.outputs["Distance"], 0.28, 0.10).outputs["Result"], clamp=True).outputs["Value"]
    coat = mix_col(smath("MULTIPLY", dot_m, b_val=0.20).outputs["Value"], coat, (0.30, 0.24, 0.22))

    # Soft recessed socket shadow + delicate natural feline waterline (NEVER harsh thick black cartoon rings!)
    d_el = vmath("DISTANCE", geom.outputs["Position"], b_val=tuple(eye_l)).outputs["Value"]
    d_er = vmath("DISTANCE", geom.outputs["Position"], b_val=tuple(eye_r)).outputs["Value"]
    d_eye_min = smath("MINIMUM", d_el, d_er).outputs["Value"]
    eye_ao = mapr(d_eye_min, 0.0185, 0.0132).outputs["Result"]
    coat = mix_col(smath("MULTIPLY", eye_ao, b_val=0.45).outputs["Value"], coat, (0.14, 0.10, 0.09))
    eyeliner = mapr(d_eye_min, 0.0142, 0.0120).outputs["Result"]
    coat = mix_col(eyeliner, coat, (0.028, 0.018, 0.015))

    # Crisp philtrum & ω mouth smile shadow beneath nose
    lip_pt = nose - mathutils.Vector((0.0, -0.0055, 0.0145))
    d_lip = vmath("DISTANCE", geom.outputs["Position"], b_val=tuple(lip_pt)).outputs["Value"]
    lip_m = smath(
        "MULTIPLY",
        mapr(d_lip, 0.011, 0.0035).outputs["Result"],
        mapr(abs_hx_ex, 0.015, 0.0015).outputs["Result"],
        clamp=True,
    ).outputs["Value"]
    coat = mix_col(smath("MULTIPLY", lip_m, b_val=0.52).outputs["Value"], coat, (0.11, 0.065, 0.06))

    # Softly blended wet nose leather + dark sculpted nostril slits!
    nose_halo = mapr(d_nose, 0.0135, 0.0095).outputs["Result"]
    nose_core = mapr(d_nose, 0.0098, 0.0060).outputs["Result"]
    c_nose_soft = tuple(c * 0.72 + 0.16 for c in c_nose)
    coat = mix_col(smath("MULTIPLY", nose_halo, b_val=0.45).outputs["Value"], coat, c_nose_soft)
    coat = mix_col(nose_core, coat, c_nose)

    n_l = nose + mathutils.Vector(( 0.0038, 0.0012, -0.0012))
    n_r = nose + mathutils.Vector((-0.0038, 0.0012, -0.0012))
    d_nl = vmath("DISTANCE", geom.outputs["Position"], b_val=tuple(n_l)).outputs["Value"]
    d_nr = vmath("DISTANCE", geom.outputs["Position"], b_val=tuple(n_r)).outputs["Value"]
    nostril_m = mapr(smath("MINIMUM", d_nl, d_nr).outputs["Value"], 0.0026, 0.0013).outputs["Result"]
    coat = mix_col(nostril_m, coat, (0.07, 0.025, 0.025))

    nt.links.new(coat, emit_n.inputs["Color"])
    cat_obj.data.materials.clear()
    cat_obj.data.materials.append(mat)
    bpy.ops.object.bake(type="EMIT")

    raw = np.empty(1024 * 1024 * 4, dtype=np.float32)
    b_img.pixels.foreach_get(raw)
    arr = raw.reshape((1024, 1024, 4))[..., :3]
    # Multiply ONLY ultra-fine r=1 hair micro-grain (ZERO stripes, crisp photo hair texture!)
    arr = np.clip(arr * micro_grain[..., None], 0.0, 1.0)
    out = np.concatenate([arr, np.ones_like(arr[..., :1])], axis=-1)
    im_fin = bpy.data.images.new(coat_id, width=1024, height=1024, alpha=False)
    im_fin.colorspace_settings.name = "sRGB"
    im_fin.pixels.foreach_set(np.ascontiguousarray(out, dtype=np.float32).ravel())
    im_fin.filepath_raw = os.path.join(TEX_DIR, f"{coat_id}.png")
    im_fin.file_format = "PNG"
    im_fin.save()
    bpy.data.images.remove(im_fin)
    bpy.data.images.remove(b_img)
    print("Baked high-detail v3 coat:", coat_id, flush=True)


BREEDS = [
    ("01_ragdoll",           "bicolor_saddle",  (0.88,0.83,0.77), (0.34,0.23,0.16), (0.044,0.024,0.015), (0.82,0.40,0.42), (0.84,0.58,0.56), None),
    ("02_bsh_blue_white",    "bicolor_saddle",  (0.90,0.89,0.87), (0.17,0.21,0.27), (0.10,0.13,0.19),    (0.36,0.28,0.32), (0.72,0.58,0.58), None),
    ("03_blh_cream_white",   "bicolor_saddle",  (0.92,0.88,0.82), (0.78,0.58,0.34), (0.66,0.46,0.24),    (0.84,0.42,0.42), (0.86,0.64,0.56), None),
    ("04_ginger_tabby",      "tabby_direct",    None, None, None, None, None, None),
    ("05_persian_oddeye",    "white_grey_tail", (0.93,0.92,0.90), (0.32,0.33,0.36), (0.16,0.17,0.20),    (0.84,0.44,0.46), (0.88,0.62,0.62), None),
    ("06_golden_tabby",      "tabby_direct",    None, None, None, None, None, (0.86, 0.80, 0.60)),
    ("07_tuxedo_longhair",   "bicolor_saddle",  (0.91,0.90,0.88), (0.036,0.036,0.044),(0.018,0.018,0.022),(0.78,0.38,0.40),(0.80,0.58,0.58), None),
    ("08_silver_chinchilla", "chinchilla",      (0.91,0.91,0.93), (0.42,0.44,0.50), (0.22,0.24,0.29),    (0.76,0.38,0.40), (0.84,0.62,0.62), None),
    ("09_seal_himalayan",    "colorpoint",      (0.82,0.74,0.62), (0.42,0.31,0.22), (0.036,0.020,0.013), (0.045,0.028,0.022),(0.36,0.24,0.18), None),
]

for args in BREEDS:
    bake_coat_v3(*args)


# ------------------------------------------------------------------
# 4. Build Real 3D Groomed Fur-Card Tufts (Cat_FurCards)!
#    Inner ear furnishings, lynx tips, cheek mutton-chops, chest mane,
#    and bottle-brush tail plume — with TWO UV layers:
#      - UVMap      : samples fur_card_sheet.png alpha & silky strands
#      - UVMap_Coat : samples exact Cat_Body coat color at each root!
# ------------------------------------------------------------------
print("Building 3D groomed fur cards (ear tufts, cheeks, chest mane, tail plume)...", flush=True)
bm_body = bmesh.new()
bm_body.from_mesh(cat_obj.data)
bm_body.verts.ensure_lookup_table()
bm_body.faces.ensure_lookup_table()
bvh = BVHTree.FromBMesh(bm_body)
body_uv_layer = bm_body.loops.layers.uv.active


def sample_surface_point(query_pt):
    """Snap any seed point cleanly onto Cat_Body skin & return (pos, normal, coat_uv)."""
    loc, nrm, face_idx, _dist = bvh.find_nearest(query_pt)
    if loc is None:
        return query_pt, mathutils.Vector((0.0, -1.0, 0.0)), (0.5, 0.5)
    f = bm_body.faces[face_idx]
    # Average UV of closest face (clean continuous coat color!)
    uv_acc = mathutils.Vector((0.0, 0.0))
    for l in f.loops:
        uv_acc += l[body_uv_layer].uv
    uv_c = uv_acc / max(len(f.loops), 1)
    return loc.copy(), nrm.normalized(), (float(uv_c.x), float(uv_c.y))


rng = np.random.default_rng(777)
bm_fc = bmesh.new()
uv_card = bm_fc.loops.layers.uv.new("UVMap")
uv_coat = bm_fc.loops.layers.uv.new("UVMap_Coat")
zone_attr = bm_fc.verts.layers.float_vector.new("_CARDZONE")  # x=ear_tuft, y=cheek_ruff, z=mane_tail
skin_nrms = []


def add_curved_fur_card(root, nrm, flow_dir, length, width, arch, coat_uv, zone_vec, lift_tip=0.0012):
    """Adds a sleek tangential 3-segment silky fur wisp with smooth skin-transferred normals."""
    col = int(rng.integers(0, 4))
    u0 = col * 0.25 + 0.012
    u1 = (col + 1) * 0.25 - 0.012

    # Keep flow strongly tangential to skin so fur combs naturally along body contours (NEVER spiky pinecones!)
    f_tang = flow_dir - nrm * (flow_dir.dot(nrm) * 0.72)
    fdir = (f_tang if f_tang.length > 1e-4 else flow_dir).normalized()
    side = fdir.cross(nrm)
    if side.length < 1e-4:
        side = fdir.cross(mathutils.Vector((0.0, 0.0, 1.0)))
    side.normalize()
    up_n = side.cross(fdir).normalized()
    if up_n.dot(nrm) < 0:
        up_n = -up_n
    roll = float(rng.uniform(-0.26, 0.26))
    side_r = (side * math.cos(roll) + up_n * math.sin(roll)).normalized()

    p_start = root - nrm * 0.0012  # planted flush inside skin
    rows = []
    n_seg = 3
    for s in range(n_seg + 1):
        v = s / float(n_seg)
        lift = arch * math.sin(v * math.pi * 0.75) + lift_tip * v
        center = p_start + fdir * (v * length) + nrm * lift
        hw = 0.5 * width * (1.0 - 0.36 * v)
        v_l = bm_fc.verts.new(center - side_r * hw - up_n * (0.08 * hw))
        v_m = bm_fc.verts.new(center)
        v_r = bm_fc.verts.new(center + side_r * hw - up_n * (0.08 * hw))
        for vv in (v_l, v_m, v_r):
            vv[zone_attr] = zone_vec
            # Transfer smooth outward skin normal (blended gently with up) so overlapping cards NEVER shade as dark scales!
            sn = (nrm * 0.85 + mathutils.Vector((0.0, 0.0, 0.15))).normalized()
            skin_nrms.append(tuple(sn))
        rows.append((v_l, v_m, v_r, v))

    um = 0.5 * (u0 + u1)
    for s in range(n_seg):
        a0, a1, a2, va = rows[s]
        b0, b1, b2, vb = rows[s + 1]
        for quad, uvs in [
            ((a0, a1, b1, b0), [(u0, va), (um, va), (um, vb), (u0, vb)]),
            ((a1, a2, b2, b1), [(um, va), (u1, va), (u1, vb), (um, vb)]),
        ]:
            try:
                f = bm_fc.faces.new(quad)
                for l, uv_p in zip(f.loops, uvs):
                    l[uv_card].uv = uv_p
                    l[uv_coat].uv = coat_uv
            except ValueError:
                pass


# 1) DELICATE INNER EAR FURNISHINGS (soft feathery wisps inside ear concha, zero wild spikes!)
for side, eb, et in [(1.0, ear_l_base, ear_l_tip), (-1.0, ear_r_base, ear_r_tip)]:
    ear_up = (et - eb).normalized()
    ear_len = max((et - eb).length, 0.03)
    for i in range(42):
        h_frac = float(rng.uniform(0.06, 0.66))
        lat = float(rng.uniform(-0.009, 0.006)) * side
        seed = eb + ear_up * (h_frac * ear_len) + mathutils.Vector((lat, -0.011, 0.0))
        loc, nrm, cuv = sample_surface_point(seed)
        flow = (mathutils.Vector((side * 0.42, -0.78, 0.44)) + ear_up * 0.22).normalized()
        add_curved_fur_card(loc, nrm, flow, length=float(rng.uniform(0.010, 0.017)), width=float(rng.uniform(0.006, 0.010)), arch=0.0018, coat_uv=cuv, zone_vec=(1.0, 0.0, 0.0), lift_tip=0.0010)
    # Subtle tiny ear-tip lynx wisps (delicate 6-10 mm, never devil-horn spikes!)
    for i in range(10):
        h_frac = float(rng.uniform(0.74, 0.96))
        seed = eb + ear_up * (h_frac * ear_len) + mathutils.Vector((side * 0.004, -0.001, 0.0))
        loc, nrm, cuv = sample_surface_point(seed)
        flow = (ear_up * 0.90 + mathutils.Vector((side * 0.18, -0.08, 0.35))).normalized()
        add_curved_fur_card(loc, nrm, flow, length=float(rng.uniform(0.006, 0.011)), width=float(rng.uniform(0.004, 0.007)), arch=0.0010, coat_uv=cuv, zone_vec=(1.0, 0.0, 0.0), lift_tip=0.0005)

# 2) SLEEK LAYERED CHEEK & JAWLINE FLUFF (soft feathery framing strictly on outer cheeks, zero lip/chin dots!)
for side in (-1.0, 1.0):
    for i in range(110):
        ang = float(rng.uniform(-0.65, 0.55))
        depth = float(rng.uniform(-0.010, 0.042))
        cx = side * (0.048 + 0.014 * math.cos(ang))
        cy = eye_mid.y + depth
        cz = eye_mid.z - 0.008 + 0.030 * math.sin(ang)
        seed = mathutils.Vector((cx, cy, cz))
        loc, nrm, cuv = sample_surface_point(seed)
        if (
            (loc - eye_l).length < 0.030
            or (loc - eye_r).length < 0.030
            or (loc - nose).length < 0.046
            or abs(loc.x) < 0.038
            or loc.z < nose.z - 0.016
        ):
            continue
        flow = mathutils.Vector((side * 0.58, 0.72, -0.34 + 0.14 * math.sin(ang))).normalized()
        add_curved_fur_card(loc, nrm, flow, length=float(rng.uniform(0.014, 0.023)), width=float(rng.uniform(0.009, 0.014)), arch=0.0020, coat_uv=cuv, zone_vec=(0.0, 1.0, 0.0), lift_tip=0.0014)

# 3) SILKY CASCADING CHEST MANE & NECK BIB (smooth Gaussian length taper + silhouette zone so ZERO boxy collar edge!)
for i in range(125):
    u_z = float(rng.uniform(-1.0, 1.0))
    taper = math.exp(-2.2 * u_z * u_z)
    cx = float(rng.uniform(-0.068, 0.068))
    cz = 0.232 + u_z * 0.072
    seed = mathutils.Vector((cx, eye_mid.y + 0.055, cz))
    loc, nrm, cuv = sample_surface_point(seed)
    if loc.y > -0.052 or loc.z > nose.z - 0.022:
        continue
    flow = mathutils.Vector((cx * 1.5, -0.16, -0.96)).normalized()
    c_len = float(rng.uniform(0.015, 0.026)) * (0.45 + 0.55 * taper)
    c_wid = float(rng.uniform(0.010, 0.016)) * (0.55 + 0.45 * taper)
    add_curved_fur_card(loc, nrm, flow, length=c_len, width=c_wid, arch=0.0018, coat_uv=cuv, zone_vec=(0.0, 1.0, 0.0), lift_tip=0.0012)

# 4) FEATHERY PLUME TAIL WISPS (soft graceful plume sweeping along tail!)
tail_pts = [mathutils.Vector(p) for p in LM["tail_pts"]]
assert len(tail_pts) >= 2, "Expected dynamic tail_pts from v3_landmarks.json"
tail_y_min = tail_pts[0].y - 0.018
tail_z_min = tail_pts[0].z - 0.018
for i in range(195):
    u_t = float(rng.uniform(0.05, 0.98))
    seg_f = u_t * (len(tail_pts) - 1)
    si = min(len(tail_pts) - 2, int(seg_f))
    frac = seg_f - si
    t_center = tail_pts[si].lerp(tail_pts[si + 1], frac)
    t_dir = (tail_pts[si + 1] - tail_pts[si]).normalized()
    ref_v = mathutils.Vector((1.0, 0.0, 0.0)) if abs(t_dir.x) < 0.8 else mathutils.Vector((0.0, 0.0, 1.0))
    rad_a = t_dir.cross(ref_v).normalized()
    rad_b = t_dir.cross(rad_a).normalized()
    az = float(rng.uniform(0.0, 2.0 * math.pi))
    seed = t_center + (rad_a * math.cos(az) + rad_b * math.sin(az)) * 0.030
    loc, nrm, cuv = sample_surface_point(seed)
    if loc.y < tail_y_min or loc.z < tail_z_min:
        continue
    # Sweeping gracefully along tail & gently draping downward like silky longhair tail plume!
    flow = (t_dir * 0.78 + nrm * 0.35 + mathutils.Vector((0.0, 0.14, -0.26))).normalized()
    add_curved_fur_card(loc, nrm, flow, length=float(rng.uniform(0.020, 0.034)), width=float(rng.uniform(0.012, 0.019)), arch=0.0028, coat_uv=cuv, zone_vec=(0.0, 0.0, 1.0), lift_tip=0.0024)

bm_body.free()
me_fc = bpy.data.meshes.new("Cat_FurCards")
bm_fc.to_mesh(me_fc)
bm_fc.free()
for p in me_fc.polygons:
    p.use_smooth = True
# Apply transferred smooth Cat_Body skin normals directly to Cat_FurCards (ZERO dark scale shading!)
assert len(skin_nrms) == len(me_fc.vertices)
me_fc.normals_split_custom_set_from_vertices(skin_nrms)
fc_obj = bpy.data.objects.new("Cat_FurCards", me_fc)
bpy.context.collection.objects.link(fc_obj)

print(f"Created sleek skin-normal-transferred Cat_FurCards: {len(me_fc.vertices)} verts, {len(me_fc.polygons)} polys!", flush=True)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "cat_v3_with_furcards.blend"))
print("SAVED cat_v3_with_furcards.blend", flush=True)
