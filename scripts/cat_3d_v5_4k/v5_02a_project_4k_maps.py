"""v5_02a_project_4k_maps.py

TRUE 4K Multi-View Photographic Projection & Photographic Micro-Strand Baking
for the v5 Hero Seal Bicolor Ragdoll 3D Cat.

Inputs (read-only):
  - cat_v5_base.blend (Face-Priority 4K UV: 50.3% head share ~= 2190x2190 px on head)
  - v4_landmarks.json (updated v5 3D landmarks)
  - 4 studio flat-lit Ragdoll photos (Front, Side, Top, Extreme Macro Fur Tile)

Outputs:
  - textures/01_ragdoll.png         (4096x4096 sRGB RGB PNG)
  - textures/cat_clump_nrm_1k.png   (4096x4096 Non-Color RGB PNG, OpenGL tangent normal)
  - textures/cat_flow_len_1k.png    (2048x2048 Non-Color RGBA PNG: RG=flow, B=fur_len, A=height)
  - textures/cat_root_ao_1k.png     (2048x2048 Non-Color RGB PNG: Cycles cavity + fur-valley AO)
  - debug/face_crop_4k.png          (1:1 native 4K crop of Hero Head UV region)
  - debug/v5_photo_proj_preview.png (3-angle Cycles preview: Face Close-Up, 3/4 Hero, Side)
"""
from collections import deque
import json
import math
import os
import time
import bpy
import mathutils
import numpy as np

T0 = time.time()

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
V5_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v5_4k_hero")
TEX_DIR = os.path.join(V5_DIR, "textures")
DBG_DIR = os.path.join(V5_DIR, "debug")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(DBG_DIR, exist_ok=True)

PHOTO_FRONT = os.path.join(ART_DIR, "ragdoll_front_orthographic_4k_1798870566933.jpg")
PHOTO_SIDE = os.path.join(ART_DIR, "ragdoll_side_orthographic_4k_1798870688436.jpg")
PHOTO_TOP = os.path.join(ART_DIR, "ragdoll_top_back_orthographic_4k_1798870590667.jpg")
PHOTO_MACRO = os.path.join(ART_DIR, "ragdoll_fur_macro_tile_4k_1798870651362.jpg")

TEX_4K = 4096
TEX_2K = 2048


# ==============================================================================
# Core Math, Image I/O, Blur, Bilinear Sampling, & Fast Pull-Push UV Dilation
# ==============================================================================

def smoothstep(e0, e1, x):
    d = e1 - e0
    if isinstance(d, np.ndarray):
        safe_d = np.where(np.abs(d) < 1e-8, 1.0, d)
        t = np.where(np.abs(d) < 1e-8, 0.0, np.clip((x - e0) / safe_d, 0.0, 1.0))
        return (t * t * (3.0 - 2.0 * t)).astype(np.float32)
    if abs(float(d)) < 1e-8:
        return np.zeros_like(x, dtype=np.float32) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - e0) / float(d), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32) if isinstance(t, np.ndarray) else float(t * t * (3.0 - 2.0 * t))


def norm3(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-8)


def load_image_topdown(filepath):
    """Load image as (H, W, 3) float32 in [0,1] sRGB, with row 0 = TOP."""
    im = bpy.data.images.load(filepath)
    w, h = im.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(buf)
    arr = buf.reshape((h, w, 4))[::-1, :, :3].copy()
    bpy.data.images.remove(im)
    return arr


def save_png_bottomup(arr_hwc, filepath, colorspace="sRGB", alpha=False):
    """Save (H, W, 3|4) float32 array in [0,1] (row 0 = UV v=0 BOTTOM) as PNG."""
    h, w, c = arr_hwc.shape
    if c == 3:
        rgba = np.empty((h, w, 4), dtype=np.float32)
        rgba[..., :3] = np.clip(arr_hwc, 0.0, 1.0)
        rgba[..., 3] = 1.0
    else:
        rgba = np.clip(arr_hwc, 0.0, 1.0).astype(np.float32, copy=False)
    name = f"tmp_save_{os.path.basename(filepath)}_{int(time.time()*1000)%100000}"
    im = bpy.data.images.new(name, width=w, height=h, alpha=alpha, float_buffer=False)
    im.colorspace_settings.name = colorspace
    im.pixels.foreach_set(np.ascontiguousarray(rgba, dtype=np.float32).ravel())
    im.filepath_raw = filepath
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def save_png_topdown(arr_hwc, filepath, colorspace="sRGB", alpha=False):
    """Save (H, W, 3|4) top-down array (row 0 = TOP) as PNG."""
    save_png_bottomup(arr_hwc[::-1], filepath, colorspace=colorspace, alpha=alpha)


def box_blur_2d(img, r=2):
    if r <= 0:
        return img.copy()
    p = np.pad(img.astype(np.float64), ((r + 1, r), (r + 1, r)), mode="edge")
    c = np.cumsum(np.cumsum(p, axis=0), axis=1)
    k = 2 * r + 1
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return (s / float(k * k)).astype(np.float32)


def box_blur_rgb(img_hwc, r=2):
    out = np.empty_like(img_hwc, dtype=np.float32)
    for ch in range(img_hwc.shape[2]):
        out[..., ch] = box_blur_2d(img_hwc[..., ch], r=r)
    return out


def bilinear_sample(img, u_norm, v_norm, wrap=False):
    """Vectorized bilinear sampling of (H, W, C) or (H, W) array at normalized coords [0..1]."""
    H, W = img.shape[:2]
    if wrap:
        x = (u_norm % 1.0) * W - 0.5
        y = (v_norm % 1.0) * H - 0.5
        x0 = np.floor(x).astype(np.int32)
        y0 = np.floor(y).astype(np.int32)
        fx = (x - x0).astype(np.float32)
        fy = (y - y0).astype(np.float32)
        x0 = x0 % W
        x1 = (x0 + 1) % W
        y0 = y0 % H
        y1 = (y0 + 1) % H
    else:
        x = np.clip(u_norm, 0.0, 1.0) * (W - 1)
        y = np.clip(v_norm, 0.0, 1.0) * (H - 1)
        x0 = np.floor(x).astype(np.int32)
        y0 = np.floor(y).astype(np.int32)
        fx = (x - x0).astype(np.float32)
        fy = (y - y0).astype(np.float32)
        x1 = np.minimum(x0 + 1, W - 1)
        y1 = np.minimum(y0 + 1, H - 1)

    if img.ndim == 3:
        fx = fx[..., None]
        fy = fy[..., None]
    w00 = (1.0 - fx) * (1.0 - fy)
    w10 = fx * (1.0 - fy)
    w01 = (1.0 - fx) * fy
    w11 = fx * fy
    return (
        img[y0, x0] * w00
        + img[y0, x1] * w10
        + img[y1, x0] * w01
        + img[y1, x1] * w11
    )


def dilate_uv_pull_push(img_hwc, valid_hw, local_iters=20):
    """Fast local exact border dilation + full pyramid pull-push padding.
    Guarantees crisp local UV island extrusion AND zero black seams at any mipmap level!
    """
    out = img_hwc.astype(np.float32, copy=True)
    mask = valid_hw.copy()
    h, w, c = out.shape

    # Step 1: Fast alternating 4-neighbor (cardinal/diagonal) local extrusion
    card = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    diag = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    for it in range(local_iters):
        if mask.all():
            return out
        nbs = card if (it % 2 == 0) else diag
        acc = np.zeros_like(out)
        cnt = np.zeros((h, w), dtype=np.float32)
        m_f = mask.astype(np.float32)
        for dy, dx in nbs:
            ys_s = slice(max(0, -dy), min(h, h - dy))
            xs_s = slice(max(0, -dx), min(w, w - dx))
            ys_d = slice(max(0, dy), min(h, h + dy))
            xs_d = slice(max(0, dx), min(w, w + dx))
            wb = m_f[ys_s, xs_s]
            acc[ys_d, xs_d] += out[ys_s, xs_s] * wb[..., None]
            cnt[ys_d, xs_d] += wb
        fill = (~mask) & (cnt > 0.0)
        if not fill.any():
            break
        out[fill] = acc[fill] / cnt[fill, None]
        mask[fill] = True

    if mask.all():
        return out

    # Step 2: Pull-Push pyramid to cleanly fill all remaining gutter pixels for infinite mipmap safety
    pyr_img = [out]
    pyr_msk = [mask]
    cur_img = out
    cur_msk = mask
    while cur_img.shape[0] > 2 and cur_img.shape[1] > 2:
        ch, cw = cur_img.shape[:2]
        nh, nw = ch // 2, cw // 2
        ci = cur_img[: nh * 2, : nw * 2].reshape(nh, 2, nw, 2, c)
        cm = cur_msk[: nh * 2, : nw * 2].reshape(nh, 2, nw, 2).astype(np.float32)
        wsum = cm.sum(axis=(1, 3))
        nmsk = wsum > 0.0
        nimg = np.zeros((nh, nw, c), dtype=np.float32)
        nimg[nmsk] = (ci * cm[..., None]).sum(axis=(1, 3))[nmsk] / wsum[nmsk, None]
        pyr_img.append(nimg)
        pyr_msk.append(nmsk)
        cur_img, cur_msk = nimg, nmsk

    # Ensure coarsest level is 100% filled
    if not pyr_msk[-1].all() and pyr_msk[-1].any():
        mean_c = pyr_img[-1][pyr_msk[-1]].mean(axis=0)
        pyr_img[-1][~pyr_msk[-1]] = mean_c
        pyr_msk[-1][:] = True

    # Push back up
    for lv in range(len(pyr_img) - 2, -1, -1):
        up = np.repeat(np.repeat(pyr_img[lv + 1], 2, axis=0), 2, axis=1)
        th, tw = pyr_img[lv].shape[:2]
        if up.shape[0] < th or up.shape[1] < tw:
            up = np.pad(up, ((0, th - up.shape[0]), (0, tw - up.shape[1]), (0, 0)), mode="edge")
        miss = ~pyr_msk[lv]
        pyr_img[lv][miss] = up[:th, :tw][miss]
        pyr_msk[lv][miss] = True

    return pyr_img[0]


# ==============================================================================
# Stage 1: Clean Studio-Gray Foreground Mattes + Pre-Projection 2D Eye Cleanup
# ==============================================================================

def binary_erode(mask, radius=3):
    """Fast box-sum binary erosion."""
    if radius <= 0:
        return mask.copy()
    blur = box_blur_2d(mask.astype(np.float32), r=radius)
    return blur > 0.995


def binary_dilate(mask, radius=3):
    if radius <= 0:
        return mask.copy()
    blur = box_blur_2d(mask.astype(np.float32), r=radius)
    return blur > 0.005


def floodfill_bg_from_edges(is_bg_cand, seed_edges=("top", "left", "right", "bottom")):
    """BFS floodfill of background candidates starting from specified image borders."""
    H, W = is_bg_cand.shape
    visited = np.zeros((H, W), dtype=bool)
    q = deque()
    if "top" in seed_edges:
        for x in range(W):
            if is_bg_cand[0, x]:
                visited[0, x] = True
                q.append((0, x))
    if "bottom" in seed_edges:
        for x in range(W):
            if is_bg_cand[H - 1, x] and not visited[H - 1, x]:
                visited[H - 1, x] = True
                q.append((H - 1, x))
    if "left" in seed_edges:
        for y in range(H):
            if is_bg_cand[y, 0] and not visited[y, 0]:
                visited[y, 0] = True
                q.append((y, 0))
    if "right" in seed_edges:
        for y in range(H):
            if is_bg_cand[y, W - 1] and not visited[y, W - 1]:
                visited[y, W - 1] = True
                q.append((y, W - 1))

    # Fast 4-neighbor BFS
    while q:
        y, x = q.popleft()
        if y > 0 and is_bg_cand[y - 1, x] and not visited[y - 1, x]:
            visited[y - 1, x] = True
            q.append((y - 1, x))
        if y + 1 < H and is_bg_cand[y + 1, x] and not visited[y + 1, x]:
            visited[y + 1, x] = True
            q.append((y + 1, x))
        if x > 0 and is_bg_cand[y, x - 1] and not visited[y, x - 1]:
            visited[y, x - 1] = True
            q.append((y, x - 1))
        if x + 1 < W and is_bg_cand[y, x + 1] and not visited[y, x + 1]:
            visited[y, x + 1] = True
            q.append((y, x + 1))
    return visited


