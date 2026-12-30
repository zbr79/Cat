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


def norm3(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-8)


def save_png(arr_hwc, filepath, colorspace="sRGB", alpha=False):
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
    s = c[2 * r + 1 :, 2 * r + 1 :] - c[: -2 * r - 1, 2 * r + 1 :] - c[2 * r + 1 :, : -2 * r - 1] + c[: -2 * r - 1, : -2 * r - 1]
    return s / float((2 * r + 1) ** 2)


def dilate_uv_map(img_hwc, valid_hw, iters=18):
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
    """Pure-NumPy smooth bilinear/cubic-interpolated 2D noise in [0, 1]."""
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
# PART 1: CYCLES CPU ORTHO-BAKED fur_card_atlas.png (1024x1024 RGBA)
#         Real combed tapered 3D Blender Hair Curves (4 distinct styles!)
#         True feathered tips & straight alpha — ZERO artificial lines!
# ==================================================================
def bake_cycles_fur_card_atlas():
    t_a0 = time.time()
    print("[1/4] Rendering Cycles CPU ortho fur_card_atlas.png from real 3D Hair Curves...", flush=True)
    atlas_scene = bpy.data.scenes.new("FurAtlasBakeScene")
    bpy.context.window.scene = atlas_scene
    atlas_scene.render.engine = "CYCLES"
    atlas_scene.cycles.device = "CPU"
    atlas_scene.cycles.samples = 32
    atlas_scene.cycles.max_bounces = 4
    atlas_scene.cycles.diffuse_bounces = 2
    atlas_scene.cycles.glossy_bounces = 2
    atlas_scene.cycles.transparent_max_bounces = 8
    atlas_scene.cycles.use_denoising = False
    atlas_scene.cycles.caustics_reflective = False
    atlas_scene.cycles.caustics_refractive = False
    atlas_scene.render.resolution_x = 1024
    atlas_scene.render.resolution_y = 1024
    atlas_scene.render.resolution_percentage = 100
    atlas_scene.render.film_transparent = True
    atlas_scene.render.image_settings.file_format = "PNG"
    atlas_scene.render.image_settings.color_mode = "RGBA"
    atlas_scene.render.image_settings.color_depth = "8"
    atlas_scene.view_settings.view_transform = "Standard"
    atlas_scene.view_settings.look = "None"
    atlas_scene.view_settings.exposure = 0.0

    # Bright soft wrap ambient world so 3D overlapping hair cavities stay silky & luminous (ZERO black crushes!)
    w = bpy.data.worlds.new("FurAtlasWorld")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.72, 0.72, 0.72, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    atlas_scene.world = w

    # Orthographic camera covering exact [0..1] x [0..1] XY canvas
    cam_d = bpy.data.cameras.new("AtlasOrthoCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = 1.0
    cam_d.clip_start = 0.01
    cam_d.clip_end = 5.0
    cam_o = bpy.data.objects.new("AtlasOrthoCam", cam_d)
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

    # Directional softbox lighting to sculpt real 3D tubular fiber highlights + clump crevices!
    add_area("AtlasKey", (0.30, 0.75, 0.90), (16.0, -14.0, 0.0), energy=18.0, size_x=0.85, size_y=0.85, color=(1.0, 0.99, 0.97))
    add_area("AtlasFill", (0.78, 0.28, 0.82), (-14.0, 18.0, 0.0), energy=9.0, size_x=1.00, size_y=1.00, color=(0.95, 0.97, 1.0))

    # PURE OPAQUE 3D Hair Material (NO Transparent BSDF bounce-limit blackouts!)
    # Physical tapering + staggered curve lengths + 32-sample Cycles AA produce true photographic feathered alpha!
    mat_h = bpy.data.materials.new("Mat_CyclesFurCardStrands")
    mat_h.use_nodes = True
    nt = mat_h.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_info = nt.nodes.new("ShaderNodeHairInfo")

    # Root-to-tip shading: soft depth at root (0.64) -> bright silky mid (0.90) -> luminous tip (1.00)
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.00
    ramp_col.color_ramp.elements[0].color = (0.64, 0.64, 0.64, 1.0)
    el_m = ramp_col.color_ramp.elements.new(0.42)
    el_m.color = (0.91, 0.91, 0.91, 1.0)
    ramp_col.color_ramp.elements[1].position = 1.00
    ramp_col.color_ramp.elements[1].color = (1.00, 1.00, 1.00, 1.0)
    nt.links.new(n_info.outputs["Intercept"], ramp_col.inputs["Fac"])

    # Per-strand natural luminance jitter (0.84..1.00) so individual overlapping hair strands read crisply!
    ramp_rnd = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rnd.color_ramp.elements[0].position = 0.0
    ramp_rnd.color_ramp.elements[0].color = (0.82, 0.82, 0.82, 1.0)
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
    n_bsdf.inputs["Roughness"].default_value = 0.42
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = 0.22
    if "Coat Roughness" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Roughness"].default_value = 0.28
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

    # Generate 4 distinct groomed 3D Hair-Curve clump styles across columns 0..3!
    # Calibrated physical radii for 1024px canvas (1 px = 0.000977 m): lush layered cores + gossamer sub-pixel tips!
    rng = np.random.default_rng(202608)
    all_pts = []
    all_rads = []
    n_pts_c = 11
    ts = np.linspace(0.0, 1.0, n_pts_c, dtype=np.float32)

    # (col, n_strands, half_w, subclumps[(x_rel, len)], r_base, r_tip, wave_amp, fan_out, max_len, clump_pull)
    styles = [
        # Col 0: Silky Feathered Cheek/Ruff Tapered Lock (broad layered base -> 3 graceful pointed feathered sub-tips!)
        (0, 1150, 0.104, [(-0.36, 0.80), (0.02, 0.96), (0.38, 0.78)], 0.0029, 0.00038, 0.009, 0.06, 0.97, 0.68),
        # Col 1: Feathery Bottle-Brush Tail Plume Clump (wide graceful fan -> twin/quad layered feathery tips!)
        (1, 1300, 0.108, [(-0.44, 0.78), (-0.12, 0.97), (0.18, 0.93), (0.48, 0.74)], 0.0027, 0.00036, 0.012, 0.15, 0.98, 0.62),
        # Col 2: Delicate Gossamer Inner-Ear Furnishing Fan (airy graceful curved silky wisps, visible feathering!)
        (2,  820, 0.098, [(-0.42, 0.78), (0.00, 0.94), (0.42, 0.80)], 0.0021, 0.00030, 0.014, 0.28, 0.95, 0.44),
        # Col 3: Dense Plush Velvet Ruff / Silhouette Accent Lock (soft S-wave + wispy flyaway guard tips!)
        (3, 1200, 0.106, [(-0.30, 0.84), (0.03, 0.96), (0.34, 0.82)], 0.0028, 0.00036, 0.014, 0.10, 0.97, 0.64),
    ]

    for col, n_str, hw, subclumps, r_base, r_tip, wave_a, fan_out, max_l, clump_pull in styles:
        uc = col * 0.25 + 0.125
        u_min_c = col * 0.25 + 0.008
        u_max_c = (col + 1) * 0.25 - 0.008
        sc_centers = np.array([c[0] for c in subclumps], dtype=np.float32)
        sc_lens = np.array([c[1] for c in subclumps], dtype=np.float32)

        is_fly = rng.random(n_str) < 0.16
        sc_idx = rng.integers(0, len(subclumps), size=n_str)
        r_off = np.clip(rng.normal(0.0, 0.40, size=n_str), -0.94, 0.94).astype(np.float32)
        # Stagger roots smoothly in y=[0.01..0.14] so root edge feathers seamlessly onto skin!
        y0 = (0.012 + 0.11 * (rng.random(n_str) ** 1.6) + 0.05 * np.abs(r_off)).astype(np.float32)
        x0 = uc + r_off * hw * (0.78 + 0.22 * rng.random(n_str).astype(np.float32))
        z0 = rng.normal(0.0, 0.014, size=n_str).astype(np.float32)

        target_sc_x = uc + sc_centers[sc_idx] * hw * (0.62 if col != 2 else 0.92)
        pull = np.where(is_fly, clump_pull * 0.18, clump_pull * rng.uniform(0.65, 1.05, size=n_str)).astype(np.float32)
        mid_fan = r_off * hw * fan_out * rng.uniform(0.5, 1.3, size=n_str).astype(np.float32)
        len_s = np.clip(
            sc_lens[sc_idx] * rng.uniform(0.68, 1.05, size=n_str) * (1.0 - 0.18 * np.abs(r_off)),
            0.40,
            max_l,
        ).astype(np.float32)
        wave_freq = rng.uniform(1.1, 2.5, size=n_str).astype(np.float32) * math.pi
        wave_ph = rng.uniform(0.0, 2.0 * math.pi, size=n_str).astype(np.float32)
        wave_s = wave_a * rng.uniform(0.4, 1.4, size=n_str).astype(np.float32) * np.where(is_fly, 1.5, 1.0)
        z_arch = rng.uniform(0.005, 0.026, size=n_str).astype(np.float32)
        r_jit = rng.uniform(0.75, 1.30, size=n_str).astype(np.float32) * np.where(is_fly, 0.70, 1.0)

        pts = np.empty((n_str, n_pts_c, 3), dtype=np.float32)
        rads = np.empty((n_str, n_pts_c), dtype=np.float32)
        for ti, t in enumerate(ts):
            pull_t = (t ** 1.40) * pull
            xt = x0 * (1.0 - pull_t) + target_sc_x * pull_t
            xt += mid_fan * math.sin(float(t) * math.pi * 0.90)
            xt += wave_s * (t ** 1.15) * np.sin(wave_freq * t + wave_ph)
            xt = np.clip(xt, u_min_c, u_max_c)
            yt = y0 + (len_s - y0) * t
            zt = z0 + z_arch * math.sin(float(t) * math.pi * 0.85)
            pts[:, ti, 0] = xt
            pts[:, ti, 1] = yt
            pts[:, ti, 2] = zt
            # Gentle root entry taper (0.55->1.0 over first 12%) + silky continuous taper to gossamer tip!
            root_env = min(1.0, 0.55 + 0.45 * (t / 0.12))
            tip_env = (1.0 - t) ** 1.10
            rads[:, ti] = r_jit * root_env * (r_base * tip_env + r_tip * t)

        all_pts.append(pts)
        all_rads.append(rads)

    pts_cat = np.concatenate(all_pts, axis=0)
    rads_cat = np.concatenate(all_rads, axis=0)
    n_tot_c = len(pts_cat)

    cd = bpy.data.hair_curves.new("FurAtlasHairCurves")
    cd.add_curves([n_pts_c] * n_tot_c)
    cd.points.foreach_set("position", pts_cat.ravel())
    r_at = cd.attributes.new("radius", "FLOAT", "POINT")
    r_at.data.foreach_set("value", rads_cat.ravel())
    cd.materials.append(mat_h)
    hair_o = bpy.data.objects.new("FurAtlasHairCurves", cd)
    atlas_scene.collection.objects.link(hair_o)

    raw_out = os.path.join(TEX_DIR, "_fur_card_atlas_raw.png")
    atlas_scene.render.filepath = raw_out
    bpy.ops.render.render(write_still=True)

    # Straight-alpha edge dilation + smooth root/tip edge feathering so ZERO dark halos appear in GPU mipmaps!
    rgba = load_png_raw(raw_out)
    rgb = rgba[..., :3]
    alp = rgba[..., 3]
    valid_a = alp > 0.08
    assert valid_a.any(), "Cycles fur_card_atlas render produced empty alpha!"

    # Un-premultiply safely on semi-transparent edges (Cycles PNG saves straight alpha, verify range!)
    lum_v = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    p10_r, p50_r, p95_r = np.percentile(lum_v[valid_a], [10, 50, 95])
    # Calibrate silky neutral luminance range cleanly into [0.62..0.97] so coatTex tints accurately!
    gain = 0.94 / max(float(p95_r), 0.15)
    mono = np.clip(lum_v * gain, 0.0, 0.98)
    # Lift deepest internal shadows gently so cards never read muddy dark on white cats
    mono = np.where(valid_a, np.clip(0.28 + 0.72 * mono, 0.50, 0.98), 0.88)
    rgb_clean = np.stack([mono, mono, mono], axis=-1).astype(np.float32)

    # Dilate RGB color outward into transparent pixels -> ZERO dark mipmap fringes!
    rgb_dil, _ = dilate_uv_map(rgb_clean, valid_a, iters=18)

    # Apply subtle bottom-root alpha ramp (y in [0..0.06]) so card base ALWAYS dissolves smoothly into skin!
    ys_a = np.linspace(0.0, 1.0, 1024, dtype=np.float32)[:, None]
    root_fade = smoothstep(0.008, 0.075, ys_a)
    alp_clean = np.clip(alp * root_fade, 0.0, 1.0)

    atlas_fin = np.concatenate([np.clip(rgb_dil, 0.0, 0.98), alp_clean[..., None]], axis=-1)
    atlas_path = os.path.join(TEX_DIR, "fur_card_atlas.png")
    save_png(atlas_fin, atlas_path, colorspace="sRGB", alpha=True)
    if os.path.exists(raw_out):
        os.remove(raw_out)

    # Strict QA checks on all 4 columns (NO black hairs, NO vanished ear column!)
    med_rgb = float(np.median(atlas_fin[..., 0][alp_clean > 0.2]))
    assert med_rgb > 0.65, f"fur_card_atlas strands too dark: med_rgb={med_rgb:.3f}"
    col_stats = []
    for col in range(4):
        sub_a = alp_clean[:, col * 256 : (col + 1) * 256]
        cov = 100.0 * float((sub_a > 0.1).mean())
        ys_nz = np.where((sub_a > 0.1).any(axis=1))[0]
        y_hi = int(ys_nz.max()) if len(ys_nz) else 0
        col_stats.append(f"c{col}={cov:.1f}%(y<={y_hi})")
        assert cov >= 18.0 and y_hi >= 860, f"fur_card_atlas Col {col} sparse/truncated: cov={cov:.1f}%, y_hi={y_hi}"

    bpy.data.scenes.remove(atlas_scene)
    print(
        f"  Saved Cycles-baked {atlas_path} ({n_tot_c:,} real 3D curves, {time.time()-t_a0:.1f}s, "
        f"med_rgb={med_rgb:.3f}, {', '.join(col_stats)})",
        flush=True,
    )


# ==================================================================
# PART 2: 4 PUPIL-FREE HIGH-DETAIL RADIAL FIBROUS IRISES (512x512 PNG)
#         iris_blue.png, iris_copper.png, iris_gold.png, iris_emerald.png
#         ZERO baked black pupil! Fibers extend cleanly all the way to r=0!
# ==================================================================
def make_pupil_free_irises():
    t_i0 = time.time()
    print("[2/4] Generating 4 pupil-free 512x512 radial fibrous irises...", flush=True)
    size = 512
    rng = np.random.default_rng(202642)
    y, x = np.mgrid[-1.0:1.0:complex(0, size), -1.0:1.0:complex(0, size)].astype(np.float32)
    r = np.hypot(x, y)
    theta = np.arctan2(y, x)

    # Multi-scale periodic angular radial ciliary fibers (zero theta seam, continuous down to r=0!)
    fibers = np.zeros_like(r, dtype=np.float32)
    for freq, amp in [(19, 0.24), (37, 0.22), (67, 0.20), (113, 0.17), (181, 0.13), (277, 0.09)]:
        phase = float(rng.uniform(0.0, 2.0 * math.pi))
        twist = 0.038 * np.sin(r * float(rng.uniform(7.0, 16.0)) + float(rng.uniform(0.0, 6.28)))
        # Taper angular high-freq smoothly near r=0 to avoid aliasing at exact origin while keeping rich center!
        r_damp = smoothstep(0.0, 0.08 + freq * 0.0004, r)
        fibers += amp * (0.5 + 0.5 * np.sin(freq * (theta + twist) + phase)) * (0.35 + 0.65 * r_damp)
    fibers = (fibers - fibers.min()) / max(float(fibers.max() - fibers.min()), 1e-6)

    # Deep dark recessed stromal crypts & ciliary furrows
    crypts = np.zeros_like(r, dtype=np.float32)
    for freq, amp in [(23, 0.34), (47, 0.29), (89, 0.24), (157, 0.18)]:
        phase = float(rng.uniform(0.0, 2.0 * math.pi))
        twist = 0.055 * np.cos(r * float(rng.uniform(5.0, 13.0)) + float(rng.uniform(0.0, 6.28)))
        w = np.maximum(0.0, np.sin(freq * (theta + twist) + phase)) ** 3
        crypts += amp * w * smoothstep(0.03, 0.18, r)
    crypts = np.clip(crypts * 1.15, 0.0, 1.0)

    # Fine cellular melanin flecks (pure-NumPy multi-octave smooth noise)
    flecks = (
        0.45 * smooth_2d_noise(size, 18, 101)
        + 0.35 * smooth_2d_noise(size, 48, 202)
        + 0.20 * smooth_2d_noise(size, 128, 303)
    )

    # Organic wobbling collarette / sphincter ring around r ~ 0.44
    wobble = 0.036 * np.sin(7.0 * theta + 0.6) + 0.022 * np.sin(13.0 * theta + 2.1) + 0.014 * np.cos(23.0 * theta)
    collarette = np.exp(-(((r - (0.44 + wobble)) / 0.105) ** 2)).astype(np.float32)

    # Radial iris zone transitions (ZERO baked pupil, ZERO baked upper-lid shadow!)
    t_mid = smoothstep(0.16, 0.56, r)[..., None]
    t_out = smoothstep(0.54, 0.86, r)[..., None]
    t_lim = smoothstep(0.80, 0.96, r)[..., None]
    t_sclera = smoothstep(0.95, 1.00, r)[..., None]

    # 4 breed-accurate multi-hue feline palettes: (c_inner_collarette, c_mid, c_outer, c_collarette_hi, c_limbus)
    palettes = {
        "iris_blue": (
            (0.56, 0.85, 0.98),  # pale luminous ice-cyan inner ring
            (0.17, 0.53, 0.90),  # vivid sapphire-cerulean mid stroma
            (0.08, 0.29, 0.66),  # deep cobalt outer stroma
            (0.76, 0.95, 1.00),  # bright silky cyan collarette filaments
            (0.035, 0.085, 0.22),  # soft dark navy-slate limbal ring
        ),
        "iris_copper": (
            (0.95, 0.68, 0.20),  # warm glowing amber-gold inner collarette
            (0.86, 0.41, 0.08),  # deep burnished BSH/BLH copper mid stroma
            (0.56, 0.22, 0.04),  # rich burnt-sienna bronze outer
            (1.00, 0.84, 0.38),  # luminous golden-copper collarette threads
            (0.13, 0.055, 0.02), # dark espresso-bronze limbus
        ),
        "iris_gold": (
            (0.94, 0.82, 0.28),  # bright warm honey-chartreuse inner
            (0.88, 0.64, 0.14),  # luminous feline amber-gold mid
            (0.54, 0.42, 0.13),  # warm olive-amber outer perimeter
            (1.00, 0.92, 0.48),  # creamy-gold collarette filaments
            (0.13, 0.10, 0.04),  # dark olive-umber limbus
        ),
        "iris_emerald": (
            (0.64, 0.88, 0.44),  # glowing golden-chartreuse inner collarette
            (0.20, 0.72, 0.48),  # vivid feline emerald / sea-green mid
            (0.09, 0.44, 0.33),  # deep jade-teal outer stroma
            (0.78, 0.96, 0.64),  # bright seafoam-gold collarette filaments
            (0.035, 0.13, 0.10), # dark forest-slate limbus
        ),
    }

    for name, (ci, cm, co, chi, clim) in palettes.items():
        c_in = np.array(ci, dtype=np.float32)[None, None, :]
        c_md = np.array(cm, dtype=np.float32)[None, None, :]
        c_ot = np.array(co, dtype=np.float32)[None, None, :]
        c_hi = np.array(chi, dtype=np.float32)[None, None, :]
        c_lm = np.array(clim, dtype=np.float32)[None, None, :]

        col = c_in * (1.0 - t_mid) + c_md * t_mid
        col = col * (1.0 - t_out) + c_ot * t_out

        # Rich radial fiber threads + bright collarette + deep stromal crypts + melanin flecks
        col *= (0.74 + 0.50 * fibers[..., None])
        col += collarette[..., None] * (0.16 * (0.4 + 0.6 * fibers[..., None])) * (c_hi - col * 0.45)
        col *= (1.0 - 0.36 * crypts[..., None])
        col *= (0.84 + 0.32 * flecks[..., None])

        # Soft dark outer limbal ring & warm dark scleral rim
        col = col * (1.0 - t_lim) + c_lm * t_lim
        col = col * (1.0 - t_sclera) + (c_lm * 0.55) * t_sclera

        # Subtle unsharp mask for razor-crisp radial iris fibers!
        col = np.clip(col, 0.0, 1.0)
        for ch in range(3):
            blur = box_blur_2d(col[..., ch], r=1)
            col[..., ch] = np.clip(col[..., ch] + 0.45 * (col[..., ch] - blur), 0.0, 1.0)

        # Verify strictly PUPIL-FREE (bright iris fibers all the way through center r < 0.15!)
        center_lum = float((0.299 * col[..., 0] + 0.587 * col[..., 1] + 0.114 * col[..., 2])[r < 0.15].mean())
        assert center_lum > 0.25, f"{name} unexpectedly dark at center: {center_lum:.3f}"

        out_p = os.path.join(TEX_DIR, f"{name}.png")
        save_png(col, out_p, colorspace="sRGB", alpha=False)
        print(f"  Saved pupil-free {name}.png (center_lum={center_lum:.3f})", flush=True)
    print(f"  Finished 4 pupil-free irises in {time.time()-t_i0:.1f}s!", flush=True)


# ==================================================================
# PART 3: LOAD cat_v4_base.blend & GENERATE ALL 9 CORRECTED BREED COATS
#         Strict white cap <= 222 sRGB (<= 0.870)!
#         Crisp 3-5 mm anisotropic hair-feathered masks!
#         Zero dirty Voronoi chin dots! Exact CFA breed pigments!
# ==================================================================
bake_cycles_fur_card_atlas()
make_pupil_free_irises()

print("[3/4] Opening cat_v4_base.blend and synthesizing 9 corrected 1K breed coats...", flush=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT_DIR, "cat_v4_base.blend"))
with open(os.path.join(OUT_DIR, "v4_landmarks.json")) as f:
    LM = json.load(f)

