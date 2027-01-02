import json
import math
import os
import shutil
import time
import bpy
import bmesh
import mathutils
from mathutils.bvhtree import BVHTree
import numpy as np

T0 = time.time()

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
BASE_SCRATCH = os.path.join(ART_DIR, "scratch/cat_3d_build")
V4_TEX_DIR = os.path.join(BASE_SCRATCH, "v4_living_cat/textures")
OUT_DIR = os.path.join(BASE_SCRATCH, "v5_4k_hero")
TEX_DIR = os.path.join(OUT_DIR, "textures")
DBG_DIR = os.path.join(OUT_DIR, "debug")
FRONT_REF = os.path.join(ART_DIR, "ragdoll_front_orthographic_4k_1798870566933.jpg")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(DBG_DIR, exist_ok=True)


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


def save_png(arr_hwc, filepath, colorspace="sRGB", alpha=False):
    h, w, c = arr_hwc.shape
    if c == 3:
        rgba = np.concatenate([np.clip(arr_hwc, 0.0, 1.0), np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    else:
        rgba = np.clip(arr_hwc, 0.0, 1.0)
    name = f"tmp_save_{os.path.basename(filepath)}_{int(time.time() * 1000) % 100000}"
    im = bpy.data.images.new(name, width=w, height=h, alpha=alpha, float_buffer=False)
    im.colorspace_settings.name = colorspace
    im.pixels.foreach_set(np.ascontiguousarray(rgba, dtype=np.float32).ravel())
    im.filepath_raw = filepath
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def load_png_raw(filepath, size=None):
    im = bpy.data.images.load(filepath)
    if size is not None and tuple(im.size) != size:
        im.scale(size[0], size[1])
    w, h = im.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(buf)
    bpy.data.images.remove(im)
    return buf.reshape((h, w, 4))


def box_blur_2d(img, r=1):
    p2 = np.pad(img, ((r + 1, r), (r + 1, r)), mode="edge")
    c = np.cumsum(np.cumsum(p2, axis=0), axis=1)
    s = (
        c[2 * r + 1 :, 2 * r + 1 :]
        - c[: -2 * r - 1, 2 * r + 1 :]
        - c[2 * r + 1 :, : -2 * r - 1]
        + c[: -2 * r - 1, : -2 * r - 1]
    )
    return s / float((2 * r + 1) ** 2)


def dilate_uv_map(img_hwc, valid_hw, iters=24):
    out = img_hwc.copy()
    mask = valid_hw.copy()
    h, w, _c = out.shape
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


def smooth_2d_noise(size, grid_n, seed):
    """Pure-NumPy smooth cubic-interpolated 2D value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    g = rng.random((grid_n + 1, grid_n + 1)).astype(np.float32)
    g[-1, :] = g[0, :]
    g[:, -1] = g[:, 0]
    coords = np.linspace(0.0, grid_n - 1e-4, size, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32)
    f = coords - i0
    f = f * f * (3.0 - 2.0 * f)
    i1 = i0 + 1
    row0 = g[i0[:, None], i0[None, :]] * (1.0 - f[None, :]) + g[i0[:, None], i1[None, :]] * f[None, :]
    row1 = g[i1[:, None], i0[None, :]] * (1.0 - f[None, :]) + g[i1[:, None], i1[None, :]] * f[None, :]
    return row0 * (1.0 - f[:, None]) + row1 * f[:, None]


# ==================================================================
# PART 1: TRUE 2048x2048 CYCLES HAIR-CURVE FUR CARD ATLAS (RGBA PNG)
#   4 columns (root at v=0 / bottom, feathered tips at v=1 / top):
#     Col 0: Silky layered Ragdoll cheek / flank lock
#     Col 1: Lush feathery long Ragdoll tail plume clump
#     Col 2: Gossamer wispy white inner-ear tufts
#     Col 3: Fluffy cascading snowy Ragdoll chest mane / ruff clump
#   Bright silky neutral cream-white RGB [0.82..0.99], ZERO dark smudgy roots!
# ==================================================================
def bake_cycles_fur_card_atlas_2k():
    t_a0 = time.time()
    ATLAS_RES = 2048
    print(f"[1/4] Rendering TRUE {ATLAS_RES}x{ATLAS_RES} Cycles CPU fur_card_atlas.png from high-count tapered 3D Hair Curves...", flush=True)
    atlas_scene = bpy.data.scenes.new("FurAtlasBakeScene2K")
    bpy.context.window.scene = atlas_scene
    atlas_scene.render.engine = "CYCLES"
    atlas_scene.cycles.device = "CPU"
    atlas_scene.cycles.samples = 16
    atlas_scene.cycles.max_bounces = 2
    atlas_scene.cycles.diffuse_bounces = 2
    atlas_scene.cycles.glossy_bounces = 1
    atlas_scene.cycles.transparent_max_bounces = 4
    atlas_scene.cycles.use_denoising = False
    atlas_scene.cycles.caustics_reflective = False
    atlas_scene.cycles.caustics_refractive = False
    atlas_scene.render.resolution_x = ATLAS_RES
    atlas_scene.render.resolution_y = ATLAS_RES
    atlas_scene.render.resolution_percentage = 100
    atlas_scene.render.film_transparent = True
    atlas_scene.render.image_settings.file_format = "PNG"
    atlas_scene.render.image_settings.color_mode = "RGBA"
    atlas_scene.render.image_settings.color_depth = "8"
    atlas_scene.view_settings.view_transform = "Standard"
    atlas_scene.view_settings.look = "None"
    atlas_scene.view_settings.exposure = 0.0

    # Balanced wrap ambient + directional raking softboxes for crisp 3D cylindrical strand relief!
    w = bpy.data.worlds.new("FurAtlasWorld2K")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.68, 0.68, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 0.78
    atlas_scene.world = w

    cam_d = bpy.data.cameras.new("AtlasOrthoCam2K")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 1.0
    cam_d.clip_start = 0.01
    cam_d.clip_end = 5.0
    cam_o = bpy.data.objects.new("AtlasOrthoCam2K", cam_d)
    atlas_scene.collection.objects.link(cam_o)
    cam_o.location = (0.5, 0.5, 1.0)
    cam_o.rotation_euler = (0.0, 0.0, 0.0)
    atlas_scene.camera = cam_o

    def add_area(name, loc, rot_deg, energy, size_x, size_y, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        atlas_scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    # Three-point studio lighting to sculpt crisp silky individual hair strands with real depth!
    add_area("AtlasKey", (0.20, 0.76, 0.82), (20.0, -24.0, 0.0), energy=22.0, size_x=0.70, size_y=0.70, color=(1.0, 0.995, 0.985))
    add_area("AtlasFill", (0.84, 0.24, 0.78), (-14.0, 22.0, 0.0), energy=10.0, size_x=0.95, size_y=0.95, color=(0.98, 0.99, 1.0))
    add_area("AtlasGrazing", (0.04, 0.50, 0.36), (0.0, -56.0, 0.0), energy=14.0, size_x=0.40, size_y=1.10, color=(1.0, 1.0, 1.0))

    mat_h = bpy.data.materials.new("Mat_CyclesFurCardStrands2K")
    mat_h.use_nodes = True
    nt = mat_h.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_info = nt.nodes.new("ShaderNodeHairInfo")

    # Gentle root-to-tip luminous curve (zero dark roots, silky luminous tips!)
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.00
    ramp_col.color_ramp.elements[0].color = (0.76, 0.76, 0.76, 1.0)
    el_m = ramp_col.color_ramp.elements.new(0.45)
    el_m.color = (0.91, 0.91, 0.91, 1.0)
    ramp_col.color_ramp.elements[1].position = 1.00
    ramp_col.color_ramp.elements[1].color = (1.00, 1.00, 1.00, 1.0)
    nt.links.new(n_info.outputs["Intercept"], ramp_col.inputs["Fac"])

    # Strong per-strand luminance separation so every individual hair fiber stands out crisply
    ramp_rnd = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rnd.color_ramp.elements[0].position = 0.0
    ramp_rnd.color_ramp.elements[0].color = (0.68, 0.68, 0.68, 1.0)
    ramp_rnd.color_ramp.elements[1].position = 1.0
    ramp_rnd.color_ramp.elements[1].color = (1.00, 1.00, 1.00, 1.0)
    nt.links.new(n_info.outputs["Random"], ramp_rnd.inputs["Fac"])

    mul_col = nt.nodes.new("ShaderNodeMix")
    mul_col.data_type = "RGBA"
    mul_col.blend_type = "MULTIPLY"
    mul_col.inputs["Factor"].default_value = 1.0
    nt.links.new(ramp_col.outputs["Color"], mul_col.inputs[6])
    nt.links.new(ramp_rnd.outputs["Color"], mul_col.inputs[7])

    nt.links.new(mul_col.outputs[2], n_bsdf.inputs["Base Color"])
    n_bsdf.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = 0.28
    if "Coat Roughness" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Roughness"].default_value = 0.20
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

    # Build 4 distinctly shaped, airy, wispy, ultra-fine Ragdoll hair-curve clump styles (~4,400 curves, 13 pts each!)
    # Calibrated for 2048px so hundreds of individual razor-sharp feathery strands separate with airy translucency
    # (ZERO solid opaque white petals/scales, ZERO thick polygon ribbons!)
    rng = np.random.default_rng(20270519)
    all_pts = []
    all_rads = []
    n_pts_c = 13
    ts = np.linspace(0.0, 1.0, n_pts_c, dtype=np.float32)

    # (col, n_strands, half_w, subclumps[(x_rel, len)], r_base, r_tip, wave_amp, fan_out, max_len, clump_pull, fly_frac, sweep_x)
    styles = [
        # Col 0: Silky layered Ragdoll cheek / flank lock (5 distinct wispy tapered sub-locks + gossamer flyaways!)
        (0, 1150, 0.104, [(-0.62, 0.66), (-0.30, 0.88), (0.02, 0.96), (0.32, 0.85), (0.62, 0.64)], 0.00105, 0.00024, 0.011, 0.12, 0.975, 0.78, 0.22, 0.008),
        # Col 1: Lush feathery long Ragdoll tail plume clump (wide airy plume -> 6 feathery breezy tips!)
        (1, 1350, 0.108, [(-0.70, 0.64), (-0.42, 0.84), (-0.14, 0.96), (0.14, 0.985), (0.42, 0.84), (0.70, 0.62)], 0.00102, 0.00024, 0.015, 0.24, 0.985, 0.68, 0.25, -0.007),
        # Col 2: Gossamer wispy white inner-ear tufts (genuinely delicate airy separated curving snowy wisps!)
        (2,  580, 0.098, [(-0.68, 0.70), (-0.24, 0.90), (0.22, 0.94), (0.66, 0.68)], 0.00084, 0.00019, 0.017, 0.44, 0.965, 0.36, 0.30, 0.015),
        # Col 3: Fluffy cascading snowy Ragdoll chest mane / ruff clump (plush wavy cascading 5-lock mane tuft!)
        (3, 1320, 0.108, [(-0.64, 0.70), (-0.32, 0.88), (0.00, 0.975), (0.32, 0.88), (0.64, 0.68)], 0.00106, 0.00024, 0.017, 0.18, 0.980, 0.70, 0.22, -0.006),
    ]

    for col, n_str, hw, subclumps, r_base, r_tip, wave_a, fan_out, max_l, clump_pull, fly_frac, sweep_x in styles:
        uc = col * 0.25 + 0.125
        u_min_c = col * 0.25 + 0.006
        u_max_c = (col + 1) * 0.25 - 0.006
        sc_centers = np.array([c[0] for c in subclumps], dtype=np.float32)
        sc_lens = np.array([c[1] for c in subclumps], dtype=np.float32)

        u_pop = rng.random(n_str)
        is_fly = u_pop < fly_frac
        is_under = (u_pop >= fly_frac) & (u_pop < fly_frac + (0.18 if col == 2 else 0.30))

        # Soft Gaussian lateral distribution so lateral edges naturally thin into gossamer individual hairs!
        r_off = np.clip(rng.normal(0.0, 0.46, size=n_str), -0.96, 0.96).astype(np.float32)
        sc_dist = np.abs(r_off[:, None] - sc_centers[None, :]) + rng.uniform(0.0, 0.16, size=(n_str, len(subclumps)))
        sc_idx = np.argmin(sc_dist, axis=1)

        y0 = (
            0.014
            + 0.125 * (rng.random(n_str) ** 1.45)
            + 0.070 * (np.abs(r_off) ** 1.30)
            + np.where(is_under, 0.018 * rng.random(n_str), 0.0)
        ).astype(np.float32)
        x0 = uc + r_off * hw * (0.78 + 0.22 * rng.random(n_str).astype(np.float32))
        z0 = rng.normal(0.0, 0.020, size=n_str).astype(np.float32)

        sc_spread = 0.94 if col == 2 else (0.86 if col == 1 else 0.80)
        target_sc_x = uc + sc_centers[sc_idx] * hw * sc_spread + rng.normal(0.0, 0.0036, size=n_str).astype(np.float32)

        pull = np.where(
            is_fly,
            clump_pull * rng.uniform(0.04, 0.22, size=n_str),
            np.where(is_under, clump_pull * rng.uniform(0.50, 0.82, size=n_str), clump_pull * rng.uniform(0.82, 1.12, size=n_str)),
        ).astype(np.float32)

        mid_fan = r_off * hw * fan_out * rng.uniform(0.45, 1.35, size=n_str).astype(np.float32)
        fly_drift = np.where(is_fly, np.sign(r_off + 1e-4) * rng.uniform(0.010, 0.030, size=n_str), 0.0).astype(np.float32)

        len_raw = sc_lens[sc_idx] * (1.0 - 0.10 * np.abs(r_off))
        len_mult = np.where(
            is_under,
            rng.uniform(0.36, 0.72, size=n_str),
            np.where(is_fly, rng.uniform(0.54, 1.04, size=n_str), rng.uniform(0.74, 1.03, size=n_str)),
        )
        len_s = np.clip(len_raw * len_mult, 0.28, max_l).astype(np.float32)

        sc_wave_ph = rng.uniform(0.0, 2.0 * math.pi, size=len(subclumps)).astype(np.float32)
        wave_freq = rng.uniform(1.05, 2.25, size=n_str).astype(np.float32) * math.pi
        wave_ph = sc_wave_ph[sc_idx] + rng.normal(0.0, 0.55, size=n_str).astype(np.float32)
        wave_s = wave_a * rng.uniform(0.35, 1.25, size=n_str).astype(np.float32) * np.where(is_fly, 1.65, 1.0)
        z_arch = rng.uniform(0.005, 0.032, size=n_str).astype(np.float32)

        r_jit = rng.uniform(0.76, 1.24, size=n_str).astype(np.float32) * np.where(
            is_fly, 0.62, np.where(is_under, 0.85, 1.02)
        )

        pts = np.empty((n_str, n_pts_c, 3), dtype=np.float32)
        rads = np.empty((n_str, n_pts_c), dtype=np.float32)
        for ti, t in enumerate(ts):
            tf = float(t)
            pull_t = (tf ** 1.28) * pull
            xt = x0 * (1.0 - pull_t) + target_sc_x * pull_t
            xt += mid_fan * math.sin(tf * math.pi * 0.90)
            xt += fly_drift * (tf ** 1.22)
            xt += sweep_x * (tf ** 1.5) * math.sin(tf * math.pi * 0.75)
            xt += wave_s * (tf ** 1.15) * np.sin(wave_freq * tf + wave_ph)
            xt = np.clip(xt, u_min_c, u_max_c)
            yt = y0 + (len_s - y0) * tf
            zt = z0 + z_arch * math.sin(tf * math.pi * 0.85)
            pts[:, ti, 0] = xt
            pts[:, ti, 1] = yt
            pts[:, ti, 2] = zt
            root_env = min(1.0, 0.56 + 0.44 * (tf / 0.14))
            tip_env = (1.0 - tf) ** 0.94
            rads[:, ti] = r_jit * root_env * (r_base * tip_env + r_tip * tf)

        all_pts.append(pts)
        all_rads.append(rads)

    pts_cat = np.concatenate(all_pts, axis=0)
    rads_cat = np.concatenate(all_rads, axis=0)
    n_tot_c = len(pts_cat)
    print(f"  Created {n_tot_c:,} tapered 3D hair curves ({n_pts_c} pts/curve); baking Cycles 2K...", flush=True)

    cd = bpy.data.hair_curves.new("FurAtlasHairCurves2K")
    cd.add_curves([n_pts_c] * n_tot_c)
    cd.points.foreach_set("position", pts_cat.ravel())
    r_at = cd.attributes.new("radius", "FLOAT", "POINT")
    r_at.data.foreach_set("value", rads_cat.ravel())
    cd.materials.append(mat_h)
    hair_o = bpy.data.objects.new("FurAtlasHairCurves2K", cd)
    atlas_scene.collection.objects.link(hair_o)

    raw_out = os.path.join(TEX_DIR, "_fur_card_atlas_raw_2k.png")
    atlas_scene.render.filepath = raw_out
    bpy.ops.render.render(write_still=True)

    rgba = load_png_raw(raw_out)
    rgb = rgba[..., :3]
    alp = rgba[..., 3]
    valid_a = alp > 0.05
    assert valid_a.any(), "Cycles 2K fur_card_atlas render produced empty alpha!"

    # Calibrate Cycles 3D tubular strand shading cleanly across bright silky neutral cream-white [0.82..0.99]
    lum_v = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    p02_r, p50_r, p96_r = np.percentile(lum_v[valid_a], [2, 50, 96])
    t_lum = np.clip((lum_v - float(p02_r)) / max(float(p96_r - p02_r), 0.10), 0.0, 1.0)
    t_lum = np.power(t_lum, 1.30)
    hp_lum = t_lum - box_blur_2d(t_lum, r=4)
    t_sharp = np.clip(t_lum + 0.65 * hp_lum, 0.0, 1.0)

    ys_a = np.linspace(0.0, 1.0, ATLAS_RES, dtype=np.float32)[:, None]
    tip_lift = 0.968 + 0.032 * smoothstep(0.02, 0.42, ys_a)
    mono = np.where(valid_a, np.clip((0.824 + 0.164 * t_sharp) * tip_lift, 0.820, 0.990), 0.920)

    rgb_clean = np.stack([
        np.clip(mono * 1.000, 0.820, 0.990),
        np.clip(mono * 0.997, 0.820, 0.990),
        np.clip(mono * 0.992, 0.820, 0.990),
    ], axis=-1).astype(np.float32)

    rgb_dil, _ = dilate_uv_map(rgb_clean, valid_a, iters=28)
    rgb_dil = np.clip(rgb_dil, 0.820, 0.990)

    # Silky invisible root dissolve (y in [0.012..0.165]) so card bases melt seamlessly into Cat_Body!
    root_fade = smoothstep(0.012, 0.165, ys_a)
    top_fade = 1.0 - smoothstep(0.986, 0.998, ys_a)
    alp_clean = np.clip(alp * root_fade * top_fade, 0.0, 1.0)
    col_w = ATLAS_RES // 4
    for seam_x in (0, col_w, 2 * col_w, 3 * col_w, ATLAS_RES):
        x0 = max(0, seam_x - 3)
        x1 = min(ATLAS_RES, seam_x + 3)
        alp_clean[:, x0:x1] = 0.0

    atlas_fin = np.concatenate([rgb_dil, alp_clean[..., None]], axis=-1)
    atlas_path = os.path.join(TEX_DIR, "fur_card_atlas.png")
    save_png(atlas_fin, atlas_path, colorspace="sRGB", alpha=True)

    bg_dark = np.array([0.11, 0.13, 0.16], dtype=np.float32)[None, None, :]
    dark_comp = rgb_dil * alp_clean[..., None] + bg_dark * (1.0 - alp_clean[..., None])
    save_png(dark_comp, os.path.join(DBG_DIR, "v5_atlas_dark_preview.png"), colorspace="sRGB", alpha=False)

    if os.path.exists(raw_out):
        os.remove(raw_out)

    vis_mask = alp_clean > 0.15
    p10_rgb = float(np.percentile(atlas_fin[..., :3][vis_mask], 10))
    med_rgb = float(np.median(atlas_fin[..., :3][vis_mask]))
    p99_rgb = float(np.percentile(atlas_fin[..., :3][vis_mask], 99))
    assert p10_rgb >= 0.815 and p99_rgb <= 0.995, f"Atlas RGB out of [0.82..0.99]: p10={p10_rgb:.3f}, p99={p99_rgb:.3f}"
    col_stats = []
    for col in range(4):
        sub_a = alp_clean[:, col * col_w : (col + 1) * col_w]
        cov = 100.0 * float((sub_a > 0.10).mean())
        ys_nz = np.where((sub_a > 0.10).any(axis=1))[0]
        y_hi = int(ys_nz.max()) if len(ys_nz) else 0
        col_stats.append(f"c{col}={cov:.1f}%(y<={y_hi})")
        min_cov = 12.0 if col == 2 else 20.0
        assert cov >= min_cov and y_hi >= 1740, f"fur_card_atlas Col {col} sparse/truncated: cov={cov:.1f}%, y_hi={y_hi}"

    bpy.data.scenes.remove(atlas_scene)
    print(
        f"  Saved 2K Cycles {atlas_path} ({ATLAS_RES}x{ATLAS_RES}, {n_tot_c:,} curves, {time.time()-t_a0:.1f}s, "
        f"RGB p10/med/p99={p10_rgb:.3f}/{med_rgb:.3f}/{p99_rgb:.3f}, {', '.join(col_stats)})",
        flush=True,
    )


# ==================================================================
# PART 2: TRUE 1024x1024 PUPIL-FREE SERENE MISTY SAPPHIRE IRIS (sRGB PNG)
#   Anchored directly to ragdoll_front_orthographic_4k_1798870566933.jpg:
#   Soft, serene, misty steel-sapphire blue (calm medium-low saturation):
#     - inner pale misty ice-blue   ~ [0.58, 0.72, 0.82]
#     - mid misty steel-sapphire    ~ [0.36, 0.53, 0.68]
#     - outer ciliary denim-slate   ~ [0.22, 0.35, 0.49]
#     - deep muted slate-navy limbus~ [0.09, 0.14, 0.22]
#   Subtle natural radial fibers & soft biological limbal ring (ZERO neon cyan!).
#   100% PUPIL-FREE (smooth luminous pale ice-blue all the way to r = 0)!
# ==================================================================
def sample_ragdoll_sapphire_anchors():
    """Sample real Ragdoll iris tones from the 4K studio front photo and anchor serene misty steel-sapphire targets."""
    im = bpy.data.images.load(FRONT_REF)
    w, h = im.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(buf)
    bpy.data.images.remove(im)
    img = buf.reshape((h, w, 4))[::-1, :, :3]

    blue_samples = []
    for cx_f, cy_f in [(0.3845, 0.4366), (0.6134, 0.4373)]:
        cx, cy = int(cx_f * w), int(cy_f * h)
        patch = img[cy + 4 : cy + 32, cx - 34 : cx + 34]  # lower sunlit unshadowed half of iris
        mask = (patch[..., 2] - patch[..., 0] > 0.10) & (patch[..., 2] > 0.30) & (patch[..., 0] < 0.72)
        if mask.any():
            blue_samples.append(patch[mask])
    bp = np.concatenate(blue_samples, axis=0)
    lum = 0.299 * bp[:, 0] + 0.587 * bp[:, 1] + 0.114 * bp[:, 2]
    order = np.argsort(lum)
    bp_s = bp[order]
    n = len(bp_s)

    def qmean(f0, f1):
        return bp_s[int(n * f0) : max(int(n * f1), int(n * f0) + 1)].mean(axis=0).astype(np.float32)

    raw_outer = qmean(0.06, 0.24)
    raw_mid = qmean(0.35, 0.65)
    raw_inner = qmean(0.76, 0.94)

    # Match the calm deep ocean-slate sapphire eyes of ragdoll_front_orthographic_4k (photo avg RGB ~106,123,139!)
    t_inner = np.array([0.460, 0.620, 0.760], dtype=np.float32)
    t_mid = np.array([0.275, 0.455, 0.635], dtype=np.float32)
    t_outer = np.array([0.145, 0.275, 0.425], dtype=np.float32)

    def gentle_anchor(raw_c, target_c, photo_w=0.20):
        l_raw = float(0.299 * raw_c[0] + 0.587 * raw_c[1] + 0.114 * raw_c[2])
        l_tgt = float(0.299 * target_c[0] + 0.587 * target_c[1] + 0.114 * target_c[2])
        raw_matched = np.clip(raw_c * (l_tgt / max(l_raw, 1e-4)), 0.02, 0.92)
        out = target_c * (1.0 - photo_w) + raw_matched * photo_w
        return np.clip(out, 0.02, 0.92).astype(np.float32)

    c_inner = gentle_anchor(raw_inner, t_inner, photo_w=0.20)
    c_mid = gentle_anchor(raw_mid, t_mid, photo_w=0.20)
    c_outer = gentle_anchor(raw_outer, t_outer, photo_w=0.18)
    c_hi = np.clip(c_inner * 1.06 + np.array([0.02, 0.03, 0.03], dtype=np.float32), 0.0, 0.86).astype(np.float32)
    c_mist = np.array([0.52, 0.66, 0.79], dtype=np.float32)
    c_limbus = np.array([0.042, 0.078, 0.138], dtype=np.float32)

    print(
        f"  Sampled Ragdoll photo iris ({n} px): raw_mid={np.round(raw_mid, 3)} -> "
        f"calm ocean-sapphire inner={np.round(c_inner, 3)}, mid={np.round(c_mid, 3)}, "
        f"outer={np.round(c_outer, 3)}, limbus={np.round(c_limbus, 3)}",
        flush=True,
    )
    return c_inner, c_mid, c_outer, c_hi, c_mist, c_limbus


def make_sapphire_iris_1k():
    t_i0 = time.time()
    size = 1024
    print(f"[2/4] Generating TRUE {size}x{size} pupil-free luminous sky-sapphire Ragdoll iris_blue.png...", flush=True)
    c_inner, c_mid, c_outer, c_hi, c_mist, c_limbus = sample_ragdoll_sapphire_anchors()

    rng = np.random.default_rng(20270542)
    y, x = np.mgrid[-1.0:1.0:complex(0, size), -1.0:1.0:complex(0, size)].astype(np.float32)
    r = np.hypot(x, y)
    theta = np.arctan2(y, x)

    warp_a = (
        0.014 * np.sin(4.0 * theta + 2.1 * r + 0.7)
        + 0.009 * np.cos(9.0 * theta - 3.2 * r + 1.9)
        + 0.005 * np.sin(17.0 * theta + 4.8 * r + 3.1)
    )
    theta_w = theta + warp_a * smoothstep(0.10, 0.50, r)

    fibers = np.zeros_like(r, dtype=np.float32)
    fiber_specs = [
        (23, 0.18, 3.6),
        (41, 0.19, 5.1),
        (71, 0.18, 6.8),
        (113, 0.16, 8.7),
        (179, 0.13, 11.2),
        (277, 0.095, 14.0),
        (409, 0.065, 17.5),
    ]
    for freq, amp, r_freq in fiber_specs:
        phase = float(rng.uniform(0.0, 2.0 * math.pi))
        r_ph = float(rng.uniform(0.0, 2.0 * math.pi))
        twist = (0.012 / math.sqrt(freq / 28.0)) * np.sin(r * r_freq + r_ph)
        arc_vis = smoothstep(0.04, 0.12 + freq * 0.00055, r)
        wave = 0.5 + 0.5 * np.sin(freq * (theta_w + twist) + phase)
        ridge = np.power(wave, 1.25)
        fibers += amp * (0.50 * (1.0 - arc_vis) + ridge * arc_vis)
    fibers = (fibers - fibers.min()) / max(float(fibers.max() - fibers.min()), 1e-6)

    bundles = np.zeros_like(r, dtype=np.float32)
    for freq, amp, twist_s in [(31, 0.42, +0.050), (53, 0.34, -0.042), (83, 0.24, +0.032)]:
        ph = float(rng.uniform(0.0, 2.0 * math.pi))
        th_b = theta_w + twist_s * (r ** 1.15) * np.sin(2.0 * theta + ph)
        arc_v = smoothstep(0.10, 0.24, r) * (1.0 - smoothstep(0.76, 0.92, r))
        b_ridge = np.power(np.maximum(0.0, np.sin(freq * th_b + ph)), 2.6) * arc_v
        bundles += amp * b_ridge
    bundles = np.clip(bundles, 0.0, 1.0)

    crypts = np.zeros_like(r, dtype=np.float32)
    for freq, amp in [(19, 0.30), (37, 0.26), (67, 0.20)]:
        ph = float(rng.uniform(0.0, 2.0 * math.pi))
        tw = 0.018 * np.cos(r * float(rng.uniform(4.5, 9.5)) + ph)
        w_c = np.maximum(0.0, np.sin(freq * (theta_w + tw) + ph)) ** 2.8
        crypts += amp * w_c * smoothstep(0.22, 0.42, r) * (1.0 - smoothstep(0.78, 0.93, r))

    lacunae = np.zeros_like(r, dtype=np.float32)
    for _ in range(38):
        r_c = float(rng.uniform(0.36, 0.78))
        th_c = float(rng.uniform(-math.pi, math.pi))
        sig_r = float(rng.uniform(0.055, 0.110))
        sig_th = float(rng.uniform(0.032, 0.068)) / max(r_c, 0.25)
        depth = float(rng.uniform(0.14, 0.30))
        d_th = np.arctan2(np.sin(theta_w - th_c), np.cos(theta_w - th_c))
        g_lac = np.exp(-0.5 * (((r - r_c) / sig_r) ** 2 + (d_th / sig_th) ** 2)).astype(np.float32)
        lacunae = np.maximum(lacunae, g_lac * depth)
    crypts = np.clip(crypts * 0.65 + lacunae * 0.75, 0.0, 1.0)

    furrow_wob = 0.012 * np.sin(7.0 * theta + 1.2) + 0.006 * np.cos(15.0 * theta + 0.4)
    ang_mod = 0.55 + 0.45 * np.sin(5.0 * theta + 0.9) * np.cos(3.0 * theta - 0.4)
    furrows = (
        np.exp(-(((r - (0.68 + furrow_wob)) / 0.018) ** 2)) * 0.20
        + np.exp(-(((r - (0.78 - furrow_wob * 0.7)) / 0.016) ** 2)) * 0.25
    ).astype(np.float32) * ang_mod

    col_wob = 0.022 * np.sin(6.0 * theta + 0.5) + 0.012 * np.sin(13.0 * theta + 2.3)
    collarette = np.exp(-(((r - (0.36 + col_wob)) / 0.125) ** 2)).astype(np.float32)
    inner_veil = np.exp(-((r / 0.30) ** 2)).astype(np.float32)

    mist_cloud = (
        0.48 * smooth_2d_noise(size, 10, 503)
        + 0.34 * smooth_2d_noise(size, 26, 511)
        + 0.18 * smooth_2d_noise(size, 96, 541)
    )

    lim_wob = 0.0022 * np.sin(7.0 * theta + 0.9) + 0.0014 * np.cos(13.0 * theta - 0.6)
    r_lim = r + lim_wob
    t_mid = smoothstep(0.14, 0.45, r)[..., None]
    t_out = smoothstep(0.56, 0.85, r)[..., None]
    t_lim = smoothstep(0.835, 0.962, r_lim)[..., None]
    t_scl = smoothstep(0.962, 1.00, r_lim)[..., None]

    col = c_inner[None, None, :] * (1.0 - t_mid) + c_mid[None, None, :] * t_mid
    col = col * (1.0 - t_out) + c_outer[None, None, :] * t_out

    col *= (0.91 + 0.18 * fibers[..., None])
    col = col * (1.0 - 0.12 * bundles[..., None]) + (c_hi[None, None, :] * 0.72 + col * 0.28) * (0.12 * bundles[..., None])
    mist_w = collarette[..., None] * (0.12 * (0.55 + 0.45 * fibers[..., None]))
    col = col * (1.0 - mist_w) + c_mist[None, None, :] * mist_w
    col = col * (1.0 - 0.14 * inner_veil[..., None]) + c_inner[None, None, :] * (0.14 * inner_veil[..., None])

    col *= (1.0 - 0.15 * crypts[..., None])
    col *= (1.0 - 0.08 * furrows[..., None])
    col *= (0.95 + 0.10 * mist_cloud[..., None])

    col = col * (1.0 - t_lim) + c_limbus[None, None, :] * t_lim
    col = col * (1.0 - t_scl) + (c_limbus[None, None, :] * 0.78) * t_scl

    col = np.clip(col, 0.0, 1.0)
    for ch in range(3):
        blur1 = box_blur_2d(col[..., ch], r=1)
        col[..., ch] = np.clip(col[..., ch] + 0.18 * (col[..., ch] - blur1), 0.0, 1.0)

    center_rgb = col[r < 0.15]
    center_mean = center_rgb.mean(axis=0)
    center_lum = float((0.299 * center_rgb[:, 0] + 0.587 * center_rgb[:, 1] + 0.114 * center_rgb[:, 2]).mean())
    mid_rgb = col[(r > 0.36) & (r < 0.66)]
    mid_mean = mid_rgb.mean(axis=0)
    lim_rgb = col[(r > 0.91) & (r < 0.96)]
    lim_mean = lim_rgb.mean(axis=0)
    assert center_lum > 0.38, f"iris_blue center too dark: {center_lum:.3f}"
    assert 0.14 <= (mid_mean[2] - mid_mean[0]) <= 0.42, f"iris_blue mid saturation out of range: {mid_mean}"
    assert 0.16 <= mid_mean[0] <= 0.42 and 0.32 <= mid_mean[1] <= 0.58 and 0.46 <= mid_mean[2] <= 0.76, f"iris_blue mid off target: {mid_mean}"

    iris_out = os.path.join(TEX_DIR, "iris_blue.png")
    save_png(col, iris_out, colorspace="sRGB", alpha=False)
    print(
        f"  Saved 1K pupil-free serene misty {iris_out} ({size}x{size}, center_sRGB={np.round(center_mean, 3)}, "
        f"mid_sRGB={np.round(mid_mean, 3)}, limbus_sRGB={np.round(lim_mean, 3)}, {time.time()-t_i0:.1f}s)",
        flush=True,
    )

    # Verify secondary irises exist (copy from v4 only if missing)
    for sec in ("iris_copper.png", "iris_emerald.png", "iris_gold.png"):
        dst = os.path.join(TEX_DIR, sec)
        if not os.path.exists(dst):
            src = os.path.join(V4_TEX_DIR, sec)
            assert os.path.exists(src), f"Missing secondary iris source: {src}"
            shutil.copy2(src, dst)
    print("  Verified secondary irises present: iris_copper.png, iris_emerald.png, iris_gold.png", flush=True)


# ==================================================================
# PART 3: 3,800-4,000 DENSE CURVED 3D FUR CARDS (cat_v4_groomed.blend)
#   Exact schema preserved: _CARDZONE, _CARDROOT, _CARDTYPE, UVMap,
#   UVMap_Coat, 12 verts / 6 quads per card, transferred smooth body
#   normals, and exact v4_furcard_meta.json!
# ==================================================================
class SpatialHash:
    """Fast 3D spatial grid for Poisson-disk minimum-distance rejection (even, non-clumpy card distribution)."""

    def __init__(self, cell_size):
        self.inv = 1.0 / max(cell_size, 1e-5)
        self.grid = {}

    def _key(self, p):
        return (int(math.floor(p[0] * self.inv)), int(math.floor(p[1] * self.inv)), int(math.floor(p[2] * self.inv)))

    def can_place(self, p, min_dist):
        md2 = min_dist * min_dist
        gx, gy, gz = self._key(p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    bucket = self.grid.get((gx + dx, gy + dy, gz + dz))
                    if bucket:
                        for q in bucket:
                            ddx = p[0] - q[0]
                            ddy = p[1] - q[1]
                            ddz = p[2] - q[2]
                            if ddx * ddx + ddy * ddy + ddz * ddz < md2:
                                return False
        return True

    def insert(self, p):
        k = self._key(p)
        self.grid.setdefault(k, []).append((float(p[0]), float(p[1]), float(p[2])))


def build_v5_dense_fur_cards():
    t_c0 = time.time()
    print("[3/4] Opening cat_v5_base.blend and generating ~4,120 long-hair silky Ragdoll fur plumes...", flush=True)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "cat_v5_base.blend"))
    with open(os.path.join(OUT_DIR, "v4_landmarks.json")) as f:
        LM = json.load(f)

    cat_obj = bpy.data.objects["Cat_Body"]
    iris_l = bpy.data.objects["CatEye_Iris_L"]
    iris_r = bpy.data.objects["CatEye_Iris_R"]
    cornea_l = bpy.data.objects["CatEye_Cornea_L"]
    cornea_r = bpy.data.objects["CatEye_Cornea_R"]

    # Remove any pre-existing Cat_FurCards if present
    if "Cat_FurCards" in bpy.data.objects:
        old_fc = bpy.data.objects["Cat_FurCards"]
        bpy.data.objects.remove(old_fc, do_unlink=True)

    eye_l = mathutils.Vector(LM["eye_L_pivot"])
    eye_r = mathutils.Vector(LM["eye_R_pivot"])
    eye_mid = mathutils.Vector(LM["eye_mid"])
    nose = mathutils.Vector(LM["nose_tip"])
    ear_l_base = mathutils.Vector(LM["ear_L_base"])
    ear_l_tip = mathutils.Vector(LM["ear_L_tip"])
    ear_r_base = mathutils.Vector(LM["ear_R_base"])
    ear_r_tip = mathutils.Vector(LM["ear_R_tip"])
    tail_pts = [mathutils.Vector(p) for p in LM["tail_pts"]]
    tail_pts_np = np.array([p[:] for p in tail_pts], dtype=np.float32)

    # Pre-extract Cat_Body exact triangle geometry, smooth vertex normals, and UVs!
    mesh_body = cat_obj.data
    n_verts_b = len(mesh_body.vertices)
    n_polys_b = len(mesh_body.polygons)
    body_co = np.empty(n_verts_b * 3, dtype=np.float32)
    mesh_body.vertices.foreach_get("co", body_co)
    body_co = body_co.reshape(-1, 3)

    body_vnrm = np.empty(n_verts_b * 3, dtype=np.float32)
    mesh_body.vertices.foreach_get("normal", body_vnrm)
    body_vnrm = body_vnrm.reshape(-1, 3)

    poly_vidx = np.empty((n_polys_b, 3), dtype=np.int32)
    for pi, p in enumerate(mesh_body.polygons):
        vs = p.vertices
        poly_vidx[pi, 0] = vs[0]
        poly_vidx[pi, 1] = vs[1]
        poly_vidx[pi, 2] = vs[2]

    loop_uv = np.empty(len(mesh_body.loops) * 2, dtype=np.float32)
    mesh_body.uv_layers["UVMap"].data.foreach_get("uv", loop_uv)
    tri_uv = loop_uv.reshape(n_polys_b, 3, 2)

    tri_p0 = body_co[poly_vidx[:, 0]]
    tri_p1 = body_co[poly_vidx[:, 1]]
    tri_p2 = body_co[poly_vidx[:, 2]]
    tri_c = (tri_p0 + tri_p1 + tri_p2) / 3.0
    tri_cross = np.cross(tri_p1 - tri_p0, tri_p2 - tri_p0)
    tri_area = 0.5 * np.linalg.norm(tri_cross, axis=1)
    tri_nrm = (body_vnrm[poly_vidx[:, 0]] + body_vnrm[poly_vidx[:, 1]] + body_vnrm[poly_vidx[:, 2]])
    tri_nrm = tri_nrm / np.maximum(np.linalg.norm(tri_nrm, axis=1, keepdims=True), 1e-8)

    bm_body = bmesh.new()
    bm_body.from_mesh(mesh_body)
    bm_body.verts.ensure_lookup_table()
    bm_body.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm_body)
    body_uv_layer = bm_body.loops.layers.uv.active

    def triangle_bary(pt, f):
        v0, v1, v2 = f.verts[0].co, f.verts[1].co, f.verts[2].co
        u = v1 - v0
        v = v2 - v0
        w = pt - v0
        d00 = u.dot(u)
        d01 = u.dot(v)
        d11 = v.dot(v)
        d20 = w.dot(u)
        d21 = w.dot(v)
        denom = d00 * d11 - d01 * d01
        if abs(denom) < 1e-12:
            b = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
        else:
            b1 = (d11 * d20 - d01 * d21) / denom
            b2 = (d00 * d21 - d01 * d20) / denom
            b0 = 1.0 - b1 - b2
            b0c, b1c, b2c = max(0.0, b0), max(0.0, b1), max(0.0, b2)
            s = b0c + b1c + b2c + 1e-12
            b = (b0c / s, b1c / s, b2c / s)
        uv0 = f.loops[0][body_uv_layer].uv
        uv1 = f.loops[1][body_uv_layer].uv
        uv2 = f.loops[2][body_uv_layer].uv
        uv_i = uv0 * b[0] + uv1 * b[1] + uv2 * b[2]
        return b, (float(uv_i.x), float(uv_i.y))

    def smooth_nrm_at(face_idx, bary):
        tri = poly_vidx[face_idx]
        n = bary[0] * body_vnrm[tri[0]] + bary[1] * body_vnrm[tri[1]] + bary[2] * body_vnrm[tri[2]]
        ln = float(np.linalg.norm(n))
        if ln < 1e-6:
            return mathutils.Vector((0.0, 0.0, 1.0))
        return mathutils.Vector((float(n[0] / ln), float(n[1] / ln), float(n[2] / ln)))

    def sample_surface_exact(query_pt):
        loc, nrm, face_idx, dist = bvh.find_nearest(query_pt)
        if loc is None:
            return query_pt, mathutils.Vector((0.0, -1.0, 0.0)), (0.5, 0.5), 0, (1.0, 0.0, 0.0), 0.0
        f = bm_body.faces[face_idx]
        bary, uv_c = triangle_bary(loc, f)
        sn = smooth_nrm_at(int(face_idx), bary)
        return loc.copy(), sn, uv_c, int(face_idx), bary, float(dist)

    rng_fc = np.random.default_rng(20270599)

    def sample_from_face_pool(face_indices, weights=None):
        """Area-weighted exact random point directly on Cat_Body triangles (0.000mm surface distance!)."""
        w_pool = tri_area[face_indices].astype(np.float64)
        if weights is not None:
            w_pool = w_pool * weights.astype(np.float64)
        w_sum = float(w_pool.sum())
        assert w_sum > 0.0, "Empty face pool!"
        probs = w_pool / w_sum
        cdf = np.cumsum(probs)
        cdf[-1] = 1.0

        def draw():
            u = float(rng_fc.random())
            idx = int(np.searchsorted(cdf, u))
            fi = int(face_indices[min(idx, len(face_indices) - 1)])
            r1 = math.sqrt(float(rng_fc.random()))
            r2 = float(rng_fc.random())
            b0 = 1.0 - r1
            b1 = r1 * (1.0 - r2)
            b2 = r1 * r2
            tri = poly_vidx[fi]
            p = b0 * body_co[tri[0]] + b1 * body_co[tri[1]] + b2 * body_co[tri[2]]
            n = b0 * body_vnrm[tri[0]] + b1 * body_vnrm[tri[1]] + b2 * body_vnrm[tri[2]]
            ln = float(np.linalg.norm(n))
            if ln > 1e-6:
                n = n / ln
            uv_p = b0 * tri_uv[fi, 0] + b1 * tri_uv[fi, 1] + b2 * tri_uv[fi, 2]
            return (
                mathutils.Vector((float(p[0]), float(p[1]), float(p[2]))),
                mathutils.Vector((float(n[0]), float(n[1]), float(n[2]))),
                (float(uv_p[0]), float(uv_p[1])),
                fi,
                (float(b0), float(b1), float(b2)),
            )

        return draw

    # Build Cat_FurCards bmesh with EXACT v4 attributes & UV layers!
    bm_fc = bmesh.new()
    uv_card = bm_fc.loops.layers.uv.new("UVMap")
    uv_coat = bm_fc.loops.layers.uv.new("UVMap_Coat")
    zone_attr = bm_fc.verts.layers.float_vector.new("_CARDZONE")  # (1,0,0)=ear, (0,1,0)=cheek, (0,0,1)=ruff+body+tail
    root_attr = bm_fc.verts.layers.float_vector.new("_CARDROOT")  # exact world root_pos on Cat_Body!
    type_attr = bm_fc.verts.layers.float_vector.new("_CARDTYPE")  # (subzone_id, row_v, card_idx)
    skin_nrms = []
    card_meta_list = []

    SUBZONE_NAMES = {0: "ear", 1: "cheek", 2: "chest_ruff", 3: "tail_plume"}

    def add_curved_fur_card(
        root,
        nrm,
        flow_dir,
        length,
        width,
        arch,
        coat_uv,
        zone_vec,
        subzone_id,
        root_face_idx,
        root_bary,
        atlas_col,
        root_offset_n=-0.0006,
        lift_tip=0.0035,
        s_wave=0.0018,
        cup_fac=0.14,
        tangent_hug=0.62,
        roll_max=0.28,
        gravity_drop=0.0,
        check_fn=None,
    ):
        f_tang = flow_dir - nrm * (flow_dir.dot(nrm) * tangent_hug)
        fdir = (f_tang if f_tang.length > 1e-4 else flow_dir).normalized()
        side = fdir.cross(nrm)
        if side.length < 1e-4:
            side = fdir.cross(mathutils.Vector((0.0, 0.0, 1.0)))
        side.normalize()
        up_n = side.cross(fdir).normalized()
        if up_n.dot(nrm) < 0:
            up_n = -up_n
        roll = float(rng_fc.uniform(-roll_max, roll_max))
        side_r = (side * math.cos(roll) + up_n * math.sin(roll)).normalized()
        up_r = (up_n * math.cos(roll) - side * math.sin(roll)).normalized()
        s_sign = 1.0 if rng_fc.random() < 0.5 else -1.0

        p_start = root + nrm * root_offset_n
        n_seg = 3
        row_coords = []
        row_centers = []
        # Precompute 4 rows x 3 verts so optional geometric clearance check can reject before adding!
        for s in range(n_seg + 1):
            vf = s / float(n_seg)
            # Natural billowing long-hair C-arch + organic S-wave curl + gentle gravity tip drape
            lift = arch * math.sin(vf * math.pi * 0.80) + lift_tip * (vf ** 1.15)
            lat_s = s_sign * s_wave * math.sin(vf * math.pi * 1.35) * vf
            center = p_start + fdir * (vf * length) + nrm * lift + side_r * lat_s
            if gravity_drop > 0.0:
                center = center + mathutils.Vector((0.0, 0.0, -gravity_drop * (vf ** 1.75)))
            # Organic lush plume width envelope (full cloud body -> gracefully tapered feathery tip)
            w_env = 1.0 + 0.10 * math.sin(vf * math.pi * 0.85) - 0.34 * (vf ** 1.25)
            hw = 0.5 * width * w_env
            p_l = center - side_r * hw - up_r * (cup_fac * hw)
            p_m = center
            p_r = center + side_r * hw - up_r * (cup_fac * hw)
            if check_fn is not None and not check_fn(p_l, p_m, p_r, vf):
                return False
            row_coords.append((p_l, p_m, p_r, vf))
            row_centers.append(center)

        card_idx = len(card_meta_list)
        v_start = len(skin_nrms)
        u0 = atlas_col * 0.25 + 0.008
        u1 = (atlas_col + 1) * 0.25 - 0.008
        # Random horizontal UV mirror for organic non-repetitive silhouette!
        if rng_fc.random() < 0.5:
            u0, u1 = u1, u0
        um = 0.5 * (u0 + u1)

        rows = []
        row_bindings = []
        for s in range(n_seg + 1):
            p_l, p_m, p_r, vf = row_coords[s]
            center = row_centers[s]
            v_l = bm_fc.verts.new(p_l)
            v_m = bm_fc.verts.new(p_m)
            v_r = bm_fc.verts.new(p_r)

            if s == 0:
                r_fi, r_bary, r_sn = root_face_idx, root_bary, nrm
            else:
                rloc, r_sn, _ruv, r_fi, r_bary, _rd = sample_surface_exact(center)
                # Guard long plumes against snapping across anatomical gaps (e.g. throat card tip snapping up onto chin/Head,
                # or chest/flank card snapping to opposite-facing limb!) so ch_drift & skinning stay silky-clean!
                bad_snap = False
                if subzone_id == 2:
                    if (root.y < -0.11 and rloc.z > root.z + 0.014) or (rloc - root).length > length * 1.40 or r_sn.dot(nrm) < -0.15:
                        bad_snap = True
                elif subzone_id == 3:
                    if rloc.y < 0.150 or rloc.z < 0.250:
                        bad_snap = True
                if bad_snap:
                    mid_q = root + (center - root) * 0.42
                    rloc2, r_sn2, _ruv2, r_fi2, r_bary2, _rd2 = sample_surface_exact(mid_q)
                    if subzone_id == 2 and ((root.y < -0.11 and rloc2.z > root.z + 0.012) or r_sn2.dot(nrm) < -0.10):
                        r_fi, r_bary, r_sn = root_face_idx, root_bary, nrm
                    elif subzone_id == 3 and (rloc2.y < 0.150 or rloc2.z < 0.250):
                        r_fi, r_bary, r_sn = root_face_idx, root_bary, nrm
                    else:
                        r_fi, r_bary, r_sn = r_fi2, r_bary2, r_sn2
            row_bindings.append({"row": s, "v": round(vf, 4), "face_idx": r_fi, "bary": [round(x, 5) for x in r_bary]})

            # Transfer smooth Cat_Body skin normal per row (zero harsh card lighting seams!)
            sn = (r_sn * 0.88 + mathutils.Vector((0.0, 0.0, 0.12))).normalized()
            for vv in (v_l, v_m, v_r):
                vv[zone_attr] = zone_vec
                vv[root_attr] = (float(root.x), float(root.y), float(root.z))
                vv[type_attr] = (float(subzone_id), float(vf), float(card_idx))
                skin_nrms.append(tuple(sn))
            rows.append((v_l, v_m, v_r, vf))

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

        card_meta_list.append({
            "card_idx": card_idx,
            "subzone": SUBZONE_NAMES[subzone_id],
            "subzone_id": subzone_id,
            "zone_vec": list(zone_vec),
            "v_start": v_start,
            "verts_per_card": 12,
            "root_pos": [round(float(root.x), 6), round(float(root.y), 6), round(float(root.z), 6)],
            "root_face_idx": root_face_idx,
            "root_bary": [round(x, 5) for x in root_bary],
            "rows": row_bindings,
        })
        return True

    # ------------------------------------------------------------------
    # ZONE 1: INNER-EAR SNOWY FURNISHINGS ONLY — (1,0,0), subzone=0 (~140 cards)
    #   Delicate gossamer white hairs tucked strictly inside lower/middle inner ear
    #   cavity sweeping cleanly outward across the opening (ZERO ear-base blotches!).
    # ------------------------------------------------------------------
    ear_count = 0
    ear_inner_count = 0
    ear_tip_count = 0
    for side, eb, et in [(1.0, ear_l_base, ear_l_tip), (-1.0, ear_r_base, ear_r_tip)]:
        ear_up = (et - eb).normalized()
        ear_len = max((et - eb).length, 0.042)
        eb_np = np.array(eb[:], dtype=np.float32)
        eu_np = np.array(ear_up[:], dtype=np.float32)
        rel_e = tri_c - eb_np[None, :]
        proj_e = np.sum(rel_e * eu_np[None, :], axis=1)
        h_frac_e = proj_e / ear_len

        in_ear_mask = (
            (tri_c[:, 0] * side > abs(eb.x) - 0.008)
            & (tri_c[:, 0] * side < abs(et.x) - 0.006)
            & (tri_c[:, 2] > eb.z + 0.008)
            & (tri_c[:, 1] < -0.194)
            & (tri_nrm[:, 1] < -0.45)
            & (h_frac_e >= 0.18)
            & (h_frac_e <= 0.62)
        )
        in_ear_idxs = np.nonzero(in_ear_mask)[0]
        medial_dist = np.abs(tri_c[in_ear_idxs, 0] * side - (abs(eb.x) + 0.001))
        w_in = np.exp(-((medial_dist / 0.009) ** 2)) * (1.20 - 0.85 * h_frac_e[in_ear_idxs])
        draw_in = sample_from_face_pool(in_ear_idxs, w_in)
        sh_ear = SpatialHash(0.0026)

        target_in = 52
        attempts = 0
        placed_in = 0
        while placed_in < target_in and attempts < 6000:
            attempts += 1
            loc, nrm, cuv, fi, bary = draw_in()
            min_d = 0.0024 if attempts < 3000 else 0.0012
            if not sh_ear.can_place(loc, min_d):
                continue
            hf = float((loc - eb).dot(ear_up) / ear_len)
            flow = (
                mathutils.Vector((side * (0.94 + 0.04 * hf), -0.22, 0.08 + 0.06 * hf))
                + ear_up * 0.04
            ).normalized()
            c_len = float(rng_fc.uniform(0.0065, 0.0105)) * (1.04 - 0.34 * hf)
            c_wid = float(rng_fc.uniform(0.0016, 0.0026))

            def check_ear_front(pl, pm, pr, vf):
                h_tip = float((pm - eb).dot(ear_up) / ear_len)
                return (
                    pm.y <= loc.y + 0.0016
                    and pl.y <= loc.y + 0.0022
                    and pr.y <= loc.y + 0.0022
                    and pm.y >= loc.y - 0.0050
                    and h_tip <= 0.68
                    and abs(pm.x) <= abs(et.x) - 0.004
                    and abs(pm.x) >= abs(eb.x) - 0.008
                )

            ok = add_curved_fur_card(
                loc, nrm, flow,
                length=c_len,
                width=c_wid,
                arch=float(rng_fc.uniform(0.0003, 0.0007)),
                coat_uv=cuv,
                zone_vec=(1.0, 0.0, 0.0),
                subzone_id=0,
                root_face_idx=fi,
                root_bary=bary,
                atlas_col=2,
                root_offset_n=+0.0001,
                lift_tip=float(rng_fc.uniform(0.0002, 0.0006)),
                s_wave=0.0003,
                cup_fac=0.04,
                tangent_hug=0.76,
                roll_max=0.10,
                gravity_drop=0.0,
                check_fn=check_ear_front,
            )
            if ok:
                sh_ear.insert(loc)
                placed_in += 1
                ear_inner_count += 1
                ear_count += 1

    # ------------------------------------------------------------------
    # ZONE 2: LUSH FEATHERY CHEEK RUFF HALO — (0,1,0), subzone=1 (~680 cards = 340/side)
    #   Contour-hugging silky Ragdoll cheek halo (14..22mm) flowing seamlessly into the snowy pear ruff!
    # ------------------------------------------------------------------
    cheek_count = 0
    el_np = np.array(eye_l[:], dtype=np.float32)
    er_np = np.array(eye_r[:], dtype=np.float32)
    ns_np = np.array(nose[:], dtype=np.float32)
    d_el_tri = np.linalg.norm(tri_c - el_np[None, :], axis=1)
    d_er_tri = np.linalg.norm(tri_c - er_np[None, :], axis=1)
    d_ns_tri = np.linalg.norm(tri_c - ns_np[None, :], axis=1)

    for side in (-1.0, 1.0):
        cheek_mask = (
            (tri_c[:, 0] * side > 0.039)
            & (tri_c[:, 2] > nose.z - 0.0155)
            & (tri_c[:, 2] < ear_l_base.z - 0.002)
            & (tri_c[:, 1] < -0.132)
            & (tri_c[:, 1] > eye_mid.y - 0.010)
            & (d_el_tri > 0.029)
            & (d_er_tri > 0.029)
            & (d_ns_tri > 0.045)
            & (tri_nrm[:, 2] < 0.68)
            & (tri_nrm[:, 0] * side > 0.12)
        )
        cheek_idxs = np.nonzero(cheek_mask)[0]
        z_rel = (tri_c[cheek_idxs, 2] - (nose.z + 0.001)) / 0.038
        w_ch = np.exp(-0.50 * z_rel * z_rel) * (0.65 + 0.85 * smoothstep(0.044, 0.080, np.abs(tri_c[cheek_idxs, 0])))
        draw_cheek = sample_from_face_pool(cheek_idxs, w_ch)
        sh_cheek = SpatialHash(0.0030)

        target_side = 320
        attempts = 0
        placed = 0
        while placed < target_side and attempts < 24000:
            attempts += 1
            loc, nrm, cuv, fi, bary = draw_cheek()
            if (
                abs(loc.x) <= 0.0385
                or loc.z <= nose.z - 0.0157
                or (loc - eye_l).length <= 0.0290
                or (loc - eye_r).length <= 0.0290
                or (loc - nose).length <= 0.0450
            ):
                continue
            min_d = 0.0030 if attempts < 9000 else (0.0020 if attempts < 18000 else 0.0012)
            if not sh_cheek.can_place(loc, min_d):
                continue

            hf = float(np.clip((loc.z - (nose.z - 0.016)) / max(ear_l_base.z - (nose.z - 0.016), 0.04), 0.0, 1.0))
            upper_taper = float(smoothstep(0.55, 1.00, hf))
            out_x = side * (0.28 - 0.11 * hf)
            back_y = 0.58 + 0.18 * hf
            drop_z = -0.75 * (1.0 - 0.30 * hf)
            flow = mathutils.Vector((
                out_x + float(rng_fc.uniform(-0.07, 0.07)),
                back_y + float(rng_fc.uniform(-0.07, 0.07)),
                drop_z + float(rng_fc.uniform(-0.06, 0.05)),
            )).normalized()

            c_len = float(np.clip(rng_fc.uniform(0.013, 0.020) * (1.02 - 0.24 * upper_taper), 0.011, 0.020))
            c_wid = float(np.clip(rng_fc.uniform(0.0080, 0.0128) * (1.02 - 0.16 * hf), 0.0070, 0.0128))
            c_arch = float(np.clip(rng_fc.uniform(0.0013, 0.0024) * (1.0 - 0.22 * upper_taper), 0.0010, 0.0024))
            c_lift = float(np.clip(rng_fc.uniform(0.0014, 0.0026) * (1.0 - 0.22 * upper_taper), 0.0010, 0.0026))
            col_c = 0 if rng_fc.random() < 0.55 else 3

            def check_cheek_clear(pl, pm, pr, vf):
                for pt in (pl, pm, pr):
                    if (pt - eye_l).length < 0.0250 or (pt - eye_r).length < 0.0250:
                        return False
                    if (pt - nose).length < 0.0390:
                        return False
                    if vf > 0.05 and abs(pt.x) < 0.0370:
                        return False
                    if vf > 0.20 and pt.x * side < loc.x * side - 0.0035:
                        return False
                    if pt.z > ear_l_base.z + 0.002:
                        return False
                return True

            ok = add_curved_fur_card(
                loc, nrm, flow,
                length=c_len,
                width=c_wid,
                arch=c_arch,
                coat_uv=cuv,
                zone_vec=(0.0, 1.0, 0.0),
                subzone_id=1,
                root_face_idx=fi,
                root_bary=bary,
                atlas_col=col_c,
                root_offset_n=-0.0006,
                lift_tip=c_lift,
                s_wave=0.0012,
                cup_fac=0.10,
                tangent_hug=0.80 + 0.06 * upper_taper,
                roll_max=0.22,
                gravity_drop=0.0019,
                check_fn=check_cheek_clear,
            )
            if ok:
                sh_cheek.insert(loc)
                placed += 1
                cheek_count += 1

    # ------------------------------------------------------------------
    # ZONE 3A: BILLOWING BELL-SHAPED SNOWY RAGDOLL CHEST MANE & SEAMLESS SHOULDER BLEND (~1520 cards)
    #   Tapered under cheeks -> fans smoothly outward into wide lower snowy ruff (ZERO shoulder line!)
    # ------------------------------------------------------------------
    chest_mane_count = 0
    chest_z_hi = nose.z - 0.0220
    chest_mask = (
        (tri_c[:, 1] < 0.020)
        & (tri_c[:, 2] >= 0.088)
        & (tri_c[:, 2] <= chest_z_hi)
        & (tri_nrm[:, 1] < 0.40)
        & ~((tri_c[:, 1] < -0.205) & (tri_c[:, 2] > 0.278))
    )
    chest_idxs = np.nonzero(chest_mask)[0]
    u_cz = (tri_c[chest_idxs, 2] - 0.185) / 0.088
    w_chest = (
        (0.45 + 1.10 * np.exp(-0.85 * u_cz * u_cz))
        * (0.65 + 0.60 * smoothstep(0.25, -0.65, tri_nrm[chest_idxs, 1]))
    )
    draw_chest = sample_from_face_pool(chest_idxs, w_chest)
    sh_chest = SpatialHash(0.0034)

    target_chest = 1520
    attempts = 0
    while chest_mane_count < target_chest and attempts < 48000:
        attempts += 1
        loc, nrm, cuv, fi, bary = draw_chest()
        if loc.y >= 0.020 or loc.z < 0.088 or loc.z > chest_z_hi:
            continue
        if loc.y < -0.205 and loc.z > 0.278:
            continue
        min_d = 0.0034 if attempts < 16000 else (0.0022 if attempts < 36000 else 0.0012)
        if not sh_chest.can_place(loc, min_d):
            continue

        uz = (loc.z - 0.195) / 0.085
        bib_full = math.exp(-0.90 * uz * uz)
        lo_taper = float(smoothstep(0.088, 0.158, loc.z))
        # Smooth continuous shoulder transition from front chest bib (-Y) into side flanks (+Y)!
        t_sh = float(smoothstep(-0.130, 0.015, loc.y))
        # Stronger outward bell flare at lower chest (z < 0.22), gentle taper up near jaw!
        bell_flare = float(1.0 - smoothstep(0.145, 0.268, loc.z))
        is_front_bib = nrm.y < -0.15
        side_flare = float(np.clip(loc.x * (2.8 + 2.8 * bell_flare), -0.52, 0.52)) * (0.40 + 0.60 * lo_taper) * (1.0 - 0.35 * t_sh)
        fwd_bib = (-0.22 - 0.14 * bib_full) if is_front_bib else 0.18
        y_flow = fwd_bib * (1.0 - t_sh) + 0.68 * t_sh
        z_flow = -0.94 * (1.0 - t_sh) + (-0.68) * t_sh
        flow = mathutils.Vector((
            side_flare + float(rng_fc.uniform(-0.09, 0.09)),
            y_flow + float(rng_fc.uniform(-0.08, 0.08)),
            z_flow + float(rng_fc.uniform(-0.06, 0.06)),
        )).normalized()

        len_base = rng_fc.uniform(0.018, 0.032) * (0.82 + 0.24 * bib_full + 0.14 * bell_flare)
        c_len = float(np.clip(len_base * (0.60 + 0.40 * lo_taper), 0.012, 0.033))
        c_wid = float(np.clip(rng_fc.uniform(0.0095, 0.0158) * (0.72 + 0.28 * lo_taper), 0.0075, 0.0158))
        c_arch = float(np.clip(rng_fc.uniform(0.0020, 0.0038) * (0.55 + 0.45 * lo_taper), 0.0012, 0.0038))
        c_lift = float(np.clip(rng_fc.uniform(0.0020, 0.0044) * (0.55 + 0.45 * lo_taper), 0.0012, 0.0044))
        col_r = 3 if rng_fc.random() < 0.78 else 0

        def check_chest_safe(pl, pm, pr, vf):
            return pm.z > 0.056 and pl.z > 0.052 and pr.z > 0.052 and pm.z < nose.z - 0.016

        ok = add_curved_fur_card(
            loc, nrm, flow,
            length=c_len,
            width=c_wid,
            arch=c_arch,
            coat_uv=cuv,
            zone_vec=(0.0, 0.0, 1.0),
            subzone_id=2,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=col_r,
            root_offset_n=-0.0006,
            lift_tip=c_lift,
            s_wave=0.0015,
            cup_fac=0.11,
            tangent_hug=0.74,
            roll_max=0.26,
            gravity_drop=0.0024 * lo_taper,
            check_fn=check_chest_safe,
        )
        if ok:
            sh_chest.insert(loc)
            chest_mane_count += 1

    # ------------------------------------------------------------------
    # ZONE 3B: LUSH LONGHAIR COLLAR, FLANKS, ARCHED BELLY SKIRT & HIND BRITCHES (~1980 cards)
    # ------------------------------------------------------------------
    body_flank_count = 0
    body_belly_count = 0
    body_britch_count = 0
    not_tail_tri = ~(
        ((np.abs(tri_c[:, 0]) < 0.088) & (tri_c[:, 1] > 0.165) & (tri_c[:, 2] > 0.266))
        | ((np.abs(tri_c[:, 0]) < 0.088) & (tri_c[:, 1] > 0.175) & (tri_c[:, 2] > 0.312))
    )

    # 3B-1: Snowy neck collar, shoulders, wide lateral flanks & dorsal rump (~700 cards)
    flank_mask = (
        not_tail_tri
        & (
            ((tri_c[:, 1] >= -0.155) & (tri_c[:, 1] <= -0.015) & (tri_c[:, 2] >= 0.220) & (tri_c[:, 2] <= 0.375))
            | ((tri_c[:, 1] >= -0.095) & (tri_c[:, 1] <= 0.195) & (tri_c[:, 2] >= 0.175) & (tri_c[:, 2] <= 0.375))
        )
    )
    flank_idxs = np.nonzero(flank_mask)[0]
    w_fl = np.where(
        tri_c[flank_idxs, 1] < -0.015,
        1.25,
        0.95 + 0.70 * smoothstep(0.055, 0.105, np.abs(tri_c[flank_idxs, 0])),
    )
    draw_flank = sample_from_face_pool(flank_idxs, w_fl)
    sh_body = SpatialHash(0.0040)

    target_flank = 700
    attempts = 0
    while body_flank_count < target_flank and attempts < 26000:
        attempts += 1
        loc, nrm, cuv, fi, bary = draw_flank()
        if loc.z <= 0.095:
            continue
        min_d = 0.0042 if attempts < 10000 else (0.0026 if attempts < 19000 else 0.0014)
        if not sh_body.can_place(loc, min_d):
            continue
        is_collar = loc.y < -0.025
        is_side = abs(nrm.x) > 0.35
        t_back = float(smoothstep(-0.085, 0.030, loc.y))
        down_z = (-0.64 * (1.0 - t_back) + (-0.42 if is_side else -0.18) * t_back)
        y_dir = 0.66 * (1.0 - t_back) + 0.88 * t_back
        out_x = float(np.sign(loc.x)) * (0.20 if is_collar else (0.18 if is_side else 0.08))
        flow = mathutils.Vector((
            out_x + float(rng_fc.uniform(-0.08, 0.08)),
            y_dir + float(rng_fc.uniform(-0.07, 0.07)),
            down_z + float(rng_fc.uniform(-0.07, 0.06)),
        )).normalized()
        ok = add_curved_fur_card(
            loc, nrm, flow,
            length=float(rng_fc.uniform(0.017, 0.027)),
            width=float(rng_fc.uniform(0.0095, 0.0150)),
            arch=float(rng_fc.uniform(0.0018, 0.0032)),
            coat_uv=cuv,
            zone_vec=(0.0, 0.0, 1.0),
            subzone_id=2,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=3 if (is_collar and rng_fc.random() < 0.65) else (0 if rng_fc.random() < 0.62 else 3),
            root_offset_n=-0.0006,
            lift_tip=float(rng_fc.uniform(0.0018, 0.0034)),
            s_wave=0.0013,
            cup_fac=0.10,
            tangent_hug=0.76,
            roll_max=0.24,
            gravity_drop=0.0018,
        )
        if ok:
            sh_body.insert(loc)
            body_flank_count += 1

    # 3B-2: Clean arched snowy Ragdoll belly skirt & lower flanks (~640 cards)
    belly_mask = (
        not_tail_tri
        & (tri_c[:, 1] >= -0.085)
        & (tri_c[:, 1] <= 0.148)
        & (tri_c[:, 2] >= 0.095)
        & (tri_c[:, 2] <= 0.245)
        & (tri_nrm[:, 2] < 0.35)
    )
    belly_idxs = np.nonzero(belly_mask)[0]
    w_bel = 0.65 + 1.10 * smoothstep(0.24, 0.115, tri_c[belly_idxs, 2])
    draw_belly = sample_from_face_pool(belly_idxs, w_bel)

    target_belly = 640
    attempts = 0
    while body_belly_count < target_belly and attempts < 26000:
        attempts += 1
        loc, nrm, cuv, fi, bary = draw_belly()
        if loc.z <= 0.090:
            continue
        min_d = 0.0042 if attempts < 11000 else (0.0026 if attempts < 19000 else 0.0014)
        if not sh_body.can_place(loc, min_d):
            continue
        flow = mathutils.Vector((
            float(np.sign(loc.x)) * 0.16 + float(rng_fc.uniform(-0.08, 0.08)),
            0.54 + float(rng_fc.uniform(-0.08, 0.08)),
            -0.82 + float(rng_fc.uniform(-0.05, 0.05)),
        )).normalized()
        ok = add_curved_fur_card(
            loc, nrm, flow,
            length=float(rng_fc.uniform(0.016, 0.025)),
            width=float(rng_fc.uniform(0.0090, 0.0145)),
            arch=float(rng_fc.uniform(0.0016, 0.0030)),
            coat_uv=cuv,
            zone_vec=(0.0, 0.0, 1.0),
            subzone_id=2,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=3 if rng_fc.random() < 0.72 else 0,
            root_offset_n=-0.0006,
            lift_tip=float(rng_fc.uniform(0.0016, 0.0032)),
            s_wave=0.0014,
            cup_fac=0.10,
            tangent_hug=0.76,
            roll_max=0.25,
            gravity_drop=0.0020,
            check_fn=lambda pl, pm, pr, vf: pm.z > 0.074 and pl.z > 0.070 and pr.z > 0.070,
        )
        if ok:
            sh_body.insert(loc)
            body_belly_count += 1

    # 3B-3: Lush snowy hind-leg britches & rear thigh feathers (~640 cards)
    britch_mask = (
        not_tail_tri
        & (
            ((tri_c[:, 1] >= 0.070) & (tri_c[:, 1] <= 0.242) & (tri_c[:, 2] >= 0.092) & (tri_c[:, 2] <= 0.285))
            | ((tri_c[:, 1] >= -0.120) & (tri_c[:, 1] <= -0.040) & (tri_c[:, 2] >= 0.092) & (tri_c[:, 2] <= 0.195) & (tri_nrm[:, 1] > 0.0))
        )
    )
    britch_idxs = np.nonzero(britch_mask)[0]
    is_hind_b = tri_c[britch_idxs, 1] > 0.05
    w_br = np.where(is_hind_b, 1.15 + 1.15 * smoothstep(-0.10, 0.65, tri_nrm[britch_idxs, 1]), 0.35)
    draw_britch = sample_from_face_pool(britch_idxs, w_br)

    target_britch = 640
    attempts = 0
    while body_britch_count < target_britch and attempts < 26000:
        attempts += 1
        loc, nrm, cuv, fi, bary = draw_britch()
        if loc.z <= 0.090:
            continue
        min_d = 0.0042 if attempts < 11000 else (0.0026 if attempts < 19000 else 0.0014)
        if not sh_body.can_place(loc, min_d):
            continue
        is_hind = loc.y > 0.05
        lo_taper = float(smoothstep(0.092, 0.168, loc.z))
        flow = mathutils.Vector((
            float(np.sign(loc.x)) * (0.16 if is_hind else 0.10) + float(rng_fc.uniform(-0.08, 0.08)),
            (0.58 if is_hind else 0.44) + float(rng_fc.uniform(-0.08, 0.08)),
            -0.80 + float(rng_fc.uniform(-0.06, 0.06)),
        )).normalized()
        c_len = float((rng_fc.uniform(0.018, 0.028) if is_hind else rng_fc.uniform(0.013, 0.020)) * (0.65 + 0.35 * lo_taper))
        ok = add_curved_fur_card(
            loc, nrm, flow,
            length=c_len,
            width=float(rng_fc.uniform(0.0090, 0.0145)),
            arch=float(rng_fc.uniform(0.0018, 0.0032)),
            coat_uv=cuv,
            zone_vec=(0.0, 0.0, 1.0),
            subzone_id=2,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=3 if rng_fc.random() < 0.68 else 0,
            root_offset_n=-0.0006,
            lift_tip=float(rng_fc.uniform(0.0018, 0.0034)),
            s_wave=0.0014,
            cup_fac=0.10,
            tangent_hug=0.75,
            roll_max=0.26,
            gravity_drop=0.0022,
            check_fn=lambda pl, pm, pr, vf: pm.z > 0.062 and pl.z > 0.058 and pr.z > 0.058,
        )
        if ok:
            sh_body.insert(loc)
            body_britch_count += 1

    ruff_total_count = chest_mane_count + body_flank_count + body_belly_count + body_britch_count

    # ------------------------------------------------------------------
    # ZONE 4: SLEEK LUXURIOUS BOTTLE-BRUSH RAGDOLL TAIL PLUME — (0,0,1), subzone=3 (~1150 cards)
    #   Broad lateral capture matching v5_03 + natural tapering tip (ZERO club/pom-pom!)
    # ------------------------------------------------------------------
    tail_count = 0
    seg_starts = tail_pts_np[:-1]
    seg_vecs = tail_pts_np[1:] - seg_starts
    seg_len2 = np.maximum(np.sum(seg_vecs * seg_vecs, axis=1), 1e-8)

    tail_cand = (
        ((np.abs(tri_c[:, 0]) < 0.088) & (tri_c[:, 1] > 0.168) & (tri_c[:, 2] > 0.278))
        | ((np.abs(tri_c[:, 0]) < 0.088) & (tri_c[:, 1] > 0.175) & (tri_c[:, 2] > 0.312))
    )
    cand_idxs = np.nonzero(tail_cand)[0]
    cc = tri_c[cand_idxs]
    min_d2 = np.full(len(cand_idxs), 1e9, dtype=np.float32)
    best_u = np.zeros(len(cand_idxs), dtype=np.float32)
    best_dir = np.zeros((len(cand_idxs), 3), dtype=np.float32)
    n_segs = len(seg_starts)
    for si in range(n_segs):
        sv = seg_vecs[si]
        sn_dir = sv / max(float(np.linalg.norm(sv)), 1e-6)
        w_v = cc - seg_starts[si][None, :]
        t_proj = np.clip(np.sum(w_v * sv[None, :], axis=1) / seg_len2[si], 0.0, 1.0)
        closest = seg_starts[si][None, :] + t_proj[:, None] * sv[None, :]
        d2 = np.sum((cc - closest) ** 2, axis=1)
        better = d2 < min_d2
        min_d2[better] = d2[better]
        best_u[better] = (si + t_proj[better]) / float(n_segs)
        best_dir[better] = sn_dir

    keep_t = (np.sqrt(min_d2) < 0.072) & (best_u >= 0.07) & (cc[:, 2] > 0.282)
    tail_idxs = cand_idxs[keep_t]
    tail_u_map = {int(fi): (float(best_u[k]), best_dir[k]) for k, fi in enumerate(cand_idxs) if keep_t[k]}

    u_keep = best_u[keep_t]
    w_tail = 0.72 + 0.72 * smoothstep(0.08, 0.35, u_keep) + 0.20 * smoothstep(0.75, 1.00, u_keep)
    draw_tail = sample_from_face_pool(tail_idxs, w_tail)
    sh_tail = SpatialHash(0.0034)

    target_tail = 1150
    attempts = 0
    while tail_count < target_tail and attempts < 40000:
        attempts += 1
        loc, nrm, cuv, fi, bary = draw_tail()
        min_d = 0.0034 if attempts < 15000 else (0.0022 if attempts < 28000 else 0.0012)
        if not sh_tail.can_place(loc, min_d):
            continue
        u_t, t_dir_arr = tail_u_map[fi]
        t_dir = mathutils.Vector((float(t_dir_arr[0]), float(t_dir_arr[1]), float(t_dir_arr[2]))).normalized()

        plume_env = (0.72 + 0.24 * float(smoothstep(0.08, 0.32, u_t))) * (1.0 - 0.26 * float(smoothstep(0.74, 1.00, u_t)))
        flare_w = float(rng_fc.uniform(0.14, 0.28)) * (0.85 + 0.16 * plume_env)
        flow = (
            t_dir * 0.90
            + nrm * flare_w
            + mathutils.Vector((float(rng_fc.uniform(-0.08, 0.08)), float(rng_fc.uniform(-0.05, 0.05)), 0.0))
        ).normalized()

        c_len = float(np.clip(rng_fc.uniform(0.024, 0.040) * plume_env, 0.020, 0.040))
        c_wid = float(np.clip(rng_fc.uniform(0.0100, 0.0165) * (0.90 + 0.16 * plume_env), 0.0090, 0.0170))
        c_arch = float(np.clip(rng_fc.uniform(0.0022, 0.0040), 0.0018, 0.0040))
        c_lift = float(np.clip(rng_fc.uniform(0.0028, 0.0058), 0.0022, 0.0058))
        col_t = 1 if rng_fc.random() < 0.72 else 3

        ok = add_curved_fur_card(
            loc, nrm, flow,
            length=c_len,
            width=c_wid,
            arch=c_arch,
            coat_uv=cuv,
            zone_vec=(0.0, 0.0, 1.0),
            subzone_id=3,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=col_t,
            root_offset_n=-0.0006,
            lift_tip=c_lift,
            s_wave=0.0016,
            cup_fac=0.11,
            tangent_hug=float(rng_fc.uniform(0.68, 0.82)),
            roll_max=0.35,
            gravity_drop=0.0,
        )
        if ok:
            sh_tail.insert(loc)
            tail_count += 1

    # ------------------------------------------------------------------
    # STRICT VERIFICATION OF ALL ZONE GUARDS, TAIL ROOT PROXIMITY & META SCHEMA!
    # ------------------------------------------------------------------
    total_cards = len(card_meta_list)
    assert 4200 <= total_cards <= 6400, f"Card count {total_cards} outside [4200..6400]!"
    assert ear_tip_count == 0, f"Apex ear-tip cards must be removed (got {ear_tip_count})!"
    max_tail_root_dist_mm = 0.0
    max_chest_root_dist_mm = 0.0
    min_cheek_eye_mm = 999.0
    min_cheek_nose_mm = 999.0
    for cm in card_meta_list:
        rp = mathutils.Vector(cm["root_pos"])
        if cm["subzone"] == "cheek":
            de = min((rp - eye_l).length, (rp - eye_r).length)
            dn = (rp - nose).length
            min_cheek_eye_mm = min(min_cheek_eye_mm, de * 1000.0)
            min_cheek_nose_mm = min(min_cheek_nose_mm, dn * 1000.0)
            assert abs(rp.x) > 0.038 and rp.z > nose.z - 0.016, f"Cheek card leaked: {rp}"
            assert de > 0.028 and dn > 0.044, f"Cheek card too close to eye/nose: de={de:.4f}, dn={dn:.4f}"
            assert cm["zone_vec"] == [0.0, 1.0, 0.0]
        elif cm["subzone"] == "ear":
            assert cm["zone_vec"] == [1.0, 0.0, 0.0]
        elif cm["subzone"] == "chest_ruff":
            _l, _n, _f, dist = bvh.find_nearest(rp)
            max_chest_root_dist_mm = max(max_chest_root_dist_mm, float(dist * 1000.0))
            assert cm["zone_vec"] == [0.0, 0.0, 1.0], "Chest/body card must NOT have cheek zone_vec (0,1,0)!"
        elif cm["subzone"] == "tail_plume":
            _l, _n, _f, dist = bvh.find_nearest(rp)
            max_tail_root_dist_mm = max(max_tail_root_dist_mm, float(dist * 1000.0))
            assert cm["zone_vec"] == [0.0, 0.0, 1.0]

    assert max_tail_root_dist_mm <= 1.5, f"Tail root dist too large: {max_tail_root_dist_mm:.3f}mm!"
    assert max_chest_root_dist_mm <= 1.5, f"Chest root dist too large: {max_chest_root_dist_mm:.3f}mm!"
    bm_body.free()

    me_fc = bpy.data.meshes.new("Cat_FurCards")
    bm_fc.to_mesh(me_fc)
    bm_fc.free()
    for p in me_fc.polygons:
        p.use_smooth = True
    assert len(skin_nrms) == len(me_fc.vertices) == total_cards * 12
    me_fc.normals_split_custom_set_from_vertices(skin_nrms)
    fc_obj = bpy.data.objects.new("Cat_FurCards", me_fc)
    bpy.context.collection.objects.link(fc_obj)

    # Save exact v4_furcard_meta.json schema expected by v5_03_rig_skinning_4k.py!
    meta_path = os.path.join(OUT_DIR, "v4_furcard_meta.json")
    with open(meta_path, "w") as f:
        json.dump(
            {
                "total_cards": total_cards,
                "counts": {
                    "ear": ear_count,
                    "cheek": cheek_count,
                    "chest_ruff": ruff_total_count,
                    "tail_plume": tail_count,
                },
                "sub_breakdown": {
                    "ear_inner": ear_inner_count,
                    "ear_tip": ear_tip_count,
                    "cheek": cheek_count,
                    "chest_mane": chest_mane_count,
                    "body_flanks": body_flank_count,
                    "body_belly": body_belly_count,
                    "body_britches": body_britch_count,
                    "tail_plume": tail_count,
                },
                "max_tail_root_dist_mm": max_tail_root_dist_mm,
                "cards": card_meta_list,
            },
            f,
        )

    # Assign clean PBR materials (wire our iris_blue.png & fur_card_atlas.png unconditionally;
    # wire 01_ragdoll.png / cat_clump_nrm_1k.png / cat_root_ao_1k.png READ-ONLY if already present on disk!)
    def assign_v5_materials():
        def try_load_img(p, cs):
            if not (os.path.exists(p) and os.path.getsize(p) > 50000):
                return None
            try:
                im = bpy.data.images.load(p)
                if im.size[0] <= 0 or im.size[1] <= 0:
                    bpy.data.images.remove(im)
                    return None
                im.colorspace_settings.name = cs
                return im
            except Exception as e:
                print(f"  Warning: could not read optional texture {os.path.basename(p)} ({e}); falling back cleanly.", flush=True)
                return None

        rag_p = os.path.join(TEX_DIR, "01_ragdoll.png")
        ao_p = os.path.join(TEX_DIR, "cat_root_ao_1k.png")
        nrm_p = os.path.join(TEX_DIR, "cat_clump_nrm_1k.png")
        im_alb = try_load_img(rag_p, "sRGB")
        im_ao = try_load_img(ao_p, "Non-Color") if im_alb else None
        im_nrm = try_load_img(nrm_p, "Non-Color") if im_alb else None
        has_rag = im_alb is not None

        mat_b = bpy.data.materials.new("Mat_CatV4Body")
        mat_b.use_nodes = True
        nt = mat_b.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        bsdf.inputs["Roughness"].default_value = 0.84
        if has_rag:
            t_alb = nt.nodes.new("ShaderNodeTexImage")
            t_alb.image = im_alb
            if im_ao is not None:
                t_ao = nt.nodes.new("ShaderNodeTexImage")
                t_ao.image = im_ao
                mix_ao = nt.nodes.new("ShaderNodeMix")
                mix_ao.data_type = "RGBA"
                mix_ao.blend_type = "MULTIPLY"
                mix_ao.inputs["Factor"].default_value = 0.45
                nt.links.new(t_alb.outputs["Color"], mix_ao.inputs[6])
                nt.links.new(t_ao.outputs["Color"], mix_ao.inputs[7])
                nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
            if im_nrm is not None:
                t_nrm = nt.nodes.new("ShaderNodeTexImage")
                t_nrm.image = im_nrm
                nrm_nd = nt.nodes.new("ShaderNodeNormalMap")
                nrm_nd.inputs["Strength"].default_value = 0.55
                nt.links.new(t_nrm.outputs["Color"], nrm_nd.inputs["Color"])
                nt.links.new(nrm_nd.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            bsdf.inputs["Base Color"].default_value = (0.76, 0.72, 0.67, 1.0)
        cat_obj.data.materials.clear()
        cat_obj.data.materials.append(mat_b)

        # Irises -> our new 1K pupil-free serene misty sapphire Ragdoll iris_blue.png!
        im_iris = bpy.data.images.load(os.path.join(TEX_DIR, "iris_blue.png"))
        im_iris.colorspace_settings.name = "sRGB"
        for iris_o, mname in [(iris_l, "Mat_IrisL_v4"), (iris_r, "Mat_IrisR_v4")]:
            mi = bpy.data.materials.new(mname)
            mi.use_nodes = True
            nti = mi.node_tree
            nti.nodes.clear()
            oi = nti.nodes.new("ShaderNodeOutputMaterial")
            bi = nti.nodes.new("ShaderNodeBsdfPrincipled")
            ti = nti.nodes.new("ShaderNodeTexImage")
            ti.image = im_iris
            nti.links.new(ti.outputs["Color"], bi.inputs["Base Color"])
            nti.links.new(bi.outputs["BSDF"], oi.inputs["Surface"])
            bi.inputs["Roughness"].default_value = 0.14
            iris_o.data.materials.clear()
            iris_o.data.materials.append(mi)

        # Corneas -> crystal-clear glass
        mc = bpy.data.materials.new("Mat_Cornea_v4")
        mc.use_nodes = True
        bc = mc.node_tree.nodes["Principled BSDF"]
        bc.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bc.inputs["Roughness"].default_value = 0.015
        bc.inputs["IOR"].default_value = 1.376
        if "Transmission Weight" in bc.inputs:
            bc.inputs["Transmission Weight"].default_value = 1.0
        for co_o in (cornea_l, cornea_r):
            co_o.data.materials.clear()
            co_o.data.materials.append(mc)

        # Cat_FurCards -> our 2K Cycles fur_card_atlas.png (UVMap) * 01_ragdoll.png (UVMap_Coat if present)
        mfc = bpy.data.materials.new("Mat_CatV4FurCards")
        mfc.use_nodes = True
        ntf = mfc.node_tree
        ntf.nodes.clear()
        of = ntf.nodes.new("ShaderNodeOutputMaterial")
        bf = ntf.nodes.new("ShaderNodeBsdfPrincipled")
        ntf.links.new(bf.outputs["BSDF"], of.inputs["Surface"])

        uv0 = ntf.nodes.new("ShaderNodeUVMap")
        uv0.uv_map = "UVMap"
        t_card = ntf.nodes.new("ShaderNodeTexImage")
        im_card = bpy.data.images.load(os.path.join(TEX_DIR, "fur_card_atlas.png"))
        im_card.colorspace_settings.name = "sRGB"
        t_card.image = im_card
        ntf.links.new(uv0.outputs["UV"], t_card.inputs["Vector"])

        if has_rag:
            uv1 = ntf.nodes.new("ShaderNodeUVMap")
            uv1.uv_map = "UVMap_Coat"
            t_coat = ntf.nodes.new("ShaderNodeTexImage")
            t_coat.image = im_alb
            ntf.links.new(uv1.outputs["UV"], t_coat.inputs["Vector"])
            # Blend inner-ear furnishings toward snowy white just like cat.wgsl!
            attr_z = ntf.nodes.new("ShaderNodeAttribute")
            attr_z.attribute_name = "_CARDZONE"
            sep_z = ntf.nodes.new("ShaderNodeSeparateColor")
            ntf.links.new(attr_z.outputs["Color"], sep_z.inputs["Color"])
            m_ear = ntf.nodes.new("ShaderNodeMix")
            m_ear.data_type = "RGBA"
            m_ear.inputs[7].default_value = (0.88, 0.85, 0.81, 1.0)
            m_ear_s = ntf.nodes.new("ShaderNodeMath")
            m_ear_s.operation = "MULTIPLY"
            m_ear_s.inputs[1].default_value = 0.62
            ntf.links.new(sep_z.outputs["Red"], m_ear_s.inputs[0])
            ntf.links.new(m_ear_s.outputs["Value"], m_ear.inputs["Factor"])
            ntf.links.new(t_coat.outputs["Color"], m_ear.inputs[6])

            m_mul = ntf.nodes.new("ShaderNodeMix")
            m_mul.data_type = "RGBA"
            m_mul.blend_type = "MULTIPLY"
            m_mul.inputs["Factor"].default_value = 1.0
            ntf.links.new(m_ear.outputs[2], m_mul.inputs[6])
            ntf.links.new(t_card.outputs["Color"], m_mul.inputs[7])
            ntf.links.new(m_mul.outputs[2], bf.inputs["Base Color"])
        else:
            ntf.links.new(t_card.outputs["Color"], bf.inputs["Base Color"])

        ntf.links.new(t_card.outputs["Alpha"], bf.inputs["Alpha"])
        bf.inputs["Roughness"].default_value = 0.78
        fc_obj.data.materials.clear()
        fc_obj.data.materials.append(mfc)

    assign_v5_materials()

    # Pack all loaded images and save cat_v4_groomed.blend cleanly!
    bpy.ops.file.pack_all()
    groomed_path = os.path.join(OUT_DIR, "cat_v4_groomed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=groomed_path)

    print(
        f"  Built Cat_FurCards: {total_cards:,} cards ({len(me_fc.vertices):,} verts, {len(me_fc.polygons):,} quads) in {time.time()-t_c0:.1f}s!\n"
        f"    ear={ear_count} (inner={ear_inner_count}, tip={ear_tip_count}), cheek={cheek_count}, "
        f"chest_ruff={ruff_total_count} (mane={chest_mane_count}, flanks={body_flank_count}, belly={body_belly_count}, britches={body_britch_count}), "
        f"tail_plume={tail_count}\n"
        f"    max_tail_root_dist={max_tail_root_dist_mm:.4f}mm (<=1.5mm!), "
        f"max_chest_root_dist={max_chest_root_dist_mm:.4f}mm (<=1.5mm!), "
        f"min_cheek_eye={min_cheek_eye_mm:.1f}mm (>28mm!), min_cheek_nose={min_cheek_nose_mm:.1f}mm (>44mm!)",
        flush=True,
    )
    return LM


# ==================================================================
# PART 4: CYCLES SILHOUETTE & ALPHA VERIFICATION RENDER
#   3-panel studio check (Front Face/Mane + 90-deg Side Profile + 3/4 Hero)
#   Saved to debug/v5_cards_silhouette.png for mandatory visual inspection!
# ==================================================================
def render_silhouette_check(LM):
    t_r0 = time.time()
    print("[4/4] Rendering 3-panel Cycles silhouette verification debug/v5_cards_silhouette.png...", flush=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 20
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.transparent_max_bounces = 256  # Prevents grazing black ray-cutoffs across 4,120 overlapping cards!
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15

    w = bpy.data.worlds.new("SilCheckWorld")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.24, 0.25, 0.27, 1.0)
    bg.inputs["Strength"].default_value = 0.90
    scene.world = w

    cat_obj = bpy.data.objects["Cat_Body"]
    fc_obj = bpy.data.objects["Cat_FurCards"]
    # Disable opaque fur-card self-shadowing ONLY for this debug preview render (already saved cat_v4_groomed.blend!)
    # so Cycles matches real-time wgpu/Three.js alpha-blended fur cards without dark card-stack shadow streaks!
    fc_obj.visible_shadow = False

    rag_p = os.path.join(TEX_DIR, "01_ragdoll.png")
    base_p = os.path.join(OUT_DIR, "cat_v5_base.blend")
    rag_fresh = os.path.exists(rag_p) and os.path.exists(base_p) and os.path.getmtime(rag_p) >= os.path.getmtime(base_p) - 5.0
    has_rag = rag_fresh and bool(cat_obj.data.materials and any(n.type == "TEX_IMAGE" for n in cat_obj.data.materials[0].node_tree.nodes))
    if not has_rag:
        print("  (01_ragdoll.png predates v5.1 UV repack — using clean warm clay + zone-tinted alpha preview for silhouette QA!)", flush=True)
        mb = bpy.data.materials.new("Tmp_ClayBody")
        mb.use_nodes = True
        bsdf_b = mb.node_tree.nodes["Principled BSDF"]
        bsdf_b.inputs["Base Color"].default_value = (0.56, 0.51, 0.46, 1.0)
        bsdf_b.inputs["Roughness"].default_value = 0.72
        cat_obj.data.materials.clear()
        cat_obj.data.materials.append(mb)

        mfc = bpy.data.materials.new("Tmp_AlphaCards")
        mfc.use_nodes = True
        nt = mfc.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        uv0 = nt.nodes.new("ShaderNodeUVMap")
        uv0.uv_map = "UVMap"
        tc = nt.nodes.new("ShaderNodeTexImage")
        im_c = bpy.data.images.load(os.path.join(TEX_DIR, "fur_card_atlas.png"))
        im_c.colorspace_settings.name = "sRGB"
        tc.image = im_c
        nt.links.new(uv0.outputs["UV"], tc.inputs["Vector"])

        attr_z = nt.nodes.new("ShaderNodeAttribute")
        attr_z.attribute_name = "_CARDZONE"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(attr_z.outputs["Color"], sep.inputs["Color"])
        m_ec = nt.nodes.new("ShaderNodeMix")
        m_ec.data_type = "RGBA"
        m_ec.inputs[6].default_value = (0.93, 0.90, 0.85, 1.0)
        m_ec.inputs[7].default_value = (0.82, 0.72, 0.62, 1.0)
        nt.links.new(sep.outputs["Green"], m_ec.inputs["Factor"])

        m_mul = nt.nodes.new("ShaderNodeMix")
        m_mul.data_type = "RGBA"
        m_mul.blend_type = "MULTIPLY"
        m_mul.inputs["Factor"].default_value = 1.0
        nt.links.new(m_ec.outputs[2], m_mul.inputs[6])
        nt.links.new(tc.outputs["Color"], m_mul.inputs[7])
        nt.links.new(m_mul.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(tc.outputs["Alpha"], bsdf.inputs["Alpha"])
        bsdf.inputs["Roughness"].default_value = 0.74
        fc_obj.data.materials.clear()
        fc_obj.data.materials.append(mfc)

    # Ensure eyelids/rims/whiskers have clean materials for preview
    lid_mat = bpy.data.materials.new("Tmp_Eyelid")
    lid_mat.use_nodes = True
    lid_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.16, 0.12, 1.0) if has_rag else (0.42, 0.38, 0.34, 1.0)
    for lname in ("Cat_Eyelid_Up_L", "Cat_Eyelid_Up_R", "Cat_Eyelid_Lo_L", "Cat_Eyelid_Lo_R"):
        if lname in bpy.data.objects:
            o = bpy.data.objects[lname]
            o.data.materials.clear()
            o.data.materials.append(lid_mat)
    for oname, col_v in [
        ("Cat_EyeRim_L", (0.08, 0.06, 0.05, 1.0)),
        ("Cat_EyeRim_R", (0.08, 0.06, 0.05, 1.0)),
        ("Cat_Whiskers", (0.96, 0.96, 0.96, 1.0)),
    ]:
        if oname in bpy.data.objects:
            o = bpy.data.objects[oname]
            if not o.data.materials:
                m = bpy.data.materials.new(f"Tmp_{oname}")
                m.use_nodes = True
                m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col_v
                o.data.materials.append(m)

    # Soft studio lighting matching the front/side orthographic references
    def add_light(name, loc, target, energy, size, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        direction = mathutils.Vector(target) - mathutils.Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    add_light("Key", (0.65, -0.85, 0.85), (0.0, 0.0, 0.25), 55.0, 0.9, (1.0, 0.985, 0.96))
    add_light("Fill", (-0.80, -0.60, 0.42), (0.0, 0.0, 0.25), 28.0, 1.2, (0.94, 0.97, 1.0))
    add_light("Rim", (-0.25, 0.95, 0.72), (0.0, 0.0, 0.28), 40.0, 0.8, (0.98, 0.99, 1.0))

    cam_d = bpy.data.cameras.new("SilCam")
    cam_d.lens = 85.0
    cam_o = bpy.data.objects.new("SilCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    eye_mid = mathutils.Vector(LM["eye_mid"])
    views = [
        ("front", (0.0, -0.96, eye_mid.z - 0.048), (0.0, -0.20, eye_mid.z - 0.058), 85.0),
        ("side", (1.36, 0.02, 0.245), (0.0, 0.02, 0.240), 70.0),
        ("three_quarter", (0.90, -0.96, 0.37), (0.0, -0.02, 0.245), 66.0),
    ]

    panels = []
    for vname, loc, tgt, lens in views:
        cam_d.lens = lens
        cam_o.location = loc
        direction = mathutils.Vector(tgt) - mathutils.Vector(loc)
        cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        tmp_p = os.path.join(DBG_DIR, f"_tmp_sil_{vname}.png")
        scene.render.filepath = tmp_p
        bpy.ops.render.render(write_still=True)
        arr = load_png_raw(tmp_p)[..., :3]
        panels.append(arr)
        if os.path.exists(tmp_p):
            os.remove(tmp_p)

    # Concatenate 3 panels horizontally -> 1920x640 studio silhouette sheet!
    strip = np.concatenate(panels, axis=1)
    out_sil = os.path.join(DBG_DIR, "v5_cards_silhouette.png")
    save_png(strip, out_sil, colorspace="sRGB", alpha=False)
    print(f"  Saved 3-panel silhouette check {out_sil} ({strip.shape[1]}x{strip.shape[0]}, {time.time()-t_r0:.1f}s)", flush=True)


def verify_existing_atlas_2k():
    """Verify existing 2048x2048 RGBA fur_card_atlas.png is intact (skipping redundant 2-min Cycles re-bake!)."""
    atlas_path = os.path.join(TEX_DIR, "fur_card_atlas.png")
    if not (os.path.exists(atlas_path) and os.path.getsize(atlas_path) > 500000):
        return False
    im = bpy.data.images.load(atlas_path)
    w, h = im.size
    ch = im.channels
    bpy.data.images.remove(im)
    if w == 2048 and h == 2048 and ch == 4:
        print(
            f"[1/4] Verified existing 2K Cycles {atlas_path} ({w}x{h} RGBA, {os.path.getsize(atlas_path)/1048576:.2f} MB) — skipping re-bake!",
            flush=True,
        )
        return True
    return False


if __name__ == "__main__":
    import sys
    cards_only = "--cards-only" in sys.argv
    rebake_atlas = "--rebake-atlas" in sys.argv
    if not cards_only:
        if rebake_atlas or not verify_existing_atlas_2k():
            bake_cycles_fur_card_atlas_2k()
        make_sapphire_iris_1k()
    LM = build_v5_dense_fur_cards()
    render_silhouette_check(LM)
    print(f"[DONE v5_02b] Verified 2K atlas + serene misty 1K iris + v5.1 long-hair 3D fur cards + silhouette check finished in {time.time()-T0:.1f}s!", flush=True)