def build_studio_fg_matte(img, view_name):
    """Fit smooth quadratic studio-gray vignette, floodfill edge background, erode & feather,
    and extrapolate clean interior fur color outward so ZERO #b8b8b8 halo bleeds!
    """
    H, W, _ = img.shape
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    xn, yn = xs / float(W), ys / float(H)

    if view_name == "front":
        bm = (yn < 0.08) | ((yn < 0.42) & ((xn < 0.08) | (xn > 0.92)))
        seed_edges = ("top", "left", "right")
    elif view_name == "side":
        bm = (yn < 0.10) | ((yn < 0.72) & ((xn < 0.035) | (xn > 0.93))) | (yn > 0.94)
        seed_edges = ("top", "left", "right", "bottom")
    else:  # top
        bm = (yn < 0.08) | (yn > 0.92) | (xn < 0.035) | (xn > 0.96)
        seed_edges = ("top", "left", "right", "bottom")

    X = np.stack([np.ones_like(xn), xn, yn, xn * xn, xn * yn, yn * yn], axis=-1)
    bg = np.zeros_like(img, dtype=np.float32)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(X[bm], img[bm, c], rcond=None)
        bg[..., c] = np.tensordot(X, coef, axes=([-1], [0]))

    lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    bg_lum = 0.299 * bg[..., 0] + 0.587 * bg[..., 1] + 0.114 * bg[..., 2]
    chroma = np.max(img, axis=-1) - np.min(img, axis=-1)
    warm = img[..., 0] - img[..., 2]
    dist = np.linalg.norm(img - bg, axis=-1)

    if view_name == "front":
        # Studio gray: near bg_pred AND low chroma; fur is warmer, brighter white, or dark brown
        is_fg_raw = (dist > 0.042) | (chroma > 0.026) | (lum > bg_lum + 0.045) | (lum < bg_lum - 0.065)
    elif view_name == "side":
        # Exclude soft neutral gray floor shadow (y > 0.70, low chroma, darker than bg but not dark seal tail!)
        is_floor_shadow = (yn > 0.68) & (chroma < 0.036) & (warm < 0.024) & (lum < bg_lum + 0.035) & (lum > 0.40)
        is_fg_raw = (
            ((lum > bg_lum + 0.055)
             | ((lum < bg_lum - 0.085) & (warm > 0.024))
             | (lum < 0.44)
             | (warm > 0.042)
             | (dist > 0.095))
            & (~is_floor_shadow)
        )
    else:  # top
        is_floor_shadow = (chroma < 0.036) & (warm < 0.022) & (lum < bg_lum + 0.030) & (lum > 0.42)
        is_fg_raw = (
            ((lum > bg_lum + 0.050)
             | ((lum < bg_lum - 0.085) & (warm > 0.022))
             | (lum < 0.44)
             | (warm > 0.040)
             | (dist > 0.090))
            & (~is_floor_shadow)
        )

    bg_conn = floodfill_bg_from_edges(~is_fg_raw, seed_edges=seed_edges)
    fg_solid = ~bg_conn

    # Erode inward by 4 px so wispy semi-transparent gray halo fringe NEVER survives!
    erode_r = 4 if view_name == "front" else 3
    fg_core = binary_erode(fg_solid, radius=erode_r)
    # Keep bottom border of front photo solid so snowy chest doesn't get eroded from bottom frame edge!
    if view_name == "front":
        fg_core[-10:, :] = fg_solid[-10:, :]

    # Smooth feather on eroded mask
    fg_alpha = np.clip(box_blur_2d(fg_core.astype(np.float32), r=3), 0.0, 1.0)
    fg_alpha = smoothstep(0.18, 0.92, fg_alpha)
    if view_name == "front":
        fg_alpha[-8:, :] = np.maximum(fg_alpha[-8:, :], fg_solid[-8:, :].astype(np.float32))

    # Extrapolate clean interior fur RGB outward by 14 px into eroded/background rim -> ZERO gray bleed!
    rgb_clean = dilate_uv_pull_push(img, fg_core, local_iters=14)
    print(
        f"  [Matte {view_name}] {W}x{H}: fg_solid={100*fg_solid.mean():.1f}%, "
        f"fg_core={100*fg_core.mean():.1f}%, mean_bg={bg[bm].mean(axis=0).round(3)}",
        flush=True,
    )
    return rgb_clean, fg_alpha, fg_core


def inpaint_2d_eye_openings(img, eye_specs):
    """Smoothly replace 2D blue iris/pupil/catchlight inside photo eye openings with
    natural surrounding dark chocolate-seal lash-line & mask fur so ZERO ghost 2D blue eyes
    can ever project onto Cat_Body orbital rim or Cat_Eyelid UVMap_Coat!
    """
    out = img.copy()
    H, W, _ = out.shape
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    xn, yn = xs / float(W), ys / float(H)

    for (cx, cy, rx, ry, is_front) in eye_specs:
        # Elliptical eye aperture + blue-pixel catch
        d_el = np.hypot((xn - cx) / rx, (yn - cy) / ry)
        blue_excess = out[..., 2] - out[..., 0]
        # Mask the entire ocular opening (blue iris + dark pupil + glossy white sclera/catchlight)
        hole = (d_el < 1.02) | ((d_el < 1.24) & (blue_excess > 0.012))
        if not hole.any():
            continue
        # Dilate hole by 2 px to cover any anti-aliased blue fringe along the wet waterline
        hole = binary_dilate(hole, radius=2)
        # Iteratively diffuse surrounding clean chocolate-seal / medial-blaze fur into the hole
        valid = ~hole
        filled = dilate_uv_pull_push(out, valid, local_iters=45)
        # Gently smooth inside the filled eye socket & add rich natural lash-line warmth in center
        filled_sm = box_blur_rgb(filled, r=4)
        # Subtle natural dark chocolate-seal lash tone right at socket core (NEVER blue, NEVER jet black!)
        lash_col = np.array([0.16, 0.115, 0.095], dtype=np.float32)
        core_w = (1.0 - smoothstep(0.20, 0.85, d_el)) * (0.58 if is_front else 0.45)
        patch = filled_sm * (1.0 - core_w[..., None]) + lash_col[None, None, :] * core_w[..., None]
        # Smooth feathered blend across hole edge
        blend = np.clip(box_blur_2d(hole.astype(np.float32), r=2), 0.0, 1.0)
        out = out * (1.0 - blend[..., None]) + patch * blend[..., None]
    return out


# ==============================================================================
# Stage 2: Seamless 512x512 Photographic Macro Fur Tile Extraction
# ==============================================================================