cat_obj = bpy.data.objects["Cat_Body"]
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

eye_l = mathutils.Vector(LM["eye_L_pivot"])
eye_r = mathutils.Vector(LM["eye_R_pivot"])
eye_mid = mathutils.Vector(LM["eye_mid"])
nose = mathutils.Vector(LM["nose_tip"])
ear_l_base = mathutils.Vector(LM["ear_L_base"])
ear_l_tip = mathutils.Vector(LM["ear_L_tip"])
ear_r_base = mathutils.Vector(LM["ear_R_base"])
ear_r_tip = mathutils.Vector(LM["ear_R_tip"])
tail_pts = [mathutils.Vector(p) for p in LM["tail_pts"]]

# Load our real baked maps from Script 01!
TEX_W, TEX_H = 1024, 1024
flow_len_map = load_png_raw(os.path.join(TEX_DIR, "cat_flow_len_1k.png"), (TEX_W, TEX_H))
root_ao_map = load_png_raw(os.path.join(TEX_DIR, "cat_root_ao_1k.png"), (TEX_W, TEX_H))[..., 0]
clump_h_map = flow_len_map[..., 3]  # real 115k-curve + flow-aligned clump ridge height!

# Load 4K hero orange tabby texture cleanly at 1024x1024 for r=1 micro-grain & 04_ginger_tabby!
ref_tabby_4k = load_png_raw(os.path.join(CAND_A, "tex/albedo_orange_tabby_4k.png"), (TEX_W, TEX_H))[..., :3]
ref_lum = 0.299 * ref_tabby_4k[..., 0] + 0.587 * ref_tabby_4k[..., 1] + 0.114 * ref_tabby_4k[..., 2]
micro_hp = np.clip(ref_lum / np.maximum(box_blur_2d(ref_lum, r=1), 0.08), 0.87, 1.13)
micro_grain = 1.0 + (micro_hp - 1.0) * 0.58  # ultra-fine 1px photo hair grain, zero stripes!

# Rasterize exact Cat_Body 3D world position, normal, tangent frame, and _FURATTR onto 1024x1024 UV!
t_r0 = time.time()
cat_obj.data.calc_tangents(uvmap="UVMap")
n_polys = len(cat_obj.data.polygons)
n_loops = len(cat_obj.data.loops)
v_all = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.vertices.foreach_get("co", v_all)
v_all = v_all.reshape(-1, 3)

fa_all = np.empty(len(cat_obj.data.vertices) * 3, dtype=np.float32)
cat_obj.data.attributes["_FURATTR"].data.foreach_get("vector", fa_all)
fa_all = fa_all.reshape(-1, 3)

loop_vidx = np.empty(n_loops, dtype=np.int32)
cat_obj.data.loops.foreach_get("vertex_index", loop_vidx)
loop_uv = np.empty(n_loops * 2, dtype=np.float32)
cat_obj.data.uv_layers["UVMap"].data.foreach_get("uv", loop_uv)
loop_uv = loop_uv.reshape(n_polys, 3, 2)

loop_nrm = np.empty(n_loops * 3, dtype=np.float32)
cat_obj.data.loops.foreach_get("normal", loop_nrm)
loop_nrm = loop_nrm.reshape(n_polys, 3, 3)

loop_tan = np.empty(n_loops * 3, dtype=np.float32)
cat_obj.data.loops.foreach_get("tangent", loop_tan)
loop_tan = loop_tan.reshape(n_polys, 3, 3)

loop_bs = np.empty(n_loops, dtype=np.float32)
cat_obj.data.loops.foreach_get("bitangent_sign", loop_bs)
loop_bit = np.cross(loop_nrm, loop_tan) * loop_bs.reshape(n_polys, 3, 1)

tri_pos = v_all[loop_vidx.reshape(n_polys, 3)]
tri_fa = fa_all[loop_vidx.reshape(n_polys, 3)]

uv_pos = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_nrm = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_tan = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_bit = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_fa = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
uv_valid = np.zeros((TEX_H, TEX_W), dtype=bool)

px_uv = loop_uv.copy()
px_uv[..., 0] *= (TEX_W - 1)
px_uv[..., 1] *= (TEX_H - 1)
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
    gy, gx = y0 + iy, x0 + ix
    uv_pos[gy, gx] = w0c[:, None] * tri_pos[ti, 0] + w1c[:, None] * tri_pos[ti, 1] + w2c[:, None] * tri_pos[ti, 2]
    uv_nrm[gy, gx] = w0c[:, None] * loop_nrm[ti, 0] + w1c[:, None] * loop_nrm[ti, 1] + w2c[:, None] * loop_nrm[ti, 2]
    uv_tan[gy, gx] = w0c[:, None] * loop_tan[ti, 0] + w1c[:, None] * loop_tan[ti, 1] + w2c[:, None] * loop_tan[ti, 2]
    uv_bit[gy, gx] = w0c[:, None] * loop_bit[ti, 0] + w1c[:, None] * loop_bit[ti, 1] + w2c[:, None] * loop_bit[ti, 2]
    uv_fa[gy, gx] = w0c[:, None] * tri_fa[ti, 0] + w1c[:, None] * tri_fa[ti, 1] + w2c[:, None] * tri_fa[ti, 2]
    uv_valid[gy, gx] = True

uv_nrm[uv_valid] = norm3(uv_nrm[uv_valid])
t_v = uv_tan[uv_valid]
n_v = uv_nrm[uv_valid]
t_v = norm3(t_v - np.sum(t_v * n_v, axis=-1, keepdims=True) * n_v)
b_v = norm3(np.cross(n_v, t_v) * np.where(np.sum(np.cross(n_v, t_v) * uv_bit[uv_valid], axis=-1, keepdims=True) < 0.0, -1.0, 1.0))

# Reconstruct 3D world-space hair combing flow at every valid texel from cat_flow_len_1k.png!
fx_v = flow_len_map[uv_valid, 0] * 2.0 - 1.0
fy_v = flow_len_map[uv_valid, 1] * 2.0 - 1.0
F_v = norm3(fx_v[:, None] * t_v + fy_v[:, None] * b_v)
P_v = uv_pos[uv_valid]
N_v = uv_nrm[uv_valid]
ch_v = clump_h_map[uv_valid]
ao_v = root_ao_map[uv_valid]
wet_nose_v = uv_fa[uv_valid, 2]
ear_sss_v = uv_fa[uv_valid, 1]
print(f"  Rasterized 3D coat coordinates in {time.time()-t_r0:.2f}s", flush=True)

# Precompute crisp 3-5 mm ANISOTROPIC hair-feathered 3D coordinate perturbation!
# Displaces mask evaluation point strictly ALONG combed hair direction F_v by +/- 3.5 mm * combed_strand_height
# so every bicolor edge looks like real overlapping combed hairs (NEVER 22mm spray paint!)
P_f = P_v + F_v * ((ch_v - 0.5) * 0.0046)[:, None]

# Canonical exact & hair-feathered coordinates
px, py, pz = P_f[:, 0], P_f[:, 1], P_f[:, 2]
px_ex, py_ex, pz_ex = P_v[:, 0], P_v[:, 1], P_v[:, 2]

em = np.array(eye_mid[:], dtype=np.float32)
el_p = np.array(eye_l[:], dtype=np.float32)
er_p = np.array(eye_r[:], dtype=np.float32)
ns_p = np.array(nose[:], dtype=np.float32)

rel = P_f - em[None, :]
hx, hy, hz = rel[:, 0], -rel[:, 1], rel[:, 2]  # +hy = forward toward nose!
abs_hx = np.abs(hx)

rel_ex = P_v - em[None, :]
hx_ex, hy_ex, hz_ex = rel_ex[:, 0], -rel_ex[:, 1], rel_ex[:, 2]
abs_hx_ex = np.abs(hx_ex)

d_head = np.linalg.norm(rel, axis=1)
d_head_ex = np.linalg.norm(rel_ex, axis=1)
d_nose = np.linalg.norm(P_v - ns_p[None, :], axis=1)
d_el = np.linalg.norm(P_v - el_p[None, :], axis=1)
d_er = np.linalg.norm(P_v - er_p[None, :], axis=1)
d_eye_min = np.minimum(d_el, d_er)

ear_z_lo = float(min(ear_l_base.z, ear_r_base.z))
ear_z_hi = float(max(ear_l_tip.z, ear_r_tip.z))
ear_z_mid = 0.5 * (ear_z_lo + ear_z_hi)
ear_mid_x = 0.5 * (abs(ear_l_base.x) + abs(ear_r_base.x))

# Clean inner-ear pink skin mask (strictly inside concave front ear bowl!)
in_ear = (
    smoothstep(ear_z_lo - 0.004, ear_z_mid - 0.003, pz_ex)
    * smoothstep(ear_z_hi - 0.002, ear_z_mid + 0.005, pz_ex)
    * smoothstep(-0.020, 0.005, hy_ex)
    * smoothstep(0.017, 0.004, np.abs(abs_hx_ex - ear_mid_x))
    * smoothstep(-0.15, 0.35, -N_v[:, 1])  # strictly front-facing inner concha!
)
in_ear = np.clip(in_ear, 0.0, 1.0)

# Outer ear mask (both ears above skull base)
ear_outer_m = smoothstep(ear_z_lo - 0.006, ear_z_lo + 0.008, pz) * smoothstep(eye_mid.y + 0.092, eye_mid.y + 0.052, py)

# Tail mask (crisp hair-feathered 4mm root transition!)
tail_m = smoothstep(0.140, 0.162, py) * smoothstep(0.248, 0.272, pz)

# Anatomical nose shield + comma nostrils + philtrum + clean neutral mouth crease (NO dirty Voronoi chin dots!)
rel_ns = P_v - ns_p[None, :]
# Comma-shaped dark nostril slits angled ~36 deg outward/upward!
nl_c = np.array([+0.0034, +0.0014, -0.0010], dtype=np.float32)
nr_c = np.array([-0.0034, +0.0014, -0.0010], dtype=np.float32)
# Elongated rotated nostril coordinates
def comma_nostril_dist(rel_p, c, side):
    d = rel_p - c[None, :]
    ang = math.radians(36.0) * side
    ca, sa = math.cos(ang), math.sin(ang)
    u = d[:, 0] * ca + d[:, 2] * sa
    v = -d[:, 0] * sa + d[:, 2] * ca
    # Elliptical comma slit (longer along u, crisp narrow along v)
    return np.sqrt((u / 0.0020) ** 2 + (v / 0.0011) ** 2 + (d[:, 1] / 0.0032) ** 2)