def build_seamless_macro_fur_tile(macro_rgb):
    """Extract the ultra-clean central straight-down silky fur region from
    ragdoll_fur_macro_tile_4k and wrap into a 100% seamless 512x512 zero-mean
    high-pass photographic strand luminance + clump height tile!
    """
    Hm, Wm, _ = macro_rgb.shape
    lum = (0.299 * macro_rgb[..., 0] + 0.587 * macro_rgb[..., 1] + 0.114 * macro_rgb[..., 2]).astype(np.float32)

    # Crop central vertical-flow strip: 512 + 128 vertical overlap, 512 + 64 horizontal overlap
    # Center of image has cleanest vertical strand alignment (3.07x anisotropy!)
    ov_y, ov_x = 128, 64
    T = 512
    y0 = max(0, (Hm - (T + ov_y)) // 2 + 20)
    x0 = max(0, (Wm - (T + ov_x)) // 2)
    crop = lum[y0 : y0 + T + ov_y, x0 : x0 + T + ov_x].copy()

    # High-pass (fine individual strands) & Mid-pass (silky hair clumps) BEFORE tile wrap
    # so macro illumination gradient across the photo is 100% removed!
    blur_fine = box_blur_2d(crop, r=10)
    blur_mid = box_blur_2d(crop, r=32)
    hp = crop - blur_fine               # crisp individual hair fibers (~4-10px wide!)
    mp = blur_fine - blur_mid           # silky hair lock clumps (~15-35px wide!)

    def wrap_seamless(arr2d, ox, oy):
        # Variance-preserving raised-cosine wrap in Y then X (zero contrast dip at wrap seam!)
        h_in, w_in = arr2d.shape
        out_h = h_in - oy
        out_w = w_in - ox
        # Wrap Y
        ty = np.linspace(0.0, 1.0, oy, dtype=np.float32)[:, None]
        wy_a = np.cos(0.5 * math.pi * ty)  # 1 -> 0
        wy_b = np.sin(0.5 * math.pi * ty)  # 0 -> 1  (wy_a^2 + wy_b^2 == 1 -> variance preserving!)
        tmp = arr2d[:out_h, :].copy()
        tmp[:oy, :] = arr2d[:oy, :] * wy_b + arr2d[out_h : out_h + oy, :] * wy_a
        # Wrap X
        tx = np.linspace(0.0, 1.0, ox, dtype=np.float32)[None, :]
        wx_a = np.cos(0.5 * math.pi * tx)
        wx_b = np.sin(0.5 * math.pi * tx)
        res = tmp[:, :out_w].copy()
        res[:, :ox] = tmp[:, :ox] * wx_b + tmp[:, out_w : out_w + ox] * wx_a
        return res

    hp_tile = wrap_seamless(hp, ov_x, ov_y)
    mp_tile = wrap_seamless(mp, ov_x, ov_y)

    # Zero-mean & unit-std normalize both photographic tiles
    hp_tile = (hp_tile - hp_tile.mean()) / max(float(hp_tile.std()), 1e-6)
    mp_tile = (mp_tile - mp_tile.mean()) / max(float(mp_tile.std()), 1e-6)

    # Mild edge-sharpening on hp_tile so individual silky fibers pop crisply at 1:1 4K!
    hp_blur1 = box_blur_2d(hp_tile, r=1)
    hp_tile = hp_tile + 0.35 * (hp_tile - hp_blur1)
    hp_tile = (hp_tile - hp_tile.mean()) / max(float(hp_tile.std()), 1e-6)

    # Check anisotropy after seamless wrap
    gx = float(np.abs(hp_tile[:, 1:] - hp_tile[:, :-1]).mean())
    gy = float(np.abs(hp_tile[1:, :] - hp_tile[:-1, :]).mean())
    print(f"  [Macro Fur Tile] Seamless {T}x{T} photographic strand tile ready (anisotropy gx/gy={gx/max(gy,1e-6):.2f})", flush=True)
    return hp_tile.astype(np.float32), mp_tile.astype(np.float32)


# ==============================================================================
# Stage 3: Fast Vectorized 4096x4096 UV Rasterizer
# ==============================================================================

def rasterize_cat_uv_4k(cat_obj, tex_w=4096, tex_h=4096):
    """Fast vectorized UV rasterizer onto 4096x4096 using compact (tri_id, bary0, bary1) pass
    followed by single-shot vectorized attribute interpolation!
    """
    t_r0 = time.time()
    mesh = cat_obj.data
    mesh.calc_tangents(uvmap="UVMap")

    n_verts = len(mesh.vertices)
    n_polys = len(mesh.polygons)
    n_loops = len(mesh.loops)
    assert n_loops == n_polys * 3, f"Expected pure triangles: loops={n_loops}, polys={n_polys}"

    v_co = np.empty(n_verts * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", v_co)
    v_co = v_co.reshape(-1, 3)

    v_fa = np.empty(n_verts * 3, dtype=np.float32)
    mesh.attributes["_FURATTR"].data.foreach_get("vector", v_fa)
    v_fa = v_fa.reshape(-1, 3)

    loop_vidx = np.empty(n_loops, dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_vidx)
    tri_vidx = loop_vidx.reshape(n_polys, 3)

    loop_uv = np.empty(n_loops * 2, dtype=np.float32)
    mesh.uv_layers["UVMap"].data.foreach_get("uv", loop_uv)
    loop_uv = loop_uv.reshape(n_polys, 3, 2)

    loop_nrm = np.empty(n_loops * 3, dtype=np.float32)
    mesh.loops.foreach_get("normal", loop_nrm)
    loop_nrm = loop_nrm.reshape(n_polys, 3, 3)

    loop_tan = np.empty(n_loops * 3, dtype=np.float32)
    mesh.loops.foreach_get("tangent", loop_tan)
    loop_tan = loop_tan.reshape(n_polys, 3, 3)

    loop_bsign = np.empty(n_loops, dtype=np.float32)
    mesh.loops.foreach_get("bitangent_sign", loop_bsign)
    loop_bsign = loop_bsign.reshape(n_polys, 3)
    loop_bit = np.cross(loop_nrm, loop_tan) * loop_bsign[..., None]

    # Convert UVs to pixel coords [0..W-1, 0..H-1]
    px_u = loop_uv[..., 0] * float(tex_w - 1)
    px_v = loop_uv[..., 1] * float(tex_h - 1)

    u0_a = np.maximum(0, np.floor(px_u.min(axis=1)).astype(np.int32))
    u1_a = np.minimum(tex_w - 1, np.ceil(px_u.max(axis=1)).astype(np.int32))
    v0_a = np.maximum(0, np.floor(px_v.min(axis=1)).astype(np.int32))
    v1_a = np.minimum(tex_h - 1, np.ceil(px_v.max(axis=1)).astype(np.int32))

    ax_a, ay_a = px_u[:, 0], px_v[:, 0]
    bx_a, by_a = px_u[:, 1], px_v[:, 1]
    cx_a, cy_a = px_u[:, 2], px_v[:, 2]
    denom_a = (by_a - cy_a) * (ax_a - cx_a) + (cx_a - bx_a) * (ay_a - cy_a)
    valid_tri = (np.abs(denom_a) > 1e-7) & (u1_a >= u0_a) & (v1_a >= v0_a)
    inv_d_a = np.where(valid_tri, 1.0 / np.where(valid_tri, denom_a, 1.0), 0.0)

    tri_id = np.full((tex_h, tex_w), -1, dtype=np.int32)
    bary0 = np.zeros((tex_h, tex_w), dtype=np.float32)
    bary1 = np.zeros((tex_h, tex_w), dtype=np.float32)

    # Pre-allocated 1D range arrays to avoid per-triangle np.arange overhead!
    x_lut = np.arange(tex_w, dtype=np.float32)
    y_lut = np.arange(tex_h, dtype=np.float32)

    # Sort triangles so hidden downward-facing underbelly/armpit creases (N.z < -0.55) rasterize FIRST
    # and visible exterior surfaces (outer legs, torso flanks, head/face/ears) rasterize LAST,
    # guaranteeing visible exterior surfaces win any minor Smart-UV overlap!
    tri_n_mean = loop_nrm.mean(axis=1)
    tri_c_mean = v_co[tri_vidx].mean(axis=1)
    tri_prio = np.where(tri_n_mean[:, 2] < -0.55, 0, 1) + np.where((tri_c_mean[:, 1] < -0.16) & (tri_c_mean[:, 2] > 0.25), 1, 0)
    good_tris = np.nonzero(valid_tri)[0]
    good_tris = good_tris[np.argsort(tri_prio[good_tris], kind="stable")]
    for ti in good_tris:
        x0 = int(u0_a[ti])
        x1 = int(u1_a[ti]) + 1
        y0 = int(v0_a[ti])
        y1 = int(v1_a[ti]) + 1
        ax = float(ax_a[ti])
        ay = float(ay_a[ti])
        bx = float(bx_a[ti])
        by = float(by_a[ti])
        cx = float(cx_a[ti])
        cy = float(cy_a[ti])
        inv_d = float(inv_d_a[ti])

        dx = x_lut[x0:x1][None, :] - cx
        dy = y_lut[y0:y1][:, None] - cy
        w0 = ((by - cy) * dx + (cx - bx) * dy) * inv_d
        w1 = ((cy - ay) * dx + (ax - cx) * dy) * inv_d
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.015) & (w1 >= -0.015) & (w2 >= -0.015)
        if not inside.any():
            continue
        sub_tid = tri_id[y0:y1, x0:x1]
        sub_b0 = bary0[y0:y1, x0:x1]
        sub_b1 = bary1[y0:y1, x0:x1]
        w0c = np.clip(w0[inside], 0.0, 1.0)
        w1c = np.clip(w1[inside], 0.0, 1.0)
        w2c = np.clip(w2[inside], 0.0, 1.0)
        ws = w0c + w1c + w2c + 1e-8
        sub_tid[inside] = ti
        sub_b0[inside] = w0c / ws
        sub_b1[inside] = w1c / ws

    uv_valid = tri_id >= 0
    vy, vx = np.nonzero(uv_valid)
    t_idx = tri_id[vy, vx]
    wb0 = bary0[vy, vx][:, None]
    wb1 = bary1[vy, vx][:, None]
    wb2 = (1.0 - bary0[vy, vx] - bary1[vy, vx])[:, None]

    # Single-shot vectorized interpolation ONLY on valid texels!
    tri_pos = v_co[tri_vidx]
    tri_fa = v_fa[tri_vidx]

    P = wb0 * tri_pos[t_idx, 0] + wb1 * tri_pos[t_idx, 1] + wb2 * tri_pos[t_idx, 2]
    N = norm3(wb0 * loop_nrm[t_idx, 0] + wb1 * loop_nrm[t_idx, 1] + wb2 * loop_nrm[t_idx, 2])
    T_raw = wb0 * loop_tan[t_idx, 0] + wb1 * loop_tan[t_idx, 1] + wb2 * loop_tan[t_idx, 2]
    B_raw = wb0 * loop_bit[t_idx, 0] + wb1 * loop_bit[t_idx, 1] + wb2 * loop_bit[t_idx, 2]
    FA = wb0 * tri_fa[t_idx, 0] + wb1 * tri_fa[t_idx, 1] + wb2 * tri_fa[t_idx, 2]

    # Gram-Schmidt orthonormal tangent frame
    T = norm3(T_raw - np.sum(T_raw * N, axis=-1, keepdims=True) * N)
    B_orth = np.cross(N, T)
    b_sgn = np.where(np.sum(B_orth * B_raw, axis=-1, keepdims=True) < 0.0, -1.0, 1.0)
    B = norm3(B_orth * b_sgn)

    del tri_id, bary0, bary1
    print(
        f"[Raster 4K] Rasterized {n_polys:,} tris -> {tex_w}x{tex_h} in {time.time()-t_r0:.2f}s "
        f"(valid={len(vy):,} px = {100.0*len(vy)/(tex_w*tex_h):.1f}% coverage)",
        flush=True,
    )
    return uv_valid, vy, vx, P, N, T, B, FA


# ==============================================================================
# Stage 4: Exact Anatomical Feline Combing Flow Field (World Space)
# ==============================================================================

def compute_anatomical_feline_flow(P, N, lm):
    """Exact anatomical feline combing field radiating from nose, parting around eyes,
    sweeping over brow/cheeks/ears/mane/torso/limbs/tail (vectorized on valid 1D arrays).
    """
    M = len(P)
    eye_mid = np.array(lm["eye_mid"], dtype=np.float32)
    eye_l = np.array(lm["eye_L"], dtype=np.float32)
    eye_r = np.array(lm["eye_R"], dtype=np.float32)
    nose_tip = np.array(lm["nose_tip"], dtype=np.float32)
    ear_z_lo = float(eye_mid[2] + 0.028)
    tail_pts = np.array(lm["tail_pts"], dtype=np.float32)

    # 1) Default torso/back: sleek caudal (+Y) with gentle lateral drape (-Z) on flanks
    flow = np.zeros((M, 3), dtype=np.float32)
    # Smooth C2 lateral sign across X=0 midline so chin/chest/spine have ZERO parting crease!
    side_x = np.tanh(P[:, 0] / 0.020).astype(np.float32)
    flow[:, 0] = side_x * 0.07
    flow[:, 1] = 0.92
    flow[:, 2] = -0.34 * smoothstep(0.022, 0.078, np.abs(P[:, 0]))

    # 2) Snowy chest mane & neck ruff: cascading gracefully downward & slightly outward
    chest_w = (
        smoothstep(0.015, -0.065, P[:, 1])
        * smoothstep(0.115, 0.165, P[:, 2])
        * (1.0 - smoothstep(0.265, 0.315, P[:, 2]))
    )
    chest_flow = norm3(np.stack([
        side_x * (0.24 * smoothstep(0.005, 0.050, np.abs(P[:, 0]))),
        np.full(M, 0.18, dtype=np.float32),
        np.full(M, -0.95, dtype=np.float32),
    ], axis=-1))
    flow = flow * (1.0 - chest_w[:, None]) + chest_flow * chest_w[:, None]

    # 3) Head & Face: radiating from nose bridge, parting cleanly around both eyes,
    #    sweeping upward/back over brow & crown, sweeping outward/down across plush cheeks!
    rel_e = P - eye_mid[None, :]
    d_h = np.linalg.norm(rel_e, axis=1)
    head_w = 1.0 - smoothstep(0.090, 0.132, d_h)

    rel_n = P - nose_tip[None, :]
    nose_rad = norm3(rel_n)
    brow_up = smoothstep(-0.006, 0.024, rel_e[:, 2])
    cheek_lat = smoothstep(0.024, 0.058, np.abs(rel_e[:, 0]))

    face_flow = norm3(
        nose_rad * 0.56
        + np.stack([
            side_x * (0.34 * (1.0 - 0.65 * brow_up) + 0.18 * cheek_lat),
            np.full(M, 0.56, dtype=np.float32),
            0.30 * brow_up - 0.36 * (1.0 - brow_up),
        ], axis=-1)
    )

    # Gentle orbital swirl parting right around both eyes so brow/cheek hairs sweep smoothly around lids!
    for s_eye, ep in [(1.0, eye_l), (-1.0, eye_r)]:
        re = P - ep[None, :]
        de = np.linalg.norm(re, axis=1)
        orb_w = (1.0 - smoothstep(0.0135, 0.026, de)) * head_w
        if np.any(orb_w > 1e-4):
            # Above eye -> sweep laterally & slightly up; below eye -> sweep laterally & slightly down
            above = smoothstep(-0.004, 0.006, re[:, 2])
            orb_dir = norm3(np.stack([
                np.full(M, s_eye * 0.72, dtype=np.float32),
                np.full(M, 0.55, dtype=np.float32),
                0.35 * above - 0.32 * (1.0 - above),
            ], axis=-1))
            face_flow = norm3(face_flow * (1.0 - 0.55 * orb_w[:, None]) + orb_dir * (0.55 * orb_w[:, None]))

    flow = flow * (1.0 - head_w[:, None]) + face_flow * head_w[:, None]

    # 4) Ears: flowing upward & slightly outward toward rounded Ragdoll ear tips!
    ear_w = (
        smoothstep(ear_z_lo - 0.008, ear_z_lo + 0.014, P[:, 2])
        * smoothstep(eye_mid[1] + 0.095, eye_mid[1] + 0.055, P[:, 1])
    )
    ear_flow = norm3(np.stack([
        side_x * 0.32,
        np.full(M, 0.10, dtype=np.float32),
        np.full(M, 0.94, dtype=np.float32),
    ], axis=-1))
    flow = flow * (1.0 - ear_w[:, None]) + ear_flow * ear_w[:, None]

    # 5) Legs & Paws: sleek downward flow curving forward over toes!
    leg_w = 1.0 - smoothstep(0.140, 0.195, P[:, 2])
    paw_w = 1.0 - smoothstep(0.018, 0.045, P[:, 2])
    leg_flow = norm3(np.stack([
        side_x * 0.06,
        0.14 * (1.0 - paw_w) - 0.50 * paw_w,
        np.full(M, -0.94, dtype=np.float32),
    ], axis=-1))
    flow = flow * (1.0 - leg_w[:, None]) + leg_flow * leg_w[:, None]

    # 6) Tail: flowing along actual 8-point tail spline tangent from base toward tip!
    tail_w = smoothstep(0.145, 0.185, P[:, 1]) * smoothstep(0.232, 0.275, P[:, 2])
    t_seg_dirs = norm3(np.diff(tail_pts, axis=0))  # (7, 3)
    # Closest segment along tail by height z
    tz = tail_pts[:, 2]
    seg_i = np.clip(np.searchsorted(tz, P[:, 2]) - 1, 0, len(t_seg_dirs) - 1)
    tail_flow = t_seg_dirs[seg_i]
    flow = flow * (1.0 - tail_w[:, None]) + tail_flow * tail_w[:, None]

    # Project onto local surface tangent plane cleanly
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


# ==============================================================================
# Stage 5: Landmark-Locked Multi-View Projection (Front + Side + Top + Tail!)
# ==============================================================================

def eval_tail_arc_coords(P, lm):
    """Project 3D points onto the 8-point upright tail spline (extended to z=0.505 tip).
    Returns:
      tail_w: [0..1] smooth mask for tail region
      s_tail: [0..1] normalized arc-length from base (0) to tip (1)
      r_lat_yz: signed lateral offset across tail in YZ plane (normalized by ~0.032m)
      r_lat_x:  signed lateral offset across tail in X (normalized by ~0.032m)
    """
    pts = list(lm["tail_pts"])
    # Extend last segment smoothly to actual mesh tip (~z=0.503)
    p_prev = np.array(pts[-2], dtype=np.float32)
    p_last = np.array(pts[-1], dtype=np.float32)
    d_end = (p_last - p_prev) / max(float(np.linalg.norm(p_last - p_prev)), 1e-6)
    p_tip = p_last + d_end * 0.028
    pts_arr = np.vstack([np.array(pts, dtype=np.float32), p_tip[None, :]])  # (9, 3)

    # Dense 65-sample polyline for super smooth arc-length projection
    t_orig = np.linspace(0.0, 1.0, len(pts_arr), dtype=np.float32)
    t_dense = np.linspace(0.0, 1.0, 65, dtype=np.float32)
    spine = np.stack([np.interp(t_dense, t_orig, pts_arr[:, k]) for k in range(3)], axis=-1).astype(np.float32)
    seg_lens = np.linalg.norm(np.diff(spine, axis=0), axis=1)
    arc = np.concatenate([[0.0], np.cumsum(seg_lens)])
    arc /= max(float(arc[-1]), 1e-6)
    tang = np.gradient(spine, axis=0)
    tang = norm3(tang)

    # Only compute detailed spline projection for candidate tail points (strictly |x| clamped off snowy rear hips!)
    tail_w = (
        smoothstep(0.145, 0.178, P[:, 1])
        * smoothstep(0.236, 0.275, P[:, 2])
        * (1.0 - smoothstep(0.044, 0.068, np.abs(P[:, 0])))
    )
    cand = tail_w > 1e-4
    s_tail = np.zeros(len(P), dtype=np.float32)
    r_lat_yz = np.zeros(len(P), dtype=np.float32)
    r_lat_x = np.zeros(len(P), dtype=np.float32)

    if np.any(cand):
        Pc = P[cand]
        # Chunked nearest spine point to keep peak RAM tiny
        n_c = len(Pc)
        best_i = np.empty(n_c, dtype=np.int32)
        chunk = 100000
        for i0 in range(0, n_c, chunk):
            i1 = min(n_c, i0 + chunk)
            d2 = np.sum((Pc[i0:i1, None, :] - spine[None, :, :]) ** 2, axis=-1)
            best_i[i0:i1] = np.argmin(d2, axis=1)
        sp_c = spine[best_i]
        tg_c = tang[best_i]
        rel = Pc - sp_c
        # Refine arc-length smoothly by projecting rel onto local tangent
        s_ref = np.clip(arc[best_i] + np.sum(rel * tg_c, axis=-1) / float(seg_lens.sum() + 1e-6), 0.0, 1.0)
        # Signed perpendicular in YZ plane: perp_yz = (-tg_z, tg_y)
        tyz_len = np.maximum(np.hypot(tg_c[:, 1], tg_c[:, 2]), 1e-6)
        perp_y = -tg_c[:, 2] / tyz_len
        perp_z = tg_c[:, 1] / tyz_len
        lat_yz = (rel[:, 1] * perp_y + rel[:, 2] * perp_z) / 0.032
        lat_x = rel[:, 0] / 0.032

        s_tail[cand] = s_ref
        r_lat_yz[cand] = np.clip(lat_yz, -0.60, 0.60)
        r_lat_x[cand] = np.clip(lat_x, -0.60, 0.60)

    return tail_w, s_tail, r_lat_yz, r_lat_x


def project_multiview_ragdoll(P, N, FA, lm, front_rgb, front_a, side_rgb, side_a, top_rgb, top_a):
    """Landmark-locked multi-view projection with seamless normal-confidence blending,
    upright-to-curved tail mapping, underbelly anatomical fallback, and socket/nose cleanup!
    """
    t_p0 = time.time()
    M = len(P)
    eye_l = np.array(lm["eye_L"], dtype=np.float32)
    eye_r = np.array(lm["eye_R"], dtype=np.float32)
    eye_mid = np.array(lm["eye_mid"], dtype=np.float32)
    nose_tip = np.array(lm["nose_tip"], dtype=np.float32)
    ear_l_tip = np.array(lm["ear_L_tip"], dtype=np.float32)
    ear_r_tip = np.array(lm["ear_R_tip"], dtype=np.float32)

    # ------------------------------------------------------------------
    # 1. FRONT VIEW (-Y): Exact lock to eye_R, eye_L, nose_tip + v5.1 forehead/cheek/ear lock!
    #    Photo eye_R=(0.3845, 0.4366), eye_L=(0.6134, 0.4373), nose=(0.4988, 0.5517)
    # ------------------------------------------------------------------
    scale_fx = (0.6134 - 0.3845) / max(float(eye_l[0] - eye_r[0]), 1e-6)
    scale_fz = (0.5517 - 0.4370) / max(float(eye_mid[2] - nose_tip[2]), 1e-6)

    dx_eye = P[:, 0] - eye_mid[0]
    dx_abs = np.abs(dx_eye)

    # (a) Smooth outer-cheek & temple soft-knee compression for v5.1 broad cloud cheeks (|x| up to 83mm):
    #     Zero change inside |x| <= 36mm (eyes, nose, muzzle, blaze untouched!), keeps wide cheeks 100%
    #     inside the front photo's smoky chocolate-seal cheek silhouette (alp_f == 1.0)!
    cheek_band = smoothstep(0.265, 0.305, P[:, 2]) * (1.0 - smoothstep(0.375, 0.402, P[:, 2]))
    dx_over = np.maximum(0.0, dx_abs - 0.036)
    dx_adj = np.sign(dx_eye) * (dx_abs - dx_over * (0.34 * cheek_band))

    blaze_z_w = smoothstep(0.358, 0.380, P[:, 2]) * (1.0 - smoothstep(0.398, 0.416, P[:, 2]))
    blaze_x_w = 1.0 - smoothstep(0.018, 0.042, dx_abs)
    u_f = 0.49895 + dx_adj * scale_fx * (1.0 + 0.16 * blaze_z_w * blaze_x_w)

    dz_eye = P[:, 2] - eye_mid[2]
    dz_above = np.maximum(0.0, dz_eye)
    dz_eff = dz_eye + dz_above * (0.042 * smoothstep(0.004, 0.032, dz_above) * (1.0 - smoothstep(0.048, 0.075, dz_above)))
    dz_tall_ear = np.maximum(0.0, P[:, 2] - 0.408)
    v_f = 0.4370 - dz_eff * scale_fz + dz_tall_ear * (0.24 * scale_fz)

    d_nose_xy = np.hypot(P[:, 0] - nose_tip[0], P[:, 2] - nose_tip[2])
    w_nose_lock = 1.0 - smoothstep(0.012, 0.032, d_nose_xy)
    nose_u_err = (0.4988 - (0.49895 + (nose_tip[0] - eye_mid[0]) * scale_fx))
    u_f += nose_u_err * w_nose_lock

    w_ear_z = smoothstep(0.386, 0.410, P[:, 2]) * smoothstep(-0.155, -0.192, P[:, 1])
    w_ear_r = w_ear_z * smoothstep(-0.020, -0.034, P[:, 0])
    w_ear_l = w_ear_z * smoothstep(0.020, 0.034, P[:, 0])
    u_ear_r = np.interp(P[:, 0], [-0.082, -0.070, -0.056, -0.036, -0.020], [0.218, 0.224, 0.248, 0.342, 0.404]).astype(np.float32)
    u_ear_l = np.interp(P[:, 0], [0.020, 0.036, 0.056, 0.070, 0.082], [0.596, 0.658, 0.752, 0.776, 0.782]).astype(np.float32)
    u_f = u_f * (1.0 - w_ear_r - w_ear_l) + u_ear_r * w_ear_r + u_ear_l * w_ear_l

    in_f = (u_f >= 0.002) & (u_f <= 0.998) & (v_f >= 0.002) & (v_f <= 0.998)
    col_f = bilinear_sample(front_rgb, u_f, v_f)
    alp_f = np.where(in_f, bilinear_sample(front_a, u_f, v_f), 0.0)
    edge_fade_f = (1.0 - smoothstep(0.93, 0.995, v_f)) * smoothstep(0.005, 0.03, v_f)
    dom_f = smoothstep(-0.050, -0.110, P[:, 1]) * smoothstep(0.145, 0.200, P[:, 2])
    n_f = np.maximum(0.0, -N[:, 1])
    face_core = (
        smoothstep(-0.172, -0.205, P[:, 1])
        * smoothstep(0.270, 0.305, P[:, 2])
        * (1.0 - smoothstep(0.410, 0.424, P[:, 2]))
        * (1.0 - smoothstep(0.078, 0.098, np.abs(P[:, 0])))
    )
    ear_front_w = (
        smoothstep(eye_mid[2] + 0.024, eye_mid[2] + 0.046, P[:, 2])
        * smoothstep(-0.170, -0.205, P[:, 1])
        * smoothstep(-0.05, -0.35, N[:, 1])
    )
    n_f_face = (n_f ** 3.2) * (1.0 - 0.65 * face_core) + (n_f ** 2.1) * (0.65 * face_core)
    w_f = (np.maximum(n_f_face, 0.85 * ear_front_w)) * alp_f * dom_f * edge_fade_f * (1.0 + 2.4 * face_core + 1.4 * ear_front_w)

    # ------------------------------------------------------------------
    # 2. SIDE VIEW (+X right & mirrored -X left) + UPRIGHT TAIL ARC-LENGTH LOCK!
    # ------------------------------------------------------------------
    y_knots_s = np.array([-0.30, float(nose_tip[1]), float(eye_mid[1]), -0.210, -0.100, 0.020, 0.160, 0.193, 0.25], dtype=np.float32)
    u_knots_s = np.array([0.895, 0.867,              0.829,             0.796,  0.668,  0.505, 0.320, 0.280, 0.22], dtype=np.float32)
    u_s = np.interp(P[:, 1], y_knots_s, u_knots_s).astype(np.float32)

    leg_z_w = 1.0 - smoothstep(0.115, 0.165, P[:, 2])
    is_fleg = leg_z_w * (1.0 - smoothstep(-0.02, 0.03, P[:, 1]))
    is_hleg = leg_z_w * smoothstep(0.04, 0.09, P[:, 1])
    u_fleg_ctr = 0.680 - 0.024 * np.clip(P[:, 2] / 0.15, 0.0, 1.0)
    u_fleg = u_fleg_ctr + np.clip((u_s - 0.660) * 0.48, -0.028, 0.028)
    u_hleg_ctr = 0.326 - 0.016 * np.sin(np.clip(P[:, 2] / 0.15, 0.0, 1.0) * math.pi)
    u_hleg = u_hleg_ctr + np.clip((u_s - 0.320) * 0.46, -0.025, 0.025)
    u_s = u_s * (1.0 - is_fleg - is_hleg) + u_fleg * is_fleg + u_hleg * is_hleg

    z_knots_body = np.array([-0.02, 0.000, 0.070, 0.115, 0.230, 0.355, 0.435], dtype=np.float32)
    v_knots_body = np.array([0.895, 0.875, 0.778, 0.688, 0.525, 0.348, 0.215], dtype=np.float32)
    v_s_body = np.interp(P[:, 2], z_knots_body, v_knots_body).astype(np.float32)

    z_knots_head = np.array([0.160, 0.250, 0.290, float(nose_tip[2]), float(eye_mid[2]), 0.390, 0.440, 0.470], dtype=np.float32)
    v_knots_head = np.array([0.625, 0.495, 0.430, 0.3654,             0.3284,            0.282, 0.208, 0.180], dtype=np.float32)
    v_s_head = np.interp(P[:, 2], z_knots_head, v_knots_head).astype(np.float32)

    head_y_blend = smoothstep(-0.140, -0.195, P[:, 1])
    v_s = v_s_body * (1.0 - head_y_blend) + v_s_head * head_y_blend

    tail_w, s_tail, r_lat_yz, r_lat_x = eval_tail_arc_coords(P, lm)
    s_k = np.array([0.00, 0.15, 0.35, 0.55, 0.75, 0.90, 1.00], dtype=np.float32)
    tu_k = np.array([0.260, 0.238, 0.206, 0.170, 0.130, 0.098, 0.080], dtype=np.float32)
    tv_k = np.array([0.485, 0.565, 0.658, 0.715, 0.735, 0.728, 0.726], dtype=np.float32)
    tu_c = np.interp(s_tail, s_k, tu_k).astype(np.float32)
    tv_c = np.interp(s_tail, s_k, tv_k).astype(np.float32)
    dtu = np.gradient(tu_k)
    dtv = np.gradient(tv_k)
    dtl = np.maximum(np.hypot(dtu, dtv), 1e-6)
    pu_k = -dtv / dtl
    pv_k = dtu / dtl
    pu = np.interp(s_tail, s_k, pu_k).astype(np.float32)
    pv = np.interp(s_tail, s_k, pv_k).astype(np.float32)
    tip_taper = 1.0 - 0.75 * smoothstep(0.68, 1.0, s_tail)
    u_s_tail = tu_c + (r_lat_yz * tip_taper) * 0.022 * pu
    v_s_tail = tv_c + (r_lat_yz * tip_taper) * 0.022 * pv

    in_s = (u_s >= 0.002) & (u_s <= 0.998) & (v_s >= 0.002) & (v_s <= 0.998)
    col_s_body = bilinear_sample(side_rgb, u_s, v_s)
    alp_s_body = np.where(in_s, bilinear_sample(side_a, u_s, v_s), 0.0)

    col_s_tail = bilinear_sample(side_rgb, u_s_tail, v_s_tail)
    alp_s_tail = bilinear_sample(side_a, u_s_tail, v_s_tail)

    col_s = col_s_body * (1.0 - tail_w[:, None]) + col_s_tail * tail_w[:, None]
    alp_s = alp_s_body * (1.0 - tail_w) + alp_s_tail * tail_w

    leg_cyl = (1.0 - smoothstep(0.11, 0.16, P[:, 2])) * (0.28 + 0.72 * (np.abs(N[:, 0]) ** 1.8))
    front_brow_protect = (
        smoothstep(-0.205, -0.232, P[:, 1])
        * smoothstep(0.320, 0.350, P[:, 2])
        * (1.0 - smoothstep(0.404, 0.420, P[:, 2]))
        * smoothstep(-0.25, -0.55, N[:, 1])
    )
    body_side_n = np.maximum(np.abs(N[:, 0]) ** 3.2, leg_cyl * 0.85) * (1.0 - 0.88 * ear_front_w) * (1.0 - 0.60 * front_brow_protect)
    tail_side_n = 0.45 + 0.55 * (np.abs(N[:, 0]) ** 1.5)
    w_s = (body_side_n * (1.0 - tail_w) + tail_side_n * tail_w) * alp_s

    # ------------------------------------------------------------------
    # 3. TOP VIEW (+Z): Crown, nape, back of ears, dorsal fawn saddle, rump & tail!
    # ------------------------------------------------------------------
    y_knots_t = np.array([-0.29, -0.2687, -0.212, -0.100, 0.020, 0.193, 0.25], dtype=np.float32)
    u_knots_t = np.array([0.935, 0.915,   0.834,  0.685,  0.535, 0.340, 0.28], dtype=np.float32)
    u_t = np.interp(P[:, 1], y_knots_t, u_knots_t).astype(np.float32)

    u_mid_k = np.array([0.05, 0.34, 0.53, 0.68, 0.834, 0.92], dtype=np.float32)
    v_mid_k = np.array([0.515, 0.520, 0.525, 0.525, 0.490, 0.490], dtype=np.float32)
    v_mid_t = np.interp(u_t, u_mid_k, v_mid_k).astype(np.float32)

    sx_k = np.array([-0.27, -0.212, -0.130, 0.020, 0.193], dtype=np.float32)
    sv_k = np.array([1.22,  1.26,   1.36,   1.42,  1.34], dtype=np.float32)
    scale_tx = np.interp(P[:, 1], sx_k, sv_k).astype(np.float32)
    ear_top_w = smoothstep(0.388, 0.410, P[:, 2]) * smoothstep(-0.160, -0.195, P[:, 1]) * smoothstep(0.020, 0.036, np.abs(P[:, 0]))
    px_top = P[:, 0] * (1.0 - 0.18 * ear_top_w)
    v_t = v_mid_t - px_top * scale_tx
    u_t = u_t * (1.0 - 0.40 * ear_top_w) + np.clip(u_t, 0.818, 0.846) * (0.40 * ear_top_w)

    u_t_tail = 0.300 - s_tail * (0.300 - 0.068)
    v_t_tail = 0.515 - (r_lat_x * tip_taper) * 0.028

    in_t = (u_t >= 0.002) & (u_t <= 0.998) & (v_t >= 0.002) & (v_t <= 0.998)
    col_t_body = bilinear_sample(top_rgb, u_t, v_t)
    alp_t_body = np.where(in_t, bilinear_sample(top_a, u_t, v_t), 0.0)
    col_t_tail = bilinear_sample(top_rgb, u_t_tail, v_t_tail)
    alp_t_tail = bilinear_sample(top_a, u_t_tail, v_t_tail)

    col_t = col_t_body * (1.0 - tail_w[:, None]) + col_t_tail * tail_w[:, None]
    alp_t = alp_t_body * (1.0 - tail_w) + alp_t_tail * tail_w

    ear_back_w = (
        smoothstep(eye_mid[2] + 0.026, eye_mid[2] + 0.058, P[:, 2])
        * smoothstep(-0.155, -0.195, P[:, 1])
        * smoothstep(0.05, 0.45, N[:, 1])
    )
    n_t = np.maximum(np.maximum(0.0, N[:, 2]) ** 3.2, 0.85 * ear_back_w)
    forehead_mask_protect = (
        smoothstep(-0.192, -0.222, P[:, 1])
        * (1.0 - smoothstep(0.408, 0.422, P[:, 2]))
        * smoothstep(-0.10, -0.45, N[:, 1])
    )
    suppress_face_top = (1.0 - 0.95 * np.maximum(face_core, forehead_mask_protect)) * (1.0 - 0.94 * ear_front_w)
    tail_top_n = 0.35 + 0.65 * (np.maximum(0.0, N[:, 2]) ** 1.5 + np.maximum(0.0, N[:, 1]) ** 1.5)
    w_t = (n_t * suppress_face_top * (1.0 - tail_w) + tail_top_n * tail_w) * alp_t

    # Eye distances calibrated for v6 large bright Ragdoll eyes (R_GLOBE=13.0mm!)
    d_eye = np.minimum(
        np.linalg.norm(P - eye_l[None, :], axis=1),
        np.linalg.norm(P - eye_r[None, :], axis=1),
    )
    orb_rim_w = 1.0 - smoothstep(0.0148, 0.0196, d_eye)
    w_f = np.maximum(w_f, 0.85 * orb_rim_w * alp_f)
    w_s = w_s * (1.0 - 0.95 * orb_rim_w)
    w_t = w_t * (1.0 - 0.98 * orb_rim_w)

    # ------------------------------------------------------------------
    # 4. Seamless Anatomical Ragdoll Fallback (under-belly, under-chin, inner legs, armpits!)
    # ------------------------------------------------------------------
    col_snow = np.array([0.920, 0.898, 0.866], dtype=np.float32)   # snowy creamy Ragdoll belly/chest/paws
    col_fawn = np.array([0.765, 0.688, 0.602], dtype=np.float32)   # warm fawn-taupe saddle transition
    col_seal = np.array([0.235, 0.178, 0.145], dtype=np.float32)   # soft chocolate-seal tail/ears
    col_ear_tip = np.array([0.135, 0.098, 0.076], dtype=np.float32)  # rich dark chocolate-seal ear tip
    lash_dark = np.array([0.185, 0.135, 0.108], dtype=np.float32)  # subtle warm chocolate-seal lash margin

    fb_col = np.broadcast_to(col_snow, (M, 3)).copy()
    fb_fawn_w = smoothstep(0.195, 0.265, P[:, 2]) * smoothstep(-0.145, -0.075, P[:, 1]) * (1.0 - smoothstep(0.155, 0.195, P[:, 1]))
    fb_col = fb_col * (1.0 - fb_fawn_w[:, None]) + col_fawn[None, :] * fb_fawn_w[:, None]
    fb_seal_w = np.maximum(tail_w, ear_back_w)
    fb_col = fb_col * (1.0 - fb_seal_w[:, None]) + col_seal[None, :] * fb_seal_w[:, None]
    fb_col = fb_col * (1.0 - orb_rim_w[:, None]) + lash_dark[None, :] * orb_rim_w[:, None]

    w_photo = w_f + w_s + w_t
    w_fb = 0.014 * (1.0 - smoothstep(0.015, 0.14, w_photo)) + 1e-5
    w_tot = w_photo + w_fb
    rgb = (
        col_f * w_f[:, None]
        + col_s * w_s[:, None]
        + col_t * w_t[:, None]
        + fb_col * w_fb[:, None]
    ) / w_tot[:, None]

    # ------------------------------------------------------------------
    # 5. v6 PHOTO-EXACT FACE & BIB POLISH:
    #    (a) Delicate warm chocolate lash line strictly inside socket (keeps inner white blaze RAZOR CLEAN!)
    #    (b) Clean velvety dark chocolate-seal outer ear tips & rims on v6 tall ears
    #    (c) Rich smoky warm chocolate-seal forehead/cheek mask continuity
    #    (d) Bright snowy whisker pads & chin while PRESERVING crisp feline w-smile & philtrum!
    #    (e) Clean snowy lower chest & upper forelegs (ZERO brown zigzag stripe above white paws!)
    # ------------------------------------------------------------------
    # (a) Subtle warm dark chocolate lash line strictly inside socket margin (R_GLOBE=12.2mm)
    outer_rim_bias = smoothstep(0.017, 0.025, np.abs(P[:, 0]))
    t_sock = (1.0 - smoothstep(0.0114, 0.0146, d_eye)) * (0.62 + 0.34 * outer_rim_bias)
    rgb = rgb * (1.0 - 0.78 * t_sock[:, None]) + lash_dark[None, :] * (0.78 * t_sock[:, None])

    near_eye = d_eye < 0.0180
    if np.any(near_eye):
        c_ne = rgb[near_eye]
        blue_exc = np.maximum(0.0, c_ne[:, 2] - c_ne[:, 0])
        is_blue = blue_exc > 0.008
        if np.any(is_blue):
            t_fix = np.clip(blue_exc / 0.035, 0.0, 1.0)
            c_ne[is_blue] = c_ne[is_blue] * (1.0 - t_fix[is_blue, None]) + lash_dark[None, :] * t_fix[is_blue, None]
            rgb[near_eye] = c_ne

    # (b) Clean Velvety Espresso-Seal Outer Ear Tips & Rims for v6 tall ears (matches front photo!)
    in_ear_pinna = smoothstep(0.394, 0.415, P[:, 2]) * smoothstep(-0.165, -0.195, P[:, 1]) * smoothstep(0.022, 0.036, np.abs(P[:, 0]))
    is_inner_bowl = smoothstep(-0.22, -0.58, N[:, 1]) * (1.0 - smoothstep(0.422, 0.436, P[:, 2])) * (1.0 - smoothstep(0.045, 0.055, np.abs(P[:, 0])))
    is_ear_tip_or_outer = in_ear_pinna * (1.0 - is_inner_bowl) * np.maximum(
        smoothstep(0.416, 0.436, P[:, 2]),
        np.maximum(smoothstep(0.044, 0.055, np.abs(P[:, 0])), smoothstep(0.0, 0.35, N[:, 1])),
    )
    if np.any(is_ear_tip_or_outer > 1e-4):
        lum_cur = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        halo_ex = smoothstep(0.14, 0.36, lum_cur) * is_ear_tip_or_outer
        rgb = rgb * (1.0 - 0.88 * halo_ex[:, None]) + col_ear_tip[None, :] * (0.88 * halo_ex[:, None])

    # (c) Rich Velvety Warm Chocolate-Seal Brow, Forehead & Cheek Mask Continuity (matches studio photo contrast!)
    brow_flank = (
        smoothstep(0.360, 0.376, P[:, 2])
        * (1.0 - smoothstep(0.406, 0.418, P[:, 2]))
        * smoothstep(-0.185, -0.218, P[:, 1])
        * smoothstep(0.015, 0.028, np.abs(P[:, 0]))
        * (1.0 - smoothstep(0.066, 0.082, np.abs(P[:, 0])))
        * (1.0 - is_inner_bowl)
    )
    if np.any(brow_flank > 1e-4):
        lum_b = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        pale_brow = smoothstep(0.34, 0.62, lum_b) * brow_flank
        gain_br = np.array([0.66, 0.58, 0.50], dtype=np.float32)[None, :]
        rgb = rgb * (1.0 - pale_brow[:, None] * (1.0 - gain_br))

    mask_zone = (
        smoothstep(0.312, 0.332, P[:, 2])
        * (1.0 - smoothstep(0.408, 0.422, P[:, 2]))
        * smoothstep(-0.175, -0.210, P[:, 1])
        * (1.0 - smoothstep(0.074, 0.090, np.abs(P[:, 0])))
        * (1.0 - is_inner_bowl)
    )
    if np.any(mask_zone > 1e-4):
        lum_m = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        is_brown_mask = (1.0 - smoothstep(0.54, 0.72, lum_m)) * mask_zone
        gam = np.array([1.22, 1.28, 1.35], dtype=np.float32)[None, :]
        rgb_rich = np.power(np.clip(rgb, 1e-4, 1.0), gam)
        rgb = rgb * (1.0 - is_brown_mask[:, None]) + rgb_rich * is_brown_mask[:, None]

    # (d) Bright Snowy Chin while PRESERVING crisp delicate feline w-smile & philtrum from studio photo!
    wn = FA[:, 2]
    chin_throat_z = smoothstep(0.264, 0.276, P[:, 2]) * (1.0 - smoothstep(0.309, 0.320, P[:, 2]))
    chin_throat_y = smoothstep(-0.180, -0.205, P[:, 1])
    chin_throat_x = 1.0 - smoothstep(0.044, 0.066, np.abs(P[:, 0]))
    chin_lift_mask = chin_throat_z * chin_throat_y * chin_throat_x * (1.0 - wn)

    # Protect the cute feline w-smile & vertical philtrum line cleanly!
    mouth_line = (
        (1.0 - smoothstep(0.010, 0.022, np.abs(P[:, 0])))
        * smoothstep(0.306, 0.312, P[:, 2])
        * (1.0 - smoothstep(0.317, 0.324, P[:, 2]))
        * smoothstep(-0.250, -0.264, P[:, 1])
    )
    if np.any(chin_lift_mask > 1e-4):
        lum_c = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        shadow_amt = np.clip((0.88 - lum_c) / 0.42, 0.0, 1.0)
        snow_chin = np.array([0.920, 0.902, 0.875], dtype=np.float32)
        lift_str = chin_lift_mask * (0.82 - 0.72 * mouth_line) * (0.35 + 0.65 * shadow_amt)
        rgb = rgb * (1.0 - lift_str[:, None]) + snow_chin[None, :] * lift_str[:, None]

    # Clean snowy whisker pads (strictly off the pink nose & mouth cleft!)
    pad_bright = (
        smoothstep(0.312, 0.319, P[:, 2])
        * (1.0 - smoothstep(0.330, 0.338, P[:, 2]))
        * smoothstep(0.006, 0.014, np.abs(P[:, 0]))
        * (1.0 - smoothstep(0.032, 0.042, np.abs(P[:, 0])))
        * smoothstep(-0.240, -0.254, P[:, 1])
        * (1.0 - wn)
        * (1.0 - mouth_line)
    )
    if np.any(pad_bright > 1e-4):
        lum_p = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        pad_sh = np.clip((0.89 - lum_p) / 0.35, 0.0, 1.0) * pad_bright * 0.52
        snow_pad = np.array([0.938, 0.925, 0.906], dtype=np.float32)
        rgb = rgb * (1.0 - pad_sh[:, None]) + snow_pad[None, :] * pad_sh[:, None]

    # (e) Clean snowy lower chest bib & upper white forelegs (eliminates ugly brown zigzag cutoff above white legs!)
    snow_bib_leg = (
        smoothstep(0.015, 0.045, P[:, 2])
        * (1.0 - smoothstep(0.155, 0.195, P[:, 2]))
        * (1.0 - smoothstep(-0.025, 0.025, P[:, 1]))
        * smoothstep(0.15, -0.25, N[:, 1])
    )
    if np.any(snow_bib_leg > 1e-4):
        lum_bl = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        brown_leak = np.clip((0.86 - lum_bl) / 0.36, 0.0, 1.0) * snow_bib_leg * 0.78
        rgb = rgb * (1.0 - brown_leak[:, None]) + col_snow[None, :] * brown_leak[:, None]

    # (e2) Pure snowy longhair Ragdoll belly skirt & hind britches (cleans side-photo floor shadow & tail overlap!)
    snow_belly_britch = (
        (1.0 - tail_w)
        * smoothstep(0.020, 0.055, P[:, 2])
        * (1.0 - smoothstep(0.145, 0.190, P[:, 2]))
        * smoothstep(-0.110, -0.055, P[:, 1])
        * (1.0 - smoothstep(0.215, 0.255, P[:, 1]))
    )
    if np.any(snow_belly_britch > 1e-4):
        lum_bb = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        sh_leak = np.clip((0.84 - lum_bb) / 0.42, 0.0, 1.0) * snow_belly_britch * 0.88
        rgb = rgb * (1.0 - sh_leak[:, None]) + col_snow[None, :] * sh_leak[:, None]

    # (e3) Clean warm creamy-ivory dorsal/lateral nape collar behind ears (eliminates dark gray ear-back smudge!)
    nape_collar = (
        (1.0 - ear_back_w)
        * (1.0 - in_ear_pinna)
        * smoothstep(-0.185, -0.155, P[:, 1])
        * (1.0 - smoothstep(-0.085, -0.045, P[:, 1]))
        * smoothstep(0.270, 0.310, P[:, 2])
        * (1.0 - smoothstep(0.368, 0.398, P[:, 2]))
    )
    if np.any(nape_collar > 1e-4):
        lum_nc = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        nape_dark = np.clip((0.76 - lum_nc) / 0.38, 0.0, 1.0) * nape_collar * 0.82
        col_nape = np.array([0.895, 0.865, 0.828], dtype=np.float32)
        rgb = rgb * (1.0 - nape_dark[:, None]) + col_nape[None, :] * nape_dark[:, None]

    # (e4) Rich chocolate-seal proximal tail-base continuity (strictly |x| clamped off snowy rear hips!)
    prox_tail = (
        smoothstep(0.145, 0.178, P[:, 1])
        * smoothstep(0.240, 0.276, P[:, 2])
        * (1.0 - smoothstep(0.042, 0.062, np.abs(P[:, 0])))
        * (1.0 - smoothstep(0.26, 0.44, s_tail))
    )
    if np.any(prox_tail > 1e-4):
        lum_pt = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        pale_root = smoothstep(0.32, 0.64, lum_pt) * prox_tail * 0.86
        col_tail_root = np.array([0.245, 0.188, 0.150], dtype=np.float32)
        rgb = rgb * (1.0 - pale_root[:, None]) + col_tail_root[None, :] * pale_root[:, None]

    # (e5) Gentle warm golden-fawn dorsal saddle chroma richness (matches studio Side & Top/Back photos!)
    saddle_zone = (
        (1.0 - tail_w)
        * smoothstep(-0.065, -0.010, P[:, 1])
        * (1.0 - smoothstep(0.155, 0.205, P[:, 1]))
        * smoothstep(0.195, 0.255, P[:, 2])
    )
    if np.any(saddle_zone > 1e-4):
        lum_sd = 0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2]
        mid_fawn = smoothstep(0.42, 0.62, lum_sd) * (1.0 - smoothstep(0.84, 0.93, lum_sd)) * saddle_zone
        warm_gain = np.array([1.035, 0.985, 0.910], dtype=np.float32)[None, :]
        rgb_warm = np.clip(np.power(np.clip(rgb, 1e-4, 1.0), 1.07) * warm_gain, 0.0, 1.0)
        rgb = rgb * (1.0 - 0.65 * mid_fawn[:, None]) + rgb_warm * (0.65 * mid_fawn[:, None])

    # (f) Wet pink nose leather polish: keep photo's natural coral-pink & crisp dark nostrils!
    in_nose = wn > 0.08
    if np.any(in_nose):
        cn = rgb[in_nose]
        lum_n = 0.299 * cn[:, 0] + 0.587 * cn[:, 1] + 0.114 * cn[:, 2]
        # Preserve crisp dark nostrils (lum < 0.32) while keeping nose bridge clean baby-pink!
        not_nostril = smoothstep(0.28, 0.45, lum_n)
        pink_ref = np.array([0.87, 0.57, 0.58], dtype=np.float32)
        t_p = 0.22 * smoothstep(0.25, 0.85, wn[in_nose]) * not_nostril
        rgb[in_nose] = cn * (1.0 - t_p[:, None]) + pink_ref[None, :] * t_p[:, None]

    # Diagnostic coverage summary
    photo_cov = 100.0 * float((w_photo > 0.03).mean())
    front_dom = 100.0 * float((w_f > np.maximum(w_s, w_t)).mean())
    side_dom = 100.0 * float((w_s > np.maximum(w_f, w_t)).mean())
    top_dom = 100.0 * float((w_t > np.maximum(w_f, w_s)).mean())
    print(
        f"[MultiView Proj] Completed in {time.time()-t_p0:.2f}s "
        f"(photo_cov={photo_cov:.1f}%, dom: front={front_dom:.1f}%, side={side_dom:.1f}%, top={top_dom:.1f}%)",
        flush=True,
    )
    return np.clip(rgb, 0.0, 1.0).astype(np.float32)


# ==============================================================================
# Stage 6: TRUE 4K Flow-Aligned Photographic Micro-Strand Synthesis!
#          (Variance-Preserving Lapped Triplanar Sampling of Macro Fur Tile!)
# ==============================================================================

def sample_flow_lapped_plane(q2d, f2d, tile_hp, tile_mp, cell_size_m, tile_period_m, seed_offset=0):
    """Variance-preserving 2x2 staggered lapped patch sampling of our real photographic
    macro hair tile aligned strictly along 2D local combing flow f2d!
    - ZERO swirl distortion (small local cell offset d = q - q_center rotated by f2d)
    - ZERO contrast blur (Deliot & Heitz 2019 variance-preserving normalization / sqrt(sum w^2))
    - Tile's V-axis is along hair shaft (+v = along f2d); U-axis is across hair strands!
    """
    M = len(q2d)
    # Normalize 2D projected flow cleanly
    f_len = np.hypot(f2d[:, 0], f2d[:, 1])
    fx = np.where(f_len > 1e-4, f2d[:, 0] / np.maximum(f_len, 1e-6), 0.0)
    fy = np.where(f_len > 1e-4, f2d[:, 1] / np.maximum(f_len, 1e-6), 1.0)

    acc_hp = np.zeros(M, dtype=np.float32)
    acc_mp = np.zeros(M, dtype=np.float32) if tile_mp is not None else None
    acc_w2 = np.zeros(M, dtype=np.float32)

    inv_cell = 1.0 / float(cell_size_m)
    inv_per = 1.0 / float(tile_period_m)

    # 4 half-cell staggered overlapping grids -> smooth raised-cosine partition of unity!
    for ox, oy, s_tag in ((0.0, 0.0, 11), (0.5, 0.0, 29), (0.0, 0.5, 53), (0.5, 0.5, 83)):
        gx = q2d[:, 0] * inv_cell + ox
        gy = q2d[:, 1] * inv_cell + oy
        ci = np.floor(gx).astype(np.int64)
        cj = np.floor(gy).astype(np.int64)
        lx = (gx - ci).astype(np.float32)  # [0..1]
        ly = (gy - cj).astype(np.float32)  # [0..1]

        # Smooth raised-cosine window: peaks at cell center (0.5, 0.5), 0 at cell boundary!
        w = ((np.sin(math.pi * lx) ** 2) * (np.sin(math.pi * ly) ** 2)).astype(np.float32)

        # Tiny local vector from cell center in meters (|d| <= 0.5 * cell_size_m -> ZERO swirl!)
        dx = (lx - 0.5) * cell_size_m
        dy = (ly - 0.5) * cell_size_m

        # Rotate local offset into hair frame:
        #   along  =  dx * fx + dy * fy   (maps to tile V, along vertical hair shafts!)
        #   across = -dx * fy + dy * fx   (maps to tile U, across individual hairs!)
        along = dx * fx + dy * fy
        across = -dx * fy + dy * fx

        # Deterministic per-cell random phase offset into seamless 512x512 photographic tile (int64 safe!)
        h1 = ((ci * 73856093) ^ (cj * 19349663) ^ np.int64((seed_offset + s_tag) * 83492791)) & 0xFFFF
        h2 = ((ci * 83492791) ^ (cj * 73856093) ^ np.int64((seed_offset + s_tag * 3) * 19349663)) & 0xFFFF
        ru = h1.astype(np.float32) * (1.0 / 65536.0)
        rv = h2.astype(np.float32) * (1.0 / 65536.0)

        tu = across * inv_per + ru
        tv = along * inv_per + rv

        acc_hp += w * bilinear_sample(tile_hp, tu, tv, wrap=True)
        if acc_mp is not None:
            acc_mp += w * bilinear_sample(tile_mp, tu, tv, wrap=True)
        acc_w2 += w * w

    inv_rms = 1.0 / np.sqrt(np.maximum(acc_w2, 1e-6))
    res_hp = (acc_hp * inv_rms).astype(np.float32)
    res_mp = (acc_mp * inv_rms).astype(np.float32) if acc_mp is not None else None
    return res_hp, res_mp


def synthesize_4k_photographic_strands(P, N, F_world, FA, tile_hp, tile_mp):
    """Synthesize continuous 3D flow-aligned multi-octave REAL photographic fur strands
    across all valid 4K texels using variance-preserving triplanar lapped macro-photo blending!
    Returns:
      strand_hp: zero-mean unit-std crisp individual hair fiber detail (for 4K albedo + normal)
      strand_height: [0..1] photographic strand + clump height field (with wet-nose cobblestone!)
    """
    t_s0 = time.time()
    M = len(P)
    fur_len = FA[:, 0]
    wet_nose = FA[:, 2]

    # Triplanar blending weights (sharp pow 4 so each region uses its least-foreshortened plane!)
    an = np.abs(N)
    wx = an[:, 0] ** 4
    wy = an[:, 1] ** 4
    wz = an[:, 2] ** 4
    # Zero out negligible planes (<0.005 of dominant) for 2.5x speedup with zero visual seam!
    w_max = np.maximum(np.maximum(wx, wy), wz)
    wx = np.where(wx > 0.005 * w_max, wx, 0.0)
    wy = np.where(wy > 0.005 * w_max, wy, 0.0)
    wz = np.where(wz > 0.005 * w_max, wz, 0.0)
    w_norm = 1.0 / np.sqrt(np.maximum(wx * wx + wy * wy + wz * wz, 1e-8))

    out_hp_coarse = np.zeros(M, dtype=np.float32)
    out_mp_coarse = np.zeros(M, dtype=np.float32)
    out_hp_fine = np.zeros(M, dtype=np.float32)

    chunk = 1200000
    for i0 in range(0, M, chunk):
        i1 = min(M, i0 + chunk)
        Pc = P[i0:i1]
        Fc = F_world[i0:i1]
        wnc = w_norm[i0:i1]
        n_ch = i1 - i0

        c_hp = np.zeros(n_ch, dtype=np.float32)
        c_mp = np.zeros(n_ch, dtype=np.float32)
        f_hp = np.zeros(n_ch, dtype=np.float32)

        for plane_w, cols, s1, s2 in (
            (wx[i0:i1], [1, 2], 1, 101),
            (wy[i0:i1], [0, 2], 2, 102),
            (wz[i0:i1], [0, 1], 3, 103),
        ):
            m_act = plane_w > 0.0
            if not np.any(m_act):
                continue
            q_sub = Pc[m_act][:, cols]
            f_sub = Fc[m_act][:, cols]
            w_sub = plane_w[m_act]

            # Octave 1: Lush Silky Ragdoll Strands & Locks (~0.65 mm crisp strands!)
            hp1, mp1 = sample_flow_lapped_plane(q_sub, f_sub, tile_hp, tile_mp, cell_size_m=0.042, tile_period_m=0.052, seed_offset=s1)
            c_hp[m_act] += w_sub * hp1
            c_mp[m_act] += w_sub * mp1

            # Octave 2: Ultra-Fine Velvety Individual Micro-Hairs (~0.30 mm razor-sharp hairs!)
            hp2, _ = sample_flow_lapped_plane(q_sub, f_sub, tile_hp, None, cell_size_m=0.022, tile_period_m=0.024, seed_offset=s2)
            f_hp[m_act] += w_sub * hp2

        out_hp_coarse[i0:i1] = c_hp * wnc
        out_mp_coarse[i0:i1] = c_mp * wnc
        out_hp_fine[i0:i1] = f_hp * wnc

    # Blend fine velvet octave (stronger on short-fur face/muzzle/ears/paws!) with silky body octave!
    short_w = 1.0 - smoothstep(0.22, 0.72, fur_len)
    # Both octaves are zero-mean ~unit-std -> normalize blended variance cleanly
    w_f2 = 0.45 + 0.35 * short_w
    w_c2 = 1.0 - w_f2
    strand_hp = (w_c2 * out_hp_coarse + w_f2 * out_hp_fine) / np.sqrt(w_c2 * w_c2 + w_f2 * w_f2)
    strand_hp = np.clip(strand_hp, -2.8, 2.8)

    # Photographic strand + clump heightfield [0..1]
    raw_h = 0.62 * strand_hp + 0.38 * np.clip(out_mp_coarse, -2.5, 2.5)
    p02, p98 = np.percentile(raw_h, [2.0, 98.0])
    fur_h = np.clip((raw_h - p02) / max(float(p98 - p02), 1e-5), 0.0, 1.0)

    # Replace fur strands STRICTLY on wet pink nose leather with crisp cobblestone papillae!
    nose_pebble = (
        0.50
        + 0.27 * np.sin(P[:, 0] * 4200.0 + 0.8 * np.sin(P[:, 2] * 2800.0)) * np.cos(P[:, 2] * 4000.0)
        + 0.23 * np.sin((P[:, 0] + P[:, 2]) * 5800.0) * np.cos((P[:, 0] - P[:, 2]) * 5400.0)
    )
    nose_pebble = np.clip(nose_pebble, 0.0, 1.0)
    final_h = fur_h * (1.0 - wet_nose) + nose_pebble * wet_nose

    print(
        f"[4K Micro-Strands] Synthesized real photographic strands on {M:,} texels in {time.time()-t_s0:.2f}s "
        f"(hp_std={strand_hp.std():.3f}, h_p10={np.percentile(final_h,10):.3f}, h_p90={np.percentile(final_h,90):.3f})",
        flush=True,
    )
    return strand_hp.astype(np.float32), final_h.astype(np.float32)


def fuse_strands_into_albedo(base_rgb, strand_hp, FA, P, lm):
    """Fuse razor-sharp photographic high-pass fur strands into the multi-view projected 4K albedo.
    - Masked OFF on wet nose leather!
    - Preserves snowy creamy white blaze (never muddy gray!) & soft warm chocolate-seal mask!
    - Adds realistic fiber sheen on strand ridges & rich pigment depth in hair valleys!
    """
    wet_nose = FA[:, 2]
    fur_len = FA[:, 0]
    eye_l = np.array(lm["eye_L"], dtype=np.float32)
    eye_r = np.array(lm["eye_R"], dtype=np.float32)
    d_eye = np.minimum(np.linalg.norm(P - eye_l[None, :], axis=1), np.linalg.norm(P - eye_r[None, :], axis=1))

    # Mask off on wet nose leather & damp slightly inside deep recessed orbital socket (v5.1 R_GLOBE=11.2mm)
    strand_mask = (1.0 - wet_nose) * smoothstep(0.0105, 0.0150, d_eye)

    # Luminance-adaptive amplitude: crisp visible fibers on both white & chocolate-seal fur
    # without clipping snowy white or washing out rich smoky chocolate-seal!
    lum = 0.299 * base_rgb[:, 0] + 0.587 * base_rgb[:, 1] + 0.114 * base_rgb[:, 2]
    amp = (0.088 + 0.058 * (1.0 - smoothstep(0.35, 0.85, lum))) * (0.78 + 0.22 * fur_len) * strand_mask

    # Zero-mean luminance-preserving fiber shading: warm silky guard-hair sheen on ridges + rich dark valleys
    pos_s = np.maximum(strand_hp, 0.0)
    neg_s = np.minimum(strand_hp, 0.0)

    warm_sheen = np.array([0.86, 0.78, 0.68], dtype=np.float32)[None, :]
    ridge_lift = (pos_s * amp)[:, None] * (0.72 * base_rgb + 0.28 * warm_sheen * (0.20 + 0.80 * lum[:, None]))
    valley_drop = (neg_s * amp * 1.02)[:, None] * (base_rgb ** 0.92)

    out = np.clip(base_rgb + ridge_lift + valley_drop, 0.0, 1.0)
    return out.astype(np.float32)


# ==============================================================================
# Stage 7: Cycles CPU Cavity AO + Photographic Fur-Valley Root AO (2048x2048)
# ==============================================================================

def bake_cycles_cavity_ao_2k(cat_obj, tex_sz=2048):
    """Bake genuine Cycles CPU geometric cavity AO onto Cat_Body at 2048x2048."""
    t_a0 = time.time()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 16

    # Hide eyes, rims, eyelids, whiskers during Cat_Body cavity AO bake so zero hard black rings stamp onto sockets!
    hide_objs = [o for o in bpy.data.objects if o != cat_obj and o.type == "MESH"]
    prev_hide = [(o, o.hide_render, o.hide_viewport) for o in hide_objs]
    for o in hide_objs:
        o.hide_render = True
        o.hide_viewport = True

    mat_ao = bpy.data.materials.new("Mat_v5_BakeAO")
    mat_ao.use_nodes = True
    nt = mat_ao.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_emit = nt.nodes.new("ShaderNodeEmission")
    n_ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    n_ao.samples = 12
    n_ao.inputs["Distance"].default_value = 0.048
    nt.links.new(n_ao.outputs["AO"], n_emit.inputs["Color"])
    nt.links.new(n_emit.outputs["Emission"], n_out.inputs["Surface"])

    im_ao = bpy.data.images.new("v5_ao_bake_tmp", width=tex_sz, height=tex_sz, alpha=False)
    im_ao.colorspace_settings.name = "Non-Color"
    n_tex = nt.nodes.new("ShaderNodeTexImage")
    n_tex.image = im_ao
    nt.nodes.active = n_tex

    orig_mats = list(cat_obj.data.materials)
    cat_obj.data.materials.clear()
    cat_obj.data.materials.append(mat_ao)

    bpy.ops.object.select_all(action="DESELECT")
    cat_obj.select_set(True)
    bpy.context.view_layer.objects.active = cat_obj
    bpy.ops.object.bake(type="EMIT")

    buf = np.empty(tex_sz * tex_sz * 4, dtype=np.float32)
    im_ao.pixels.foreach_get(buf)
    geom_ao = buf.reshape((tex_sz, tex_sz, 4))[..., 0].copy()

    bpy.data.images.remove(im_ao)
    cat_obj.data.materials.clear()
    for m in orig_mats:
        cat_obj.data.materials.append(m)
    bpy.data.materials.remove(mat_ao)

    for o, hr, hv in prev_hide:
        o.hide_render = hr
        o.hide_viewport = hv

    print(f"[Cycles AO 2K] Baked {tex_sz}x{tex_sz} cavity AO in {time.time()-t_a0:.2f}s", flush=True)
    return geom_ao


# ==============================================================================
# Stage 8: Mandatory Visual Verification Renders (1:1 4K Face Crop + 3-Angle Preview)
# ==============================================================================

def render_verification_preview(cat_obj, lm, albedo_path, normal_path, ao_path, out_path):
    """Render crisp 3-angle studio preview (Front Face Close-Up | 3/4 Hero Portrait | Full Side)
    in Cycles CPU using the new 4K 01_ragdoll.png + cat_clump_nrm_1k.png + cat_root_ao_1k.png!
    """
    t_v0 = time.time()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.15

    # Clean neutral soft studio world (balanced so white chest & warm fawn saddle never clip!)
    world = scene.world or bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wnt.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (0.34, 0.36, 0.39, 1.0)
    w_bg.inputs["Strength"].default_value = 0.55
    wnt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # Assign 4K photographic texture + 4K tangent normal + 2K AO to Cat_Body!
    mat_body = bpy.data.materials.new("Mat_v5_PreviewBody")
    mat_body.use_nodes = True
    nt = mat_body.node_tree
    nt.nodes.clear()
    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Roughness"].default_value = 0.80
    if "Sheen Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Sheen Weight"].default_value = 0.35
    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])

    im_alb = bpy.data.images.load(albedo_path)
    im_alb.colorspace_settings.name = "sRGB"
    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = im_alb

    im_ao = bpy.data.images.load(ao_path)
    im_ao.colorspace_settings.name = "Non-Color"
    t_ao = nt.nodes.new("ShaderNodeTexImage")
    t_ao.image = im_ao

    # Gentle AO multiply (mix 0.42 so white chest stays bright & luminous while showing micro-valley depth!)
    n_mix = nt.nodes.new("ShaderNodeMix")
    n_mix.data_type = "RGBA"
    n_mix.blend_type = "MULTIPLY"
    n_mix.inputs["Factor"].default_value = 0.42
    nt.links.new(t_alb.outputs["Color"], n_mix.inputs["A"])
    nt.links.new(t_ao.outputs["Color"], n_mix.inputs["B"])
    nt.links.new(n_mix.outputs["Result"], n_bsdf.inputs["Base Color"])

    im_nrm = bpy.data.images.load(normal_path)
    im_nrm.colorspace_settings.name = "Non-Color"
    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = im_nrm
    n_nmap = nt.nodes.new("ShaderNodeNormalMap")
    n_nmap.inputs["Strength"].default_value = 0.42
    nt.links.new(t_nrm.outputs["Color"], n_nmap.inputs["Color"])
    nt.links.new(n_nmap.outputs["Normal"], n_bsdf.inputs["Normal"])

    cat_obj.data.materials.clear()
    cat_obj.data.materials.append(mat_body)

    # Procedural sapphire Ragdoll iris with natural vertical pupil (in-memory preview shader only!)
    mat_iris = bpy.data.materials.new("Mat_PrevIris")
    mat_iris.use_nodes = True
    nti = mat_iris.node_tree
    bs_i = nti.nodes["Principled BSDF"]
    bs_i.inputs["Roughness"].default_value = 0.14
    uv_i = nti.nodes.new("ShaderNodeTexCoord")
    sep_i = nti.nodes.new("ShaderNodeSeparateXYZ")
    nti.links.new(uv_i.outputs["UV"], sep_i.inputs["Vector"])
    # Distance from iris center (0.5, 0.5) with slightly vertical almond pupil
    sub_x = nti.nodes.new("ShaderNodeMath")
    sub_x.operation = "SUBTRACT"
    sub_x.inputs[1].default_value = 0.5
    sub_y = nti.nodes.new("ShaderNodeMath")
    sub_y.operation = "SUBTRACT"
    sub_y.inputs[1].default_value = 0.5
    nti.links.new(sep_i.outputs["X"], sub_x.inputs[0])
    nti.links.new(sep_i.outputs["Y"], sub_y.inputs[0])
    mul_x = nti.nodes.new("ShaderNodeMath")
    mul_x.operation = "MULTIPLY"
    mul_x.inputs[1].default_value = 2.6
    mul_y = nti.nodes.new("ShaderNodeMath")
    mul_y.operation = "MULTIPLY"
    mul_y.inputs[1].default_value = 2.0
    nti.links.new(sub_x.outputs["Value"], mul_x.inputs[0])
    nti.links.new(sub_y.outputs["Value"], mul_y.inputs[0])
    comb_i = nti.nodes.new("ShaderNodeCombineXYZ")
    nti.links.new(mul_x.outputs["Value"], comb_i.inputs["X"])
    nti.links.new(mul_y.outputs["Value"], comb_i.inputs["Y"])
    vlen_i = nti.nodes.new("ShaderNodeVectorMath")
    vlen_i.operation = "LENGTH"
    nti.links.new(comb_i.outputs["Vector"], vlen_i.inputs[0])
    ramp_i = nti.nodes.new("ShaderNodeValToRGB")
    cr = ramp_i.color_ramp
    cr.elements[0].position = 0.34
    cr.elements[0].color = (0.008, 0.008, 0.012, 1.0)
    cr.elements[1].position = 0.40
    cr.elements[1].color = (0.09, 0.28, 0.55, 1.0)
    e2 = cr.elements.new(0.75)
    e2.color = (0.04, 0.16, 0.42, 1.0)
    e3 = cr.elements.new(0.95)
    e3.color = (0.015, 0.03, 0.08, 1.0)
    nti.links.new(vlen_i.outputs["Value"], ramp_i.inputs["Fac"])
    nti.links.new(ramp_i.outputs["Color"], bs_i.inputs["Base Color"])

    mat_corn = bpy.data.materials.new("Mat_PrevCornea")
    mat_corn.use_nodes = True
    nt_c = mat_corn.node_tree
    nt_c.nodes.clear()
    c_out = nt_c.nodes.new("ShaderNodeOutputMaterial")
    c_mix = nt_c.nodes.new("ShaderNodeMixShader")
    c_tr = nt_c.nodes.new("ShaderNodeBsdfTransparent")
    c_gl = nt_c.nodes.new("ShaderNodeBsdfGlossy")
    c_gl.inputs["Roughness"].default_value = 0.03
    c_fr = nt_c.nodes.new("ShaderNodeFresnel")
    c_fr.inputs["IOR"].default_value = 1.38
    nt_c.links.new(c_fr.outputs["Fac"], c_mix.inputs["Fac"])
    nt_c.links.new(c_tr.outputs["BSDF"], c_mix.inputs[1])
    nt_c.links.new(c_gl.outputs["BSDF"], c_mix.inputs[2])
    nt_c.links.new(c_mix.outputs["Shader"], c_out.inputs["Surface"])

    mat_rim = bpy.data.materials.new("Mat_PrevRim")
    mat_rim.use_nodes = True
    bs_r = mat_rim.node_tree.nodes["Principled BSDF"]
    bs_r.inputs["Base Color"].default_value = (0.04, 0.03, 0.03, 1.0)
    bs_r.inputs["Roughness"].default_value = 0.16

    mat_lid = bpy.data.materials.new("Mat_PrevLid")
    mat_lid.use_nodes = True
    nt_l = mat_lid.node_tree
    bs_l = nt_l.nodes["Principled BSDF"]
    uv_l = nt_l.nodes.new("ShaderNodeUVMap")
    uv_l.uv_map = "UVMap_Coat"
    tl_alb = nt_l.nodes.new("ShaderNodeTexImage")
    tl_alb.image = im_alb
    nt_l.links.new(uv_l.outputs["UV"], tl_alb.inputs["Vector"])
    nt_l.links.new(tl_alb.outputs["Color"], bs_l.inputs["Base Color"])
    bs_l.inputs["Roughness"].default_value = 0.80

    mat_wh = bpy.data.materials.new("Mat_PrevWhiskers")
    mat_wh.use_nodes = True
    bs_w = mat_wh.node_tree.nodes["Principled BSDF"]
    bs_w.inputs["Base Color"].default_value = (0.94, 0.92, 0.89, 1.0)
    bs_w.inputs["Roughness"].default_value = 0.25

    for o in bpy.data.objects:
        if o.type != "MESH" or o == cat_obj:
            continue
        o.data.materials.clear()
        if "Iris" in o.name:
            o.data.materials.append(mat_iris)
        elif "Cornea" in o.name:
            o.data.materials.append(mat_corn)
        elif "EyeRim" in o.name:
            o.data.materials.append(mat_rim)
        elif "Eyelid" in o.name:
            o.data.materials.append(mat_lid)
        elif "Whisker" in o.name:
            o.data.materials.append(mat_wh)

    # Balanced soft studio 3-point lighting (ZERO blown-out highlights!)
    def add_area_light(name, loc, target, energy, size, color=(1.0, 0.98, 0.95)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        direction = mathutils.Vector(target) - mathutils.Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area_light("KeyLight", (0.80, -1.25, 0.90), (0.0, -0.05, 0.28), energy=42.0, size=1.00, color=(1.0, 0.98, 0.94))
    add_area_light("FillLight", (-1.05, -0.85, 0.50), (0.0, -0.05, 0.28), energy=22.0, size=1.20, color=(0.94, 0.97, 1.0))
    add_area_light("RimLight", (-0.45, 1.15, 0.95), (0.0, 0.0, 0.30), energy=28.0, size=0.95, color=(1.0, 0.97, 0.92))

    cam_d = bpy.data.cameras.new("PrevCam")
    cam_o = bpy.data.objects.new("PrevCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o

    eye_mid = mathutils.Vector(lm["eye_mid"])
    views = [
        ("face_front", (0.0, -0.62, eye_mid.z - 0.010), (0.0, eye_mid.y, eye_mid.z - 0.010), 80.0),
        ("three_quarter", (-0.52, -0.78, 0.44), (0.0, -0.04, 0.24), 52.0),
        ("side_profile", (-1.15, 0.02, 0.26), (0.0, 0.02, 0.25), 55.0),
    ]

    panels = []
    for tag, loc, tgt, lens in views:
        cam_d.lens = lens
        cam_o.location = loc
        direction = mathutils.Vector(tgt) - mathutils.Vector(loc)
        cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        tmp_p = os.path.join(DBG_DIR, f"_tmp_{tag}.png")
        scene.render.filepath = tmp_p
        bpy.ops.render.render(write_still=True)
        panels.append(load_image_topdown(tmp_p))
        if os.path.exists(tmp_p):
            os.remove(tmp_p)

    # Concatenate all 3 views horizontally into a single crisp 1920x640 studio preview!
    comp = np.concatenate(panels, axis=1)
    save_png_topdown(comp, out_path, colorspace="sRGB", alpha=False)
    print(f"[Preview Render] Saved 3-angle Cycles preview {comp.shape[1]}x{comp.shape[0]} in {time.time()-t_v0:.1f}s -> {out_path}", flush=True)


# ==============================================================================
# MAIN PIPELINE
# ==============================================================================

def main():
    print("=== v5_02a TRUE 4K PHOTOGRAPHIC PROJECTION & MICRO-STRAND BAKING ===", flush=True)

    # 1. Load landmarks & studio photos
    with open(os.path.join(V5_DIR, "v4_landmarks.json")) as f:
        lm = json.load(f)

    print("[1/7] Loading 4 studio flat-lit Ragdoll images & building zero-halo foreground mattes...", flush=True)
    raw_front = load_image_topdown(PHOTO_FRONT)
    raw_side = load_image_topdown(PHOTO_SIDE)
    raw_top = load_image_topdown(PHOTO_TOP)
    raw_macro = load_image_topdown(PHOTO_MACRO)

    front_rgb, front_a, _ = build_studio_fg_matte(raw_front, "front")
    side_rgb, side_a, _ = build_studio_fg_matte(raw_side, "side")
    top_rgb, top_a, _ = build_studio_fg_matte(raw_top, "top")

    # Clean 2D blue eyes + glossy wet tear-rim out of Front & Side photos BEFORE projection
    # so ZERO ghost 2D eyes or pale specular eye rings ever print onto Cat_Body or Cat_Eyelid!
    front_rgb = inpaint_2d_eye_openings(
        front_rgb,
        [
            (0.3845, 0.4366, 0.056, 0.045, True),  # Cat R eye + glossy tear rim
            (0.6134, 0.4373, 0.056, 0.045, True),  # Cat L eye + glossy tear rim
        ],
    )
    side_rgb = inpaint_2d_eye_openings(
        side_rgb,
        [(0.8289, 0.3284, 0.020, 0.025, False)],
    )
    print("  Cleaned 2D blue iris/pupil/catchlights & glossy rim from Front & Side photos pre-projection!", flush=True)

    # Build seamless 512x512 photographic macro fur strand tile
    tile_hp, tile_mp = build_seamless_macro_fur_tile(raw_macro)

    # 2. Load cat_v5_base.blend & rasterize Cat_Body UVMap to TRUE 4096x4096!
    print("[2/7] Opening cat_v5_base.blend & rasterizing Cat_Body UVMap to 4096x4096...", flush=True)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V5_DIR, "cat_v5_base.blend"))
    cat_obj = bpy.data.objects["Cat_Body"]

    uv_valid, vy, vx, P, N, T, B, FA = rasterize_cat_uv_4k(cat_obj, TEX_4K, TEX_4K)

    # 3. Exact anatomical feline combing flow field on 4096x4096
    print("[3/7] Computing anatomical feline combing flow field on 4K UV grid...", flush=True)
    F_world = compute_anatomical_feline_flow(P, N, lm)
    flow_fx = np.sum(F_world * T, axis=-1)
    flow_fy = np.sum(F_world * B, axis=-1)
    f_mag = np.maximum(np.hypot(flow_fx, flow_fy), 1e-6)
    flow_fx /= f_mag
    flow_fy /= f_mag

    # 4. Landmark-locked multi-view projection (Front + Side + Top + Tail)
    print("[4/7] Running landmark-locked multi-view photographic projection...", flush=True)
    base_rgb = project_multiview_ragdoll(P, N, FA, lm, front_rgb, front_a, side_rgb, side_a, top_rgb, top_a)

    # 5. TRUE 4K Flow-Aligned Photographic Micro-Strand Synthesis & Albedo Fusion!
    print("[5/7] Synthesizing TRUE 4K flow-aligned photographic micro-strands...", flush=True)
    strand_hp, final_h = synthesize_4k_photographic_strands(P, N, F_world, FA, tile_hp, tile_mp)
    albedo_v = fuse_strands_into_albedo(base_rgb, strand_hp, FA, P, lm)

    # Scatter 4K albedo onto (4096, 4096, 3), apply mild edge-preserving micro-crispness, dilate & save!
    albedo_4k = np.zeros((TEX_4K, TEX_4K, 3), dtype=np.float32)
    albedo_4k[vy, vx] = albedo_v
    t_d0 = time.time()
    albedo_4k = dilate_uv_pull_push(albedo_4k, uv_valid, local_iters=24)
    print(f"  Dilated 4K albedo (24 iters + pull-push) in {time.time()-t_d0:.2f}s", flush=True)

    albedo_path = os.path.join(TEX_DIR, "01_ragdoll.png")
    save_png_bottomup(albedo_4k, albedo_path, colorspace="sRGB", alpha=False)
    print(f"  SAVED 4K sRGB albedo -> {albedo_path} ({os.path.getsize(albedo_path)/1024/1024:.2f} MB)", flush=True)

    # Save 1:1 native 4K crop of the Hero Head UV region (centered on nose/eyes/blaze/ears!)
    # Find exact bounding box of Hero Head core (excluding any stray corner vertices)
    is_head_core = (P[:, 1] < -0.175) & (P[:, 2] > 0.280) & (np.abs(P[:, 0]) < 0.085)
    h_vx = vx[is_head_core]
    h_vy = vy[is_head_core]
    cx_h = int(np.median(h_vx))
    cy_h = int(np.median(h_vy))
    crop_sz = 1600
    x0 = max(0, min(TEX_4K - crop_sz, cx_h - crop_sz // 2))
    y0 = max(0, min(TEX_4K - crop_sz, cy_h - crop_sz // 2))
    face_crop = albedo_4k[y0 : y0 + crop_sz, x0 : x0 + crop_sz]
    face_crop_path = os.path.join(DBG_DIR, "face_crop_4k.png")
    save_png_bottomup(face_crop, face_crop_path, colorspace="sRGB", alpha=False)
    print(f"  SAVED 1:1 4K Hero Head crop ({crop_sz}x{crop_sz} at [{x0}:{x0+crop_sz},{y0}:{y0+crop_sz}]) -> {face_crop_path}", flush=True)
    del albedo_4k, albedo_v, base_rgb, strand_hp

    nrm_path = os.path.join(TEX_DIR, "cat_clump_nrm_1k.png")
    flow_path = os.path.join(TEX_DIR, "cat_flow_len_1k.png")
    ao_path = os.path.join(TEX_DIR, "cat_root_ao_1k.png")

    import sys
    albedo_only = ("--albedo-only" in sys.argv) and all(os.path.exists(p) for p in (nrm_path, flow_path, ao_path))

    if not albedo_only:
        # 6. TRUE 4K Photographic Tangent-Space Normal Map (cat_clump_nrm_1k.png @ 4096x4096!)
        print("[6/7] Computing TRUE 4K photographic tangent-space normal map + 2K flow/len + 2K root AO...", flush=True)
        h_4k = np.full((TEX_4K, TEX_4K, 1), 0.5, dtype=np.float32)
        h_4k[vy, vx, 0] = final_h
        h_4k_dil = dilate_uv_pull_push(h_4k, uv_valid, local_iters=24)[..., 0]

        # Compute local physical texel size ||dP/du|| so Head (10 px/mm) and Body (4 px/mm)
        # have 100% matched physically consistent normal slope magnitude!
        pos_4k = np.zeros((TEX_4K, TEX_4K, 3), dtype=np.float32)
        pos_4k[vy, vx] = P
        dp_u = np.linalg.norm(pos_4k[:, 2:, :] - pos_4k[:, :-2, :], axis=-1) * 0.5
        dp_v = np.linalg.norm(pos_4k[2:, :, :] - pos_4k[:-2, :, :], axis=-1) * 0.5
        uv_val_u = uv_valid[:, 2:] & uv_valid[:, :-2]
        uv_val_v = uv_valid[2:, :] & uv_valid[:-2, :]
        scale_u = np.ones((TEX_4K, TEX_4K), dtype=np.float32)
        scale_v = np.ones((TEX_4K, TEX_4K), dtype=np.float32)
        scale_u[:, 1:-1] = np.where(uv_val_u, np.clip(0.00014 / np.maximum(dp_u, 0.00005), 0.45, 1.55), 1.0)
        scale_v[1:-1, :] = np.where(uv_val_v, np.clip(0.00014 / np.maximum(dp_v, 0.00005), 0.45, 1.55), 1.0)
        del pos_4k, dp_u, dp_v, uv_val_u, uv_val_v

        dh_du = np.zeros((TEX_4K, TEX_4K), dtype=np.float32)
        dh_dv = np.zeros((TEX_4K, TEX_4K), dtype=np.float32)
        dh_du[:, 1:-1] = 0.5 * (h_4k_dil[:, 2:] - h_4k_dil[:, :-2]) * scale_u[:, 1:-1]
        dh_dv[1:-1, :] = 0.5 * (h_4k_dil[2:, :] - h_4k_dil[:-2, :]) * scale_v[1:-1, :]
        del scale_u, scale_v

        fur_len_clean = np.clip(FA[:, 0] * (1.0 - FA[:, 2]), 0.0, 1.0)
        fl_4k = np.zeros((TEX_4K, TEX_4K, 2), dtype=np.float32)
        fl_4k[vy, vx, 0] = fur_len_clean
        fl_4k[vy, vx, 1] = FA[:, 2]
        fl_4k_dil = dilate_uv_pull_push(fl_4k, uv_valid, local_iters=16)

        nrm_str = 3.5 * (0.55 + 0.45 * fl_4k_dil[..., 0]) + 2.3 * fl_4k_dil[..., 1]
        nx = -dh_du * nrm_str
        ny = -dh_dv * nrm_str
        nz = np.ones((TEX_4K, TEX_4K), dtype=np.float32)
        n_inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)

        nrm_4k = np.empty((TEX_4K, TEX_4K, 3), dtype=np.float32)
        nrm_4k[..., 0] = (nx * n_inv) * 0.5 + 0.5
        nrm_4k[..., 1] = (ny * n_inv) * 0.5 + 0.5
        nrm_4k[..., 2] = (nz * n_inv) * 0.5 + 0.5
        nrm_4k = dilate_uv_pull_push(nrm_4k, uv_valid, local_iters=12)

        save_png_bottomup(nrm_4k, nrm_path, colorspace="Non-Color", alpha=False)
        print(f"  SAVED TRUE 4K tangent normal -> {nrm_path} ({os.path.getsize(nrm_path)/1024/1024:.2f} MB)", flush=True)
        del dh_du, dh_dv, nx, ny, nz, n_inv, nrm_4k, fl_4k, fl_4k_dil

        # 7. Save 2048x2048 cat_flow_len_1k.png (RG=tangent flow, B=fur_len (0 on nose!), A=strand height)
        flow_4k = np.zeros((TEX_4K, TEX_4K, 4), dtype=np.float32)
        flow_4k[vy, vx, 0] = flow_fx
        flow_4k[vy, vx, 1] = flow_fy
        flow_4k[vy, vx, 2] = fur_len_clean
        flow_4k[vy, vx, 3] = final_h
        flow_4k = dilate_uv_pull_push(flow_4k, uv_valid, local_iters=16)

        flow_2k = flow_4k.reshape(TEX_2K, 2, TEX_2K, 2, 4).mean(axis=(1, 3))
        fm2 = np.maximum(np.hypot(flow_2k[..., 0], flow_2k[..., 1]), 1e-6)
        flow_2k_rgba = np.empty((TEX_2K, TEX_2K, 4), dtype=np.float32)
        flow_2k_rgba[..., 0] = (flow_2k[..., 0] / fm2) * 0.5 + 0.5
        flow_2k_rgba[..., 1] = (flow_2k[..., 1] / fm2) * 0.5 + 0.5
        flow_2k_rgba[..., 2] = np.clip(flow_2k[..., 2], 0.0, 1.0)
        flow_2k_rgba[..., 3] = np.clip(flow_2k[..., 3], 0.0, 1.0)
        uv_valid_2k = uv_valid.reshape(TEX_2K, 2, TEX_2K, 2).any(axis=(1, 3))
        flow_2k_rgba = dilate_uv_pull_push(flow_2k_rgba, uv_valid_2k, local_iters=24)

        save_png_bottomup(flow_2k_rgba, flow_path, colorspace="Non-Color", alpha=True)
        print(f"  SAVED 2K flow/len/height -> {flow_path} ({os.path.getsize(flow_path)/1024/1024:.2f} MB)", flush=True)
        h_2k = flow_2k_rgba[..., 3].copy()
        del flow_4k, flow_2k, flow_2k_rgba

        # 8. Bake & Save 2048x2048 cat_root_ao_1k.png (Cycles geometric cavity AO + photographic fur-valley AO)
        geom_ao_2k = bake_cycles_cavity_ao_2k(cat_obj, TEX_2K)

        eye_l = np.array(lm["eye_L"], dtype=np.float32)
        eye_r = np.array(lm["eye_R"], dtype=np.float32)
        d_eye_v = np.minimum(np.linalg.norm(P - eye_l[None, :], axis=1), np.linalg.norm(P - eye_r[None, :], axis=1))
        orb_ao_v = 0.76 + 0.24 * smoothstep(0.0105, 0.0175, d_eye_v)
        orb_ao_v = np.maximum(orb_ao_v, FA[:, 2] * 0.92)
        orb_4k = np.ones((TEX_4K, TEX_4K, 1), dtype=np.float32)
        orb_4k[vy, vx, 0] = orb_ao_v
        orb_2k = orb_4k.reshape(TEX_2K, 2, TEX_2K, 2).mean(axis=(1, 3))
        del orb_4k

        # Smooth anatomical lift mask on lower mouth / chin / upper-throat crease (z in [0.275..0.318], y < -0.20)
        # so Cycles geometric cavity AO NEVER creates a dark gray band separating head from snowy chest mane!
        chin_ao_v = (
            smoothstep(0.262, 0.274, P[:, 2])
            * (1.0 - smoothstep(0.318, 0.328, P[:, 2]))
            * smoothstep(-0.180, -0.198, P[:, 1])
            * (1.0 - smoothstep(0.056, 0.076, np.abs(P[:, 0])))
        )
        chin_ao_4k = np.zeros((TEX_4K, TEX_4K, 1), dtype=np.float32)
        chin_ao_4k[vy, vx, 0] = chin_ao_v
        chin_ao_2k = chin_ao_4k.reshape(TEX_2K, 2, TEX_2K, 2).max(axis=(1, 3))
        del chin_ao_4k

        fur_valley_ao = 0.82 + 0.18 * (h_2k ** 0.85)
        geom_clean = np.clip(0.34 + 0.66 * (geom_ao_2k ** 1.15), 0.34, 1.0)
        combined_ao = np.clip(geom_clean * fur_valley_ao * orb_2k, 0.28, 1.0)

        # Lift lower mouth/chin/upper-throat crease AO strictly >= 0.875 while preserving silky micro-valley texture!
        chin_ao_target = 0.875 + 0.095 * (h_2k ** 0.85)
        combined_ao = np.maximum(combined_ao, combined_ao * (1.0 - chin_ao_2k) + chin_ao_target * chin_ao_2k)

        # Guard exterior lower leg cylinders (z in [0.02..0.105], N.z > -0.40, |x| > 0.042) against any
        # Smart-UV overlap from hidden armpit/underbelly cavities in Cycles AO bake!
        leg_ao_v = (
            smoothstep(0.015, 0.028, P[:, 2])
            * (1.0 - smoothstep(0.092, 0.112, P[:, 2]))
            * smoothstep(-0.45, -0.20, N[:, 2])
            * smoothstep(0.036, 0.052, np.abs(P[:, 0]))
        )
        leg_ao_4k = np.zeros((TEX_4K, TEX_4K, 1), dtype=np.float32)
        leg_ao_4k[vy, vx, 0] = leg_ao_v
        leg_ao_2k = leg_ao_4k.reshape(TEX_2K, 2, TEX_2K, 2).max(axis=(1, 3))
        del leg_ao_4k
        leg_ao_target = 0.865 + 0.105 * (h_2k ** 0.85)
        combined_ao = np.maximum(combined_ao, combined_ao * (1.0 - leg_ao_2k) + leg_ao_target * leg_ao_2k)

        # Verify chin/mouth/throat AO strictly >= 0.86 on all valid texels in (z in [0.275..0.318], y < -0.20)
        is_chin_check = (P[:, 2] >= 0.275) & (P[:, 2] <= 0.318) & (P[:, 1] < -0.20) & (np.abs(P[:, 0]) < 0.055)
        chin_2k_mask = np.zeros((TEX_2K, TEX_2K), dtype=bool)
        chin_2k_mask[vy[is_chin_check] // 2, vx[is_chin_check] // 2] = True
        chin_ao_min = float(combined_ao[chin_2k_mask].min()) if chin_2k_mask.any() else 1.0
        chin_ao_med = float(np.median(combined_ao[chin_2k_mask])) if chin_2k_mask.any() else 1.0

        ao_rgb = np.stack([combined_ao, combined_ao, combined_ao], axis=-1).astype(np.float32)
        ao_rgb = dilate_uv_pull_push(ao_rgb, uv_valid_2k, local_iters=24)
        save_png_bottomup(ao_rgb, ao_path, colorspace="Non-Color", alpha=False)
        print(
            f"  SAVED 2K root/cavity AO -> {ao_path} ({os.path.getsize(ao_path)/1024/1024:.2f} MB, "
            f"p05={np.percentile(combined_ao[uv_valid_2k],5):.3f}, p50={np.percentile(combined_ao[uv_valid_2k],50):.3f}, "
            f"p95={np.percentile(combined_ao[uv_valid_2k],95):.3f}, chin_mouth_min={chin_ao_min:.3f}, chin_mouth_med={chin_ao_med:.3f})",
            flush=True,
        )
        del ao_rgb, geom_ao_2k, h_2k, orb_2k, chin_ao_2k, leg_ao_2k
    else:
        print("[6/7] --albedo-only: reusing freshly baked 4K normal, 2K flow/len, and 2K Cycles AO maps.", flush=True)

    # 9. Mandatory Visual Verification Render (3-angle Cycles preview!)
    print("[7/7] Rendering 3-angle Cycles verification preview...", flush=True)
    prev_path = os.path.join(DBG_DIR, "v5_photo_proj_preview.png")
    render_verification_preview(cat_obj, lm, albedo_path, nrm_path, ao_path, prev_path)

    print(f"=== ALL DONE in {time.time()-T0:.1f}s! ===", flush=True)


if __name__ == "__main__":
    main()