nostril_m = np.maximum(
    1.0 - smoothstep(0.70, 1.18, comma_nostril_dist(rel_ns, nl_c, +1.0)),
    1.0 - smoothstep(0.70, 1.18, comma_nostril_dist(rel_ns, nr_c, -1.0)),
)

# Subtle crisp vertical philtrum + neutral feline lip crease (NOT oversized smiling cartoon black mouth!)
phil_m = (
    (1.0 - smoothstep(0.0008, 0.0022, np.abs(rel_ns[:, 0])))
    * smoothstep(-0.0155, -0.0125, rel_ns[:, 2])
    * (1.0 - smoothstep(-0.0045, -0.0020, rel_ns[:, 2]))
    * (1.0 - smoothstep(0.008, 0.014, rel_ns[:, 1]))
)
mouth_m = (
    (1.0 - smoothstep(0.0010, 0.0028, np.abs(rel_ns[:, 2] + 0.0145 - 0.14 * np.abs(rel_ns[:, 0]))))
    * (1.0 - smoothstep(0.009, 0.015, np.abs(rel_ns[:, 0])))
    * (1.0 - smoothstep(0.008, 0.015, rel_ns[:, 1]))
)
lip_crease = np.clip(np.maximum(phil_m * 0.75, mouth_m * 0.65), 0.0, 1.0)

# Nose leather core + thin outer outline border (for black-rimmed brick-red noses on Chinchilla & Golden Tabby!)
nose_core = smoothstep(0.32, 0.72, wet_nose_v)
nose_outline = smoothstep(0.08, 0.36, wet_nose_v) * (1.0 - smoothstep(0.55, 0.82, wet_nose_v))

# Eye rim mask (tight anatomical margin, NEVER huge painted clown circle!)
eye_ao_soft = 1.0 - smoothstep(0.0122, 0.0168, d_eye_min)
eye_kohl = 1.0 - smoothstep(0.0116, 0.0138, d_eye_min)

# Multi-scale 3D mackerel tabby stripes + forehead M + leg bracelets (for Golden Tabby & subtle BLH ghost tabby!)
def make_mackerel_pattern():
    # Vertical rib-cage mackerel bars wrapping flanks smoothly + dorsal spine stripe + tail rings + forehead M!
    y_warp = py + 0.010 * np.sin(pz * 36.0) + 0.006 * np.sin(px * 45.0)
    ribs = 0.5 + 0.5 * np.sin(y_warp * 165.0 + 0.7 * np.sin(pz * 55.0))
    ribs = np.power(ribs, 1.8)
    # Dorsal spine stripe along X=0 on back/tail
    dorsal = (1.0 - smoothstep(0.008, 0.026, np.abs(px))) * smoothstep(-0.08, 0.02, py) * smoothstep(0.22, 0.28, pz)
    # Forehead M scarab above eyes
    m_zone = (
        smoothstep(0.010, 0.022, hz)
        * (1.0 - smoothstep(0.044, 0.058, hz))
        * (1.0 - smoothstep(0.026, 0.040, abs_hx))
        * smoothstep(-0.020, 0.010, hy)
    )
    m_bars = (
        np.exp(-((abs_hx - 0.004) / 0.0032) ** 2)
        + np.exp(-((abs_hx - 0.014) / 0.0034) ** 2)
        + np.exp(-((abs_hx - 0.024) / 0.0034) ** 2)
    )
    forehead_m = np.clip(m_zone * m_bars, 0.0, 1.0)
    # Horizontal cheek mascara lines sweeping out from eye corners
    cheek_m = (
        smoothstep(0.024, 0.036, abs_hx)
        * (1.0 - smoothstep(0.056, 0.068, abs_hx))
        * (1.0 - smoothstep(0.022, 0.034, np.abs(hz + 0.008)))
        * (0.5 + 0.5 * np.sin((hz + 0.008 - 0.25 * (abs_hx - 0.028)) * 520.0)) ** 3
    )
    # Tail rings
    tail_rings = tail_m * (0.5 + 0.5 * np.sin((py + 0.9 * pz) * 145.0)) ** 2.2
    # Leg bracelets
    leg_rings = (1.0 - smoothstep(0.05, 0.17, pz)) * (0.5 + 0.5 * np.sin(pz * 185.0)) ** 2.2
    # Blend smoothly across body
    body_only = smoothstep(0.10, 0.18, pz) * smoothstep(-0.14, -0.06, py) * (1.0 - tail_m)
    pat = np.maximum.reduce([
        ribs * body_only * 0.85,
        dorsal * 0.95,
        forehead_m * 0.92,
        cheek_m * 0.72,
        tail_rings * 0.92,
        leg_rings * 0.65,
    ])
    return np.clip(pat, 0.0, 1.0)


mackerel_pat = make_mackerel_pattern()

# STRICT PBR WHITE CAP HELPER (<= 222 sRGB / 0.870588!)
WHITE_CAP = 221.5 / 255.0  # guarantees u8 max <= 222 after rounding!


def apply_coat_finish(rgb_v, coat_id, white_cap=WHITE_CAP, hair_contrast=0.085, ao_bake_mix=0.22):
    """Apply combed warm-ivory vs cool-shadow hair variation, r=1 photo grain, subtle root AO, strict white cap <=222 sRGB, and 18px UV dilation."""
    # Combed hair ridge shading: sunlit crests shift slightly warm, troughs shift gently cool-neutral (NO chalk!)
    # ch_v in [0..1] from real 115k curves + flow-aligned clumps
    c_delta = (ch_v - 0.5) * 2.0  # [-1..+1]
    warm_cool = np.stack([
        1.0 + hair_contrast * c_delta + 0.010 * c_delta,
        1.0 + hair_contrast * c_delta,
        1.0 + hair_contrast * c_delta - 0.014 * c_delta,
    ], axis=-1)
    # Keep wet nose smooth (no fur streak contrast on nose leather!)
    wc_mix = warm_cool * (1.0 - wet_nose_v[:, None]) + wet_nose_v[:, None]
    out_v = rgb_v * wc_mix

    # Subtle cavity/root AO tint baked lightly into albedo (22% strength so bright white cats look sculpted
    # even in flat viewers, while full dynamic cat_root_ao_1k drives deep shader AO!)
    ao_mul = (1.0 - ao_bake_mix) + ao_bake_mix * ao_v
    # Slight cool slate tint inside deep white shadows (realistic bounce lighting on white fur!)
    ao_rgb = np.stack([ao_mul * 0.992, ao_mul * 0.996, np.minimum(1.0, ao_mul * 1.012)], axis=-1)
    out_v = out_v * ao_rgb

    # Write into 1024x1024 image, multiply ultra-fine r=1 hair micro-grain, enforce STRICT <= 222 sRGB cap, and dilate 18px!
    img = np.zeros((TEX_H, TEX_W, 3), dtype=np.float32)
    img[uv_valid] = out_v
    # Micro-grain only outside nose leather
    mg_grid = np.ones((TEX_H, TEX_W), dtype=np.float32)
    mg_grid[uv_valid] = 1.0 + (micro_grain[uv_valid] - 1.0) * (1.0 - wet_nose_v)
    img *= mg_grid[..., None]

    # Soft knee compression above 0.80 -> strictly capped <= 222/255 sRGB (NEVER blown 254-255 chalk!)
    # Smoothly compresses [0.78..1.15] -> [0.78..white_cap] preserving local highlight micro-contrast!
    knee = 0.78
    over = np.maximum(img - knee, 0.0)
    span = white_cap - knee
    img = np.where(img > knee, knee + span * (1.0 - np.exp(-over / max(span * 1.15, 1e-4))), img)
    img = np.clip(img, 0.0, white_cap)

    img_dil, _ = dilate_uv_map(img, uv_valid, iters=36)
    img_dil = np.clip(img_dil, 0.0, white_cap)

    out_p = os.path.join(TEX_DIR, f"{coat_id}.png")
    save_png(img_dil, out_p, colorspace="sRGB", alpha=False)

    # Verify exact sRGB u8 percentiles on valid body texels!
    u8 = np.rint(img_dil[uv_valid] * 255.0).astype(np.uint8)
    p10, p50, p90, p99, mx = np.percentile(u8, [10, 50, 90, 99, 100])
    assert mx <= 222, f"{coat_id} exceeded white cap 222 sRGB: max={mx}!"
    print(f"  Baked {coat_id}.png -> sRGB p10={p10:.0f}, p50={p50:.0f}, p90={p90:.0f}, p99={p99:.0f}, max={mx:.0f} (<=222!)", flush=True)
    return img_dil


def mix3(a, b, fac):
    f = np.clip(fac, 0.0, 1.0)[..., None]
    return a * (1.0 - f) + b * f


def apply_face_features(rgb, c_nose, c_ear_in, c_eye_rim, eye_rim_str=0.65, eye_ao_str=0.25, c_lip=(0.14, 0.09, 0.09), nose_outline_col=None, inner_ear_str=0.62):
    """Apply clean anatomical inner-ear blush, breed-correct eye rim, crisp lip crease, triangular nose shield & comma nostrils."""
    # Inner ear skin blush
    rgb = mix3(rgb, np.array(c_ear_in, dtype=np.float32), in_ear * inner_ear_str)
    # Soft orbital depth shadow + breed-specific eye waterline (NO universal black raccoon ring!)
    if eye_ao_str > 0.0:
        rgb = mix3(rgb, np.array(c_eye_rim, dtype=np.float32) * 1.45, eye_ao_soft * eye_ao_str)
    if eye_rim_str > 0.0:
        rgb = mix3(rgb, np.array(c_eye_rim, dtype=np.float32), eye_kohl * eye_rim_str)
    # Crisp philtrum & subtle neutral lip line
    rgb = mix3(rgb, np.array(c_lip, dtype=np.float32), lip_crease * 0.55)
    # Optional crisp dark outline around nose leather (Silver Chinchilla & Golden Tabby!)
    if nose_outline_col is not None:
        rgb = mix3(rgb, np.array(nose_outline_col, dtype=np.float32), nose_outline * 0.92)
    # Triangular rhinarium leather + dark angled comma nostrils
    rgb = mix3(rgb, np.array(c_nose, dtype=np.float32), nose_core)
    rgb = mix3(rgb, np.array([0.055, 0.024, 0.024], dtype=np.float32), nostril_m * 0.92)
    return rgb


# --- 1) 01_ragdoll: Warm ivory-cream body, rich seal-brown saddle/ears/tail/V-mask, pale pink nose ---
def build_01_ragdoll():
    c_ivory = np.array([0.835, 0.800, 0.752], dtype=np.float32)
    c_saddle = np.array([0.46, 0.34, 0.25], dtype=np.float32)   # rich warm seal-fawn-brown saddle
    c_seal = np.array([0.145, 0.095, 0.068], dtype=np.float32)  # deep seal chocolate points/mask/ears/tail
    rgb = np.broadcast_to(c_ivory, P_v.shape).copy()

    # Crisp CFA symmetrical inverted-V white blaze starting between eyes, NOT extending past outer eye corners!
    v_drop = np.maximum(0.014 - hz, 0.0)
    v_half_w = 0.005 + 1.05 * v_drop
    # Tight 4.5 mm hair-feathered boundary!
    outside_v = smoothstep(-0.0022, +0.0025, abs_hx - v_half_w)
    above_v = smoothstep(0.012, 0.019, hz)
    back_head = smoothstep(0.008, -0.010, hy)
    head_zone = smoothstep(0.106, 0.072, d_head) * smoothstep(-0.022, -0.006, hz)
    rag_mask = np.clip(head_zone * np.maximum.reduce([outside_v, above_v, back_head]), 0.0, 1.0)

    # Dorsal saddle (warm fawn-brown over back/upper flanks, keeping white chest/belly/legs!)
    saddle_y = smoothstep(-0.095, -0.035, py) * smoothstep(0.205, 0.145, py)
    saddle_z = smoothstep(0.185, 0.240, pz)
    saddle_m = np.clip(saddle_y * saddle_z, 0.0, 1.0)

    rgb = mix3(rgb, c_saddle, saddle_m * 0.88)
    rgb = mix3(rgb, c_seal, np.maximum(tail_m, ear_outer_m))
    rgb = mix3(rgb, c_seal, rag_mask)
    rgb = apply_face_features(
        rgb,
        c_nose=(0.82, 0.56, 0.60),       # pale baby pink nose!
        c_ear_in=(0.76, 0.58, 0.56),
        c_eye_rim=(0.13, 0.085, 0.065),  # rich seal waterline inside seal mask
        eye_rim_str=0.72,
        eye_ao_str=0.25,
        c_lip=(0.56, 0.38, 0.40),        # soft pink lip inside white muzzle
        inner_ear_str=0.50,
    )
    apply_coat_finish(rgb, "01_ragdoll", hair_contrast=0.080)


# --- 2) 02_bsh_blue_white: Cool plush slate-blue & soft ivory-white bicolor, clean V-blaze, smoky mauve-pink nose ---
def build_02_bsh_blue_white():
    c_white = np.array([0.825, 0.818, 0.805], dtype=np.float32)
    c_blue_mid = np.array([0.32, 0.355, 0.415], dtype=np.float32)  # true plush matte slate-blue (NOT pastel!)
    c_blue_dk = np.array([0.24, 0.275, 0.335], dtype=np.float32)
    rgb = np.broadcast_to(c_white, P_v.shape).copy()

    # Tight crisp BSH bicolor inverted-V starting right between eyes, widening cleanly past whisker pads to bib/belly/paws!
    v_drop = np.maximum(0.011 - hz, 0.0)
    v_half_w = 0.004 + 1.18 * v_drop
    # Razor-crisp 3.8 mm hair-feathered bicolor edge!
    outside_v = smoothstep(-0.0019, +0.0020, abs_hx - v_half_w)
    above_v = smoothstep(0.010, 0.016, hz)
    back_head = smoothstep(0.006, -0.010, hy)
    head_cap = smoothstep(0.112, 0.082, d_head) * smoothstep(-0.020, -0.004, hz)
    face_blue = np.clip(head_cap * np.maximum.reduce([outside_v, above_v, back_head]), 0.0, 1.0)

    # Full plush slate-blue mantle across back, flanks, upper thighs, crown, ears, and tail; crisp white chest/belly/lower legs!
    body_blue = smoothstep(-0.115, -0.075, py) * smoothstep(0.145, 0.172, pz)
    # Slight lower-hip dip on hind flanks while keeping all 4 lower legs & paws clean ivory-white!
    hip_blue = smoothstep(0.055, 0.095, py) * smoothstep(0.095, 0.125, pz) * smoothstep(0.028, 0.048, np.abs(px))
    blue_mask = np.clip(np.maximum.reduce([face_blue, body_blue, hip_blue, ear_outer_m, tail_m]), 0.0, 1.0)

    # Subtle rich dorsal plush shading inside slate-blue coat
    c_blue_shaded = mix3(c_blue_mid, c_blue_dk, smoothstep(0.18, 0.34, pz) * 0.55 + (1.0 - ch_v) * 0.25)
    rgb = mix3(rgb, c_blue_shaded, blue_mask)
    rgb = apply_face_features(
        rgb,
        c_nose=(0.68, 0.50, 0.55),       # smoky mauve-pink nose!
        c_ear_in=(0.72, 0.58, 0.59),
        c_eye_rim=(0.34, 0.32, 0.36),    # soft smoky slate/mauve margin (NO harsh black ring!)
        eye_rim_str=0.55,
        eye_ao_str=0.18,
        c_lip=(0.55, 0.42, 0.44),
        inner_ear_str=0.58,
    )
    apply_coat_finish(rgb, "02_bsh_blue_white", hair_contrast=0.088)


# --- 3) 03_blh_cream_white: Soft luminous champagne cream & ivory-white (NOT muddy tan!), pink nose ---
def build_03_blh_cream_white():
    c_white = np.array([0.840, 0.822, 0.790], dtype=np.float32)
    c_cream_lt = np.array([0.820, 0.705, 0.540], dtype=np.float32)  # soft luminous champagne cream!
    c_cream_sh = np.array([0.740, 0.605, 0.435], dtype=np.float32)  # warm apricot-cream shadow depth
    rgb = np.broadcast_to(c_white, P_v.shape).copy()

    # Soft champagne bicolor mask (broad white ruff/bib/belly/paws, crisp 4mm hair-feathered V-blaze)
    v_drop = np.maximum(0.015 - hz, 0.0)
    v_half_w = 0.005 + 1.25 * v_drop
    outside_v = smoothstep(-0.0020, +0.0022, abs_hx - v_half_w)
    above_v = smoothstep(0.014, 0.020, hz)
    back_head = smoothstep(0.005, -0.012, hy)
    head_cap = smoothstep(0.110, 0.080, d_head) * smoothstep(-0.018, -0.002, hz)
    face_cr = np.clip(head_cap * np.maximum.reduce([outside_v, above_v, back_head]), 0.0, 1.0)

    saddle_cr = smoothstep(-0.105, -0.055, py) * smoothstep(0.158, 0.192, pz)
    cream_mask = np.clip(np.maximum.reduce([face_cr, saddle_cr, ear_outer_m, tail_m]), 0.0, 1.0)

    # Subtle ~10% soft ghost-tabby champagne cream modulation
    c_cream = mix3(c_cream_lt, c_cream_sh, mackerel_pat * 0.32 + (1.0 - ch_v) * 0.28)
    rgb = mix3(rgb, c_cream, cream_mask)
    rgb = apply_face_features(
        rgb,
        c_nose=(0.82, 0.56, 0.58),       # soft pink nose!
        c_ear_in=(0.80, 0.63, 0.60),
        c_eye_rim=(0.66, 0.48, 0.46),    # soft dusty-rose/pink lids (NO dark black eyeliner!)
        eye_rim_str=0.45,
        eye_ao_str=0.14,
        c_lip=(0.64, 0.46, 0.46),
        inner_ear_str=0.58,
    )
    apply_coat_finish(rgb, "03_blh_cream_white", hair_contrast=0.078)


# --- 4) 04_ginger_tabby: Crisp 4K hero tabby photo preserved + warm balance, white chest/paws, <=222 cap, zero UV seams ---
def build_04_ginger_tabby():
    arr = ref_tabby_4k.copy()
    # Gentle warm ginger richness boost on orange areas while keeping crisp clean white chest/paws <= 222!
    sat = np.max(arr, axis=-1) - np.min(arr, axis=-1)
    is_orange = smoothstep(0.08, 0.24, sat)[..., None]
    # Boost warm honey-ginger saturation cleanly without clipping
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])[..., None]
    warm_arr = np.clip(lum + (arr - lum) * 1.12, 0.0, 1.0)
    warm_arr[..., 0] = np.clip(warm_arr[..., 0] * 1.03, 0.0, 1.0)
    warm_arr[..., 1] = np.clip(warm_arr[..., 1] * 0.99, 0.0, 1.0)
    arr = arr * (1.0 - is_orange) + warm_arr * is_orange

    rgb_v = arr[uv_valid]
    # Clean anatomical terracotta-pink nose leather & subtle rust-brown waterline on top of photo!
    rgb_v = mix3(rgb_v, np.array([0.30, 0.15, 0.09], dtype=np.float32), eye_kohl * 0.55)
    rgb_v = mix3(rgb_v, np.array([0.78, 0.46, 0.42], dtype=np.float32), nose_core * 0.72)
    rgb_v = mix3(rgb_v, np.array([0.07, 0.03, 0.025], dtype=np.float32), nostril_m * 0.85)
    # Minimal extra hair contrast since photo already has real fur micro-texture!
    apply_coat_finish(rgb_v, "04_ginger_tabby", hair_contrast=0.030, ao_bake_mix=0.14)


# --- 5) 05_persian_oddeye: PURE SNOW-WHITE coat (<=222 sRGB), NO grey tail, NO black eyeliner, pale rose-pink lids & pink nose! ---
def build_05_persian_oddeye():
    # Pure luminous snow-white base with rich sunlit warm-ivory vs soft cool pearl-cloud depth (ZERO grey tail!)
    c_snow_hi = np.array([0.842, 0.834, 0.818], dtype=np.float32)  # sunlit warm ivory crest
    c_snow_lo = np.array([0.742, 0.750, 0.768], dtype=np.float32)  # soft cool pearl-slate shadow trough
    # Sculpted cloud depth from normal up-component + real clump height (ZERO flat chalk!)
    up_shade = smoothstep(-0.45, 0.75, N_v[:, 2])
    cloud_fac = np.clip(0.55 * up_shade + 0.45 * ch_v, 0.0, 1.0)
    rgb = mix3(c_snow_lo, c_snow_hi, cloud_fac)

    # STRICTLY ZERO grey tail, ZERO grey ear tips, ZERO black eyeliner!
    rgb = apply_face_features(
        rgb,
        c_nose=(0.82, 0.53, 0.55),       # delicate rose-coral pink nose!
        c_ear_in=(0.83, 0.65, 0.64),     # translucent peach-pink inner ear!
        c_eye_rim=(0.76, 0.56, 0.58),    # delicate pale rose-pink lids (NO black eyeliner!)
        eye_rim_str=0.52,
        eye_ao_str=0.10,
        c_lip=(0.74, 0.56, 0.57),        # soft rose lip crease
        inner_ear_str=0.68,
    )
    img_p = apply_coat_finish(rgb, "05_persian_oddeye", hair_contrast=0.072, ao_bake_mix=0.26)
    # Explicit QA gate: verify tail is pure snow-white (NOT grey!)
    tail_pixels = img_p[uv_valid][tail_m > 0.7]
    tail_med_u8 = float(np.median(tail_pixels) * 255.0)
    assert tail_med_u8 > 165.0, f"05_persian_oddeye tail too dark ({tail_med_u8:.1f})!"
    print(f"    [QA 05_persian_oddeye] Pure white tail verified: median={tail_med_u8:.1f} sRGB (zero grey tail!)", flush=True)


# --- 6) 06_golden_tabby: Warm honey-gold undercoat + crisp dark tipped mackerel shading + BLACK KOHL eye rim + brick-pink nose ---
def build_06_golden_tabby():
    c_pale_cream = np.array([0.835, 0.778, 0.665], dtype=np.float32)  # warm pale cream chin/bib/belly
    c_honey_gold = np.array([0.815, 0.655, 0.395], dtype=np.float32)  # warm luminous honey-apricot undercoat
    c_deep_gold = np.array([0.675, 0.485, 0.245], dtype=np.float32)   # rich warm golden-ochre mid
    c_seal_tip = np.array([0.135, 0.105, 0.082], dtype=np.float32)    # crisp dark seal-charcoal hair tipping!

    # Warm honey-gold upper body vs pale luminous cream chin/chest bib/belly/inner thighs
    belly_bib = np.clip(
        np.maximum(
            smoothstep(0.185, 0.125, pz) * smoothstep(0.055, 0.015, np.abs(px)),
            smoothstep(-0.010, -0.032, hz) * smoothstep(0.048, 0.022, abs_hx) * smoothstep(0.095, 0.055, d_head),
        ),
        0.0,
        1.0,
    )
    chest_bib = smoothstep(-0.035, -0.095, py) * smoothstep(0.295, 0.245, pz) * smoothstep(0.115, 0.165, pz) * smoothstep(0.055, 0.025, np.abs(px))
    light_zone = np.clip(np.maximum(belly_bib, chest_bib * 0.85), 0.0, 1.0)

    base_gold = mix3(c_honey_gold, c_deep_gold, smoothstep(0.15, 0.32, pz) * 0.65)
    rgb = mix3(base_gold, c_pale_cream, light_zone)

    # Crisp dark tipped mackerel shading along back, flanks, crown, ears, legs, and tail (driven by clump_h hair tips!)
    dorsal_cov = smoothstep(0.125, 0.245, pz) * (1.0 - light_zone * 0.92)
    tip_strands = np.clip((0.35 + 0.65 * ch_v) * (0.40 * dorsal_cov + 0.78 * mackerel_pat * (1.0 - light_zone * 0.85)), 0.0, 1.0)
    # Darken ear outer rims and tail tip naturally
    ear_rim_dk = ear_outer_m * (1.0 - in_ear) * 0.52
    tail_tip_dk = tail_m * smoothstep(0.36, 0.47, pz) * 0.68
    tip_mask = np.clip(np.maximum.reduce([tip_strands * 0.76, ear_rim_dk, tail_tip_dk]), 0.0, 0.88)

    rgb = mix3(rgb, c_seal_tip, tip_mask)
    rgb = apply_face_features(
        rgb,
        c_nose=(0.76, 0.42, 0.39),       # brick-pink nose!
        c_ear_in=(0.78, 0.62, 0.56),
        c_eye_rim=(0.055, 0.052, 0.058), # CRISP BLACK KOHL EYE RIM!
        eye_rim_str=0.96,
        eye_ao_str=0.35,
        c_lip=(0.075, 0.068, 0.068),     # black-lined lip
        nose_outline_col=(0.075, 0.065, 0.065),  # crisp dark nose rim!
        inner_ear_str=0.56,
    )
    apply_coat_finish(rgb, "06_golden_tabby", hair_contrast=0.075)


# --- 7) 07_tuxedo_longhair: Lustrous deep blue-black + ASYMMETRIC white blaze/bib/mittens + dark charcoal nose ---
def build_07_tuxedo_longhair():
    # Lustrous deep blue-black (NOT flat #000000 void!) with cool slate-indigo hair highlight sheen
    c_blk_lo = np.array([0.078, 0.088, 0.112], dtype=np.float32)
    c_blk_hi = np.array([0.145, 0.162, 0.205], dtype=np.float32)
    c_white = np.array([0.835, 0.828, 0.818], dtype=np.float32)

    rgb = mix3(c_blk_lo, c_blk_hi, np.clip(0.55 * ch_v + 0.45 * smoothstep(-0.2, 0.85, N_v[:, 2]), 0.0, 1.0))

    # UNIQUE ASYMMETRIC TUXEDO WHITE MARKINGS (completely distinct from Ragdoll/BSH symmetric V!):
    # 1) Asymmetric white chin & lower muzzle + charming off-center blaze curving up cat's LEFT (+X) side of nose!
    chin_muzzle = (
        smoothstep(0.082, 0.052, d_head)
        * smoothstep(-0.008, -0.020, hz)
        * smoothstep(0.036, 0.024, np.abs(hx - 0.003))  # subtly skewed right/left!
        * smoothstep(-0.012, 0.006, hy)
    )
    # Charming asymmetric blaze curving up from left whisker pad past left side of nose bridge
    blaze_cx = 0.0055 + 0.18 * np.maximum(hz + 0.022, 0.0)
    asym_blaze = (
        smoothstep(0.076, 0.048, d_head)
        * smoothstep(0.014, 0.007, np.abs(hx - blaze_cx))
        * smoothstep(-0.030, -0.020, hz)
        * smoothstep(0.010, -0.002, hz)
        * smoothstep(0.002, 0.018, hy)
    )
    # 2) Crisp pure white tuxedo chest bib / shirt front + narrow belly stripe
    tux_bib = (
        smoothstep(-0.038, -0.068, py)
        * smoothstep(0.300, 0.275, pz)
        * smoothstep(0.115, 0.145, pz)
        * smoothstep(0.044, 0.032, np.abs(px))
    )
    belly_stripe = (
        smoothstep(0.158, 0.132, pz)
        * smoothstep(0.030, 0.018, np.abs(px))
        * smoothstep(-0.095, -0.060, py)
        * smoothstep(0.125, 0.085, py)
    )
    # 3) Crisp hair-feathered white mittens/socks on all 4 paws (slightly taller on hind boots!)
    paw_cut_z = np.where(py > 0.0, 0.068, 0.052)
    mittens = smoothstep(paw_cut_z + 0.0035, paw_cut_z - 0.0035, pz)

    white_m = np.clip(np.maximum.reduce([chin_muzzle, asym_blaze, tux_bib, belly_stripe, mittens]), 0.0, 1.0)
    rgb = mix3(rgb, c_white, white_m)
    rgb = apply_face_features(
        rgb,
        c_nose=(0.11, 0.11, 0.13),       # dark charcoal/black velvet nose!
        c_ear_in=(0.48, 0.42, 0.45),     # dark muted ear interior with pale wisps
        c_eye_rim=(0.06, 0.065, 0.08),
        eye_rim_str=0.72,
        eye_ao_str=0.22,
        c_lip=(0.10, 0.10, 0.12),
        inner_ear_str=0.45,
    )
    apply_coat_finish(rgb, "07_tuxedo_longhair", hair_contrast=0.095)


# --- 8) 08_silver_chinchilla: Luminous silver-white + 1/8 charcoal hair tipping + CRISP BLACK KOHL eye rim + BRICK-RED BLACK-RIMMED nose! ---
def build_08_silver_chinchilla():
    c_silver_white = np.array([0.840, 0.842, 0.850], dtype=np.float32)  # pure luminous silver-white undercoat
    c_pewter_tip = np.array([0.155, 0.165, 0.185], dtype=np.float32)    # crisp 1/8 charcoal-black hair tips!
    rgb = np.broadcast_to(c_silver_white, P_v.shape).copy()

    # Pure tipped-free snow white on chin, chest ruff/bib, belly, inner thighs, and underside of tail!
    pure_white_zone = np.clip(
        np.maximum.reduce([
            smoothstep(0.165, 0.115, pz) * smoothstep(0.060, 0.020, np.abs(px)),   # belly
            smoothstep(-0.045, -0.095, py) * smoothstep(0.285, 0.245, pz) * smoothstep(0.055, 0.022, np.abs(px)),  # chest ruff
            smoothstep(-0.008, -0.026, hz) * smoothstep(0.046, 0.020, abs_hx) * smoothstep(0.095, 0.060, d_head),  # chin/muzzle
            tail_m * smoothstep(0.10, -0.45, N_v[:, 2]),  # tail underside!
        ]),
        0.0,
        1.0,
    )

    # 1/8 charcoal hair tipping on back, flanks, crown, upper outer legs, ear rims, and tail top!
    # Uses crisp high-frequency directional strand peaks (ch_v > 0.56) so it sparkles as individual tipped hairs, NOT flat grey!
    dorsal_zone = np.clip(
        np.maximum.reduce([
            smoothstep(0.145, 0.255, pz) * smoothstep(-0.14, -0.05, py) * (1.0 - tail_m),  # back & upper flanks
            smoothstep(0.005, 0.032, hz) * smoothstep(0.105, 0.065, d_head),               # head crown
            ear_outer_m * (1.0 - in_ear) * 0.90,                                           # ear backs & rims
            tail_m * smoothstep(-0.10, 0.45, N_v[:, 2]),                                   # tail dorsal plume
            (1.0 - smoothstep(0.05, 0.17, pz)) * smoothstep(0.035, 0.060, np.abs(px)) * 0.45,  # outer leg dusting
        ]),
        0.0,
        1.0,
    ) * (1.0 - pure_white_zone)

    # Crisp 1/8 fine strand tipping (peaked on individual hair crests + faint forehead M)
    strand_tip = smoothstep(0.32, 0.88, ch_v) ** 1.35
    tip_amt = np.clip(dorsal_zone * (0.14 + 0.54 * strand_tip + 0.18 * mackerel_pat), 0.0, 0.68)
    rgb = mix3(rgb, c_pewter_tip, tip_amt)

    rgb = apply_face_features(
        rgb,
        c_nose=(0.74, 0.39, 0.37),       # BRICK-RED nose core!
        c_ear_in=(0.81, 0.65, 0.65),     # pale rosy-silver inner ear
        c_eye_rim=(0.045, 0.048, 0.056), # CRISP JET-BLACK KOHL EYE RIM!
        eye_rim_str=0.98,
        eye_ao_str=0.32,
        c_lip=(0.065, 0.070, 0.080),     # crisp dark pencil lip line
        nose_outline_col=(0.055, 0.060, 0.070),  # CRISP BLACK-RIMMED NOSE OUTLINE!
        inner_ear_str=0.58,
    )
    apply_coat_finish(rgb, "08_silver_chinchilla", hair_contrast=0.070, ao_bake_mix=0.22)


# --- 9) 09_seal_himalayan: Warm cream-ivory body, rich dark seal mask/ears/paws/tail, dark seal nose ---
def build_09_seal_himalayan():
    c_cream = np.array([0.820, 0.755, 0.660], dtype=np.float32)   # warm cream-ivory body
    c_fawn = np.array([0.620, 0.510, 0.395], dtype=np.float32)    # gentle warm shoulder/flank shading
    c_seal = np.array([0.135, 0.085, 0.060], dtype=np.float32)    # deep rich seal-chocolate points!

    rgb = np.broadcast_to(c_cream, P_v.shape).copy()

    # Soft body shading on dorsal back/flanks
    dorsal_sh = smoothstep(-0.08, 0.02, py) * smoothstep(0.20, 0.12, py) * smoothstep(0.18, 0.28, pz)
    rgb = mix3(rgb, c_fawn, dorsal_sh * 0.48)

    # Temperature-dependent soft-feathered seal colorpoints:
    # Full oval facial mask (muzzle, nose, whisker pads, eyes, feathering out onto cheekbones!)
    d_face_ell = np.sqrt((hx / 0.054) ** 2 + ((hz + 0.008) / 0.044) ** 2 + ((hy - 0.015) / 0.052) ** 2)
    face_mask = 1.0 - smoothstep(0.68, 1.18, d_face_ell)
    # Dark seal lower stockings/paws (smoothly feathered up ankles!)
    paw_pts = 1.0 - smoothstep(0.032, 0.095, pz)
    # Deep seal ears & plush seal tail
    pt_mask = np.clip(np.maximum.reduce([face_mask, ear_outer_m, paw_pts, tail_m]), 0.0, 1.0)

    rgb = mix3(rgb, c_seal, pt_mask)
    rgb = apply_face_features(
        rgb,
        c_nose=(0.11, 0.070, 0.052),     # dark seal nose!
        c_ear_in=(0.34, 0.24, 0.20),     # warm dusky-seal inner ear
        c_eye_rim=(0.075, 0.048, 0.035),
        eye_rim_str=0.80,
        eye_ao_str=0.25,
        c_lip=(0.08, 0.05, 0.04),
        inner_ear_str=0.45,
    )
    apply_coat_finish(rgb, "09_seal_himalayan", hair_contrast=0.076)


build_01_ragdoll()
build_02_bsh_blue_white()
build_03_blh_cream_white()
build_04_ginger_tabby()
build_05_persian_oddeye()
build_06_golden_tabby()
build_07_tuxedo_longhair()
build_08_silver_chinchilla()
build_09_seal_himalayan()

# ==================================================================
# PART 4: PROPERLY ZONE-SEPARATED Cat_FurCards (cat_v4_groomed.blend)
#   1. zone_vec = (1, 0, 0): delicate inner-ear wisps (anterior margin, ZERO clipping!)
#   2. zone_vec = (0, 1, 0): outer cheek fluff ONLY (abs(x)>0.038, z>nose.z-0.014!)
#   3. zone_vec = (0, 0, 1): feathery tail plume + subtle lower-neck/chest ruff!
#      Stores exact _CARDROOT, _CARDTYPE, AND v4_furcard_meta.json (per-card & per-row
#      barycentric Cat_Body binding -> ZERO 138mm Head-locked chest drift!)
# ==================================================================
print("[4/4] Building zone-separated, normal-transferred Cat_FurCards...", flush=True)
bm_body = bmesh.new()
bm_body.from_mesh(cat_obj.data)
bm_body.verts.ensure_lookup_table()
bm_body.faces.ensure_lookup_table()
bvh = BVHTree.FromBMesh(bm_body)
body_uv_layer = bm_body.loops.layers.uv.active


def triangle_bary(pt, f):
    """Exact clamped barycentric weights (w0, w1, w2) + interpolated UV on a triangle face."""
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


def sample_surface_exact(query_pt):
    loc, nrm, face_idx, dist = bvh.find_nearest(query_pt)
    if loc is None:
        return query_pt, mathutils.Vector((0.0, -1.0, 0.0)), (0.5, 0.5), 0, (1.0, 0.0, 0.0), 0.0
    f = bm_body.faces[face_idx]
    bary, uv_c = triangle_bary(loc, f)
    return loc.copy(), nrm.normalized(), uv_c, int(face_idx), bary, float(dist)


rng_fc = np.random.default_rng(202704)
bm_fc = bmesh.new()
uv_card = bm_fc.loops.layers.uv.new("UVMap")
uv_coat = bm_fc.loops.layers.uv.new("UVMap_Coat")
zone_attr = bm_fc.verts.layers.float_vector.new("_CARDZONE")  # (1,0,0)=ear, (0,1,0)=cheek, (0,0,1)=ruff+tail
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
    lift_tip=0.0012,
):
    card_idx = len(card_meta_list)
    v_start = len(skin_nrms)
    u0 = atlas_col * 0.25 + 0.010
    u1 = (atlas_col + 1) * 0.25 - 0.010

    f_tang = flow_dir - nrm * (flow_dir.dot(nrm) * 0.76)
    fdir = (f_tang if f_tang.length > 1e-4 else flow_dir).normalized()
    side = fdir.cross(nrm)
    if side.length < 1e-4:
        side = fdir.cross(mathutils.Vector((0.0, 0.0, 1.0)))
    side.normalize()
    up_n = side.cross(fdir).normalized()
    if up_n.dot(nrm) < 0:
        up_n = -up_n
    roll = float(rng_fc.uniform(-0.22, 0.22))
    side_r = (side * math.cos(roll) + up_n * math.sin(roll)).normalized()

    p_start = root + nrm * root_offset_n
    rows = []
    row_bindings = []
    n_seg = 3
    for s in range(n_seg + 1):
        vf = s / float(n_seg)
        lift = arch * math.sin(vf * math.pi * 0.78) + lift_tip * vf
        center = p_start + fdir * (vf * length) + nrm * lift
        hw = 0.5 * width * (1.0 - 0.34 * vf)
        v_l = bm_fc.verts.new(center - side_r * hw - up_n * (0.07 * hw))
        v_m = bm_fc.verts.new(center)
        v_r = bm_fc.verts.new(center + side_r * hw - up_n * (0.07 * hw))

        # Per-row nearest Cat_Body barycentric binding so tail/ruff cards flex smoothly along Tail1..7 & Chest/Neck1!
        if s == 0:
            r_fi, r_bary = root_face_idx, root_bary
        else:
            _rloc, _rnrm, _ruv, r_fi, r_bary, _rd = sample_surface_exact(center)
        row_bindings.append({"row": s, "v": round(vf, 4), "face_idx": r_fi, "bary": [round(x, 5) for x in r_bary]})

        sn = (nrm * 0.85 + mathutils.Vector((0.0, 0.0, 0.15))).normalized()
        for vv in (v_l, v_m, v_r):
            vv[zone_attr] = zone_vec
            vv[root_attr] = (float(root.x), float(root.y), float(root.z))
            vv[type_attr] = (float(subzone_id), float(vf), float(card_idx))
            skin_nrms.append(tuple(sn))
        rows.append((v_l, v_m, v_r, vf))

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


# 1) ZONE (1, 0, 0): DELICATE INNER-EAR WISPS (strictly anterior-medial margin, offset outward -> ZERO clipping!)
ear_count = 0
for side, eb, et in [(1.0, ear_l_base, ear_l_tip), (-1.0, ear_r_base, ear_r_tip)]:
    ear_up = (et - eb).normalized()
    ear_len = max((et - eb).length, 0.03)
    for _ in range(36):
        h_frac = float(rng_fc.uniform(0.10, 0.68))
        # Root along anterior-medial helix edge so feathery tufts sweep gently across lower concha!
        seed = eb + ear_up * (h_frac * ear_len) + mathutils.Vector((-side * 0.006, -0.014, 0.0))
        loc, nrm, cuv, fi, bary, _d = sample_surface_exact(seed)
        if nrm.y > 0.25:  # strictly front-facing inner margin (never back of ear!)
            continue
        flow = (mathutils.Vector((side * 0.56, -0.72, 0.36)) + ear_up * 0.16).normalized()
        add_curved_fur_card(
            loc, nrm, flow,
            length=float(rng_fc.uniform(0.010, 0.017)),
            width=float(rng_fc.uniform(0.0055, 0.0095)),
            arch=0.0012,
            coat_uv=cuv,
            zone_vec=(1.0, 0.0, 0.0),
            subzone_id=0,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=2,  # Col 2: gossamer wispy inner-ear fan!
            root_offset_n=+0.0004,  # sits cleanly in front of thin ear cartilage (ZERO back-ear clip!)
            lift_tip=0.0010,
        )
        ear_count += 1
    # Subtle soft ear-tip lynx tufts (delicate 6-9mm)
    for _ in range(7):
        h_frac = float(rng_fc.uniform(0.76, 0.96))
        seed = eb + ear_up * (h_frac * ear_len) + mathutils.Vector((side * 0.003, -0.002, 0.0))
        loc, nrm, cuv, fi, bary, _d = sample_surface_exact(seed)
        flow = (ear_up * 0.90 + mathutils.Vector((side * 0.18, -0.08, 0.32))).normalized()
        add_curved_fur_card(
            loc, nrm, flow,
            length=float(rng_fc.uniform(0.006, 0.0095)),
            width=float(rng_fc.uniform(0.004, 0.0065)),
            arch=0.0008,
            coat_uv=cuv,
            zone_vec=(1.0, 0.0, 0.0),
            subzone_id=0,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=2,
            root_offset_n=-0.0003,
            lift_tip=0.0005,
        )
        ear_count += 1

# 2) ZONE (0, 1, 0): OUTER CHEEK FLUFF ONLY (strictly abs(x) > 0.038, z > nose.z - 0.014 — ZERO chin/mouth, ZERO chest!)
cheek_count = 0
for side in (-1.0, 1.0):
    for _ in range(130):
        ang = float(rng_fc.uniform(-0.58, 0.52))
        depth = float(rng_fc.uniform(-0.008, 0.044))
        cx = side * (0.049 + 0.014 * math.cos(ang))
        cy = eye_mid.y + depth
        cz = eye_mid.z - 0.006 + 0.028 * math.sin(ang)
        loc, nrm, cuv, fi, bary, _d = sample_surface_exact(mathutils.Vector((cx, cy, cz)))
        # STRICT brief guard: outer cheek ONLY (abs(x)>0.038, z>nose.z-0.014, clear of eyes & nose!)
        if (
            abs(loc.x) <= 0.038
            or loc.z <= nose.z - 0.014
            or (loc - eye_l).length < 0.029
            or (loc - eye_r).length < 0.029
            or (loc - nose).length < 0.045
        ):
            continue
        flow = mathutils.Vector((side * 0.56, 0.74, -0.34 + 0.14 * math.sin(ang))).normalized()
        col_c = 0 if rng_fc.random() < 0.65 else 3
        add_curved_fur_card(
            loc, nrm, flow,
            length=float(rng_fc.uniform(0.014, 0.023)),
            width=float(rng_fc.uniform(0.0085, 0.0135)),
            arch=0.0018,
            coat_uv=cuv,
            zone_vec=(0.0, 1.0, 0.0),
            subzone_id=1,
            root_face_idx=fi,
            root_bary=bary,
            atlas_col=col_c,
            root_offset_n=-0.0006,
            lift_tip=0.0012,
        )
        cheek_count += 1

# 3a) ZONE (0, 0, 1): SUBTLE LOWER-NECK / CHEST RUFF (NEVER mixed into Head/cheek (0,1,0) -> ZERO 138mm Head drift!)
ruff_count = 0
for _ in range(145):
    u_z = float(rng_fc.uniform(-1.0, 1.0))
    taper = math.exp(-2.1 * u_z * u_z)
    cx = float(rng_fc.uniform(-0.066, 0.066))
    cz = 0.228 + u_z * 0.068
    loc, nrm, cuv, fi, bary, _d = sample_surface_exact(mathutils.Vector((cx, eye_mid.y + 0.058, cz)))
    if loc.y > -0.050 or loc.z > nose.z - 0.024 or loc.z < 0.145:
        continue
    flow = mathutils.Vector((cx * 1.4, -0.14, -0.96)).normalized()
    c_len = float(rng_fc.uniform(0.014, 0.025)) * (0.46 + 0.54 * taper)
    c_wid = float(rng_fc.uniform(0.0095, 0.015)) * (0.55 + 0.45 * taper)
    col_r = 3 if rng_fc.random() < 0.60 else 0
    add_curved_fur_card(
        loc, nrm, flow,
        length=c_len,
        width=c_wid,
        arch=0.0016,
        coat_uv=cuv,
        zone_vec=(0.0, 0.0, 1.0),  # STRICTLY (0,0,1) — NEVER Head-locked (0,1,0)!
        subzone_id=2,
        root_face_idx=fi,
        root_bary=bary,
        atlas_col=col_r,
        root_offset_n=-0.0006,
        lift_tip=0.0011,
    )
    ruff_count += 1

# 3b) ZONE (0, 0, 1): FEATHERY TAIL PLUME (clamped <=25mm length, embedded -0.6mm -> <=1.2mm rest dist, per-row Tail1..7 ready!)
tail_count = 0
tail_y_min = tail_pts[0].y - 0.016
tail_z_min = tail_pts[0].z - 0.016
for _ in range(215):
    u_t = float(rng_fc.uniform(0.04, 0.98))
    seg_f = u_t * (len(tail_pts) - 1)
    si = min(len(tail_pts) - 2, int(seg_f))
    frac = seg_f - si
    t_center = tail_pts[si].lerp(tail_pts[si + 1], frac)
    t_dir = (tail_pts[si + 1] - tail_pts[si]).normalized()
    ref_v = mathutils.Vector((1.0, 0.0, 0.0)) if abs(t_dir.x) < 0.8 else mathutils.Vector((0.0, 0.0, 1.0))
    rad_a = t_dir.cross(ref_v).normalized()
    rad_b = t_dir.cross(rad_a).normalized()
    az = float(rng_fc.uniform(0.0, 2.0 * math.pi))
    seed = t_center + (rad_a * math.cos(az) + rad_b * math.sin(az)) * 0.026
    loc, nrm, cuv, fi, bary, _d = sample_surface_exact(seed)
    if loc.y < tail_y_min or loc.z < tail_z_min:
        continue
    flow = (t_dir * 0.80 + nrm * 0.30 + mathutils.Vector((0.0, 0.12, -0.24))).normalized()
    col_t = 1 if rng_fc.random() < 0.72 else 3
    add_curved_fur_card(
        loc, nrm, flow,
        length=float(rng_fc.uniform(0.016, 0.025)),  # strictly <= 25mm for smooth Tail1..7 curve bend!
        width=float(rng_fc.uniform(0.009, 0.0145)),
        arch=0.0022,
        coat_uv=cuv,
        zone_vec=(0.0, 0.0, 1.0),
        subzone_id=3,
        root_face_idx=fi,
        root_bary=bary,
        atlas_col=col_t,
        root_offset_n=-0.0006,
        lift_tip=0.0018,
    )
    tail_count += 1

# Verify strict zone separation & root proximity!
max_tail_root_dist_mm = 0.0
for cm in card_meta_list:
    rp = mathutils.Vector(cm["root_pos"])
    if cm["subzone"] == "cheek":
        assert abs(rp.x) > 0.038 and rp.z > nose.z - 0.014, f"Cheek card leaked outside bounds: {rp}"
        assert cm["zone_vec"] == [0.0, 1.0, 0.0]
    elif cm["subzone"] == "chest_ruff":
        assert cm["zone_vec"] == [0.0, 0.0, 1.0], "Chest ruff must NOT have cheek zone_vec (0,1,0)!"
    elif cm["subzone"] == "tail_plume":
        _l, _n, _f, dist = bvh.find_nearest(rp)
        max_tail_root_dist_mm = max(max_tail_root_dist_mm, float(dist * 1000.0))

bm_body.free()

me_fc = bpy.data.meshes.new("Cat_FurCards")
bm_fc.to_mesh(me_fc)
bm_fc.free()
for p in me_fc.polygons:
    p.use_smooth = True
assert len(skin_nrms) == len(me_fc.vertices)
me_fc.normals_split_custom_set_from_vertices(skin_nrms)
fc_obj = bpy.data.objects.new("Cat_FurCards", me_fc)
bpy.context.collection.objects.link(fc_obj)

# Save sidecar fur-card barycentric metadata for eng-rig-animations!
with open(os.path.join(OUT_DIR, "v4_furcard_meta.json"), "w") as f:
    json.dump({
        "total_cards": len(card_meta_list),
        "counts": {"ear": ear_count, "cheek": cheek_count, "chest_ruff": ruff_count, "tail_plume": tail_count},
        "max_tail_root_dist_mm": max_tail_root_dist_mm,
        "cards": card_meta_list,
    }, f)

# Assign clean default v4 PBR materials pointing to our newly baked textures!
def assign_default_v4_materials():
    # Cat_Body -> 01_ragdoll.png + cat_clump_nrm_1k.png + cat_root_ao_1k.png
    mat_b = bpy.data.materials.new("Mat_CatV4Body")
    mat_b.use_nodes = True
    nt = mat_b.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    im_alb = bpy.data.images.load(os.path.join(TEX_DIR, "01_ragdoll.png"))
    im_alb.colorspace_settings.name = "sRGB"
    t_alb.image = im_alb

    t_ao = nt.nodes.new("ShaderNodeTexImage")
    im_ao = bpy.data.images.load(os.path.join(TEX_DIR, "cat_root_ao_1k.png"))
    im_ao.colorspace_settings.name = "Non-Color"
    t_ao.image = im_ao

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    im_nrm = bpy.data.images.load(os.path.join(TEX_DIR, "cat_clump_nrm_1k.png"))
    im_nrm.colorspace_settings.name = "Non-Color"
    t_nrm.image = im_nrm

    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 0.45
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(t_alb.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(t_ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.84
    cat_obj.data.materials.clear()
    cat_obj.data.materials.append(mat_b)

    # Irises -> pupil-free iris_blue.png
    for iris_o, mname in [(iris_l, "Mat_IrisL_v4"), (iris_r, "Mat_IrisR_v4")]:
        mi = bpy.data.materials.new(mname)
        mi.use_nodes = True
        nti = mi.node_tree
        nti.nodes.clear()
        oi = nti.nodes.new("ShaderNodeOutputMaterial")
        bi = nti.nodes.new("ShaderNodeBsdfPrincipled")
        ti = nti.nodes.new("ShaderNodeTexImage")
        imi = bpy.data.images.load(os.path.join(TEX_DIR, "iris_blue.png"))
        imi.colorspace_settings.name = "sRGB"
        ti.image = imi
        nti.links.new(ti.outputs["Color"], bi.inputs["Base Color"])
        nti.links.new(bi.outputs["BSDF"], oi.inputs["Surface"])
        bi.inputs["Roughness"].default_value = 0.14
        iris_o.data.materials.clear()
        iris_o.data.materials.append(mi)

    # Corneas -> crystal-clear glass (zero milky diffuse fog!)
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

    # Cat_FurCards -> Cycles-baked fur_card_atlas.png (UVMap) * 01_ragdoll.png (UVMap_Coat)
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

    uv1 = ntf.nodes.new("ShaderNodeUVMap")
    uv1.uv_map = "UVMap_Coat"
    t_coat = ntf.nodes.new("ShaderNodeTexImage")
    im_coat = bpy.data.images.load(os.path.join(TEX_DIR, "01_ragdoll.png"))
    im_coat.colorspace_settings.name = "sRGB"
    t_coat.image = im_coat
    ntf.links.new(uv1.outputs["UV"], t_coat.inputs["Vector"])

    m_mul = ntf.nodes.new("ShaderNodeMix")
    m_mul.data_type = "RGBA"
    m_mul.blend_type = "MULTIPLY"
    m_mul.inputs["Factor"].default_value = 1.0
    ntf.links.new(t_coat.outputs["Color"], m_mul.inputs[6])
    ntf.links.new(t_card.outputs["Color"], m_mul.inputs[7])
    ntf.links.new(m_mul.outputs[2], bf.inputs["Base Color"])
    ntf.links.new(t_card.outputs["Alpha"], bf.inputs["Alpha"])
    bf.inputs["Roughness"].default_value = 0.80
    fc_obj.data.materials.clear()
    fc_obj.data.materials.append(mfc)


assign_default_v4_materials()

print(
    f"  Created zone-separated Cat_FurCards: {len(card_meta_list)} cards "
    f"(ear={ear_count}, cheek={cheek_count}, chest_ruff={ruff_count}, tail_plume={tail_count}), "
    f"{len(me_fc.vertices):,} verts, {len(me_fc.polygons):,} polys, max_tail_root_dist={max_tail_root_dist_mm:.3f}mm!",
    flush=True,
)

# Update v4_landmarks.json with fur-card stats as well
LM["fur_cards"] = {
    "total_cards": len(card_meta_list),
    "ear": ear_count,
    "cheek": cheek_count,
    "chest_ruff": ruff_count,
    "tail_plume": tail_count,
    "max_tail_root_dist_mm": max_tail_root_dist_mm,
}
with open(os.path.join(OUT_DIR, "v4_landmarks.json"), "w") as f:
    json.dump(LM, f, indent=2)

# Save groomed blend cleanly (external texture paths + packed for standalone portability)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "cat_v4_groomed.blend"))
print(f"[DONE 02] Saved cat_v4_groomed.blend + 9 coats + 4 pupil-free irises + Cycles fur_card_atlas.png in {time.time()-T0:.1f}s!", flush=True)
