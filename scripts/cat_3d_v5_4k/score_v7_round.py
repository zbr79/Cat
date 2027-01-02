#!/usr/bin/env python3
"""Objective multi-angle 1-on-1 visual capture & silhouette/landmark scorer for v7 Ragdoll rounds (pure PIL + Playwright)."""
import base64
import collections
import functools
import http.server
import io
import json
import math
import os
import statistics
import sys
import threading
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
REF_FRONT = os.path.join(ART_DIR, "ragdoll_front_orthographic_4k_1798870566933.jpg")
REF_SIDE = os.path.join(ART_DIR, "ragdoll_side_orthographic_4k_1798870688436.jpg")
REF_TOP = os.path.join(ART_DIR, "ragdoll_top_back_orthographic_4k_1798870590667.jpg")


def start_server():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ART_DIR)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def decode_data_url(data_url):
    _, b64 = data_url.split(",", 1)
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")


def load_font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def extract_fg_mask(img_rgb, mode="live", work_max=340):
    """Extract clean cat foreground silhouette (PIL 'L' 0/255) using 2D border-field backdrop subtraction."""
    w0, h0 = img_rgb.size
    sc = min(1.0, work_max / max(w0, h0))
    w, h = max(32, int(round(w0 * sc))), max(32, int(round(h0 * sc)))
    im = img_rgb.resize((w, h), Image.Resampling.BILINEAR)
    px = im.load()

    bw = max(6, int(w * 0.03))
    bh = max(6, int(h * 0.03))

    # Per-row left & right border medians (handles vertical studio gradient + slight horizontal vignette!)
    left_row = []
    right_row = []
    for y in range(h):
        l_rgb = [px[x, y] for x in range(bw)]
        r_rgb = [px[x, y] for x in range(w - bw, w)]
        left_row.append((
            statistics.median(c[0] for c in l_rgb),
            statistics.median(c[1] for c in l_rgb),
            statistics.median(c[2] for c in l_rgb),
        ))
        right_row.append((
            statistics.median(c[0] for c in r_rgb),
            statistics.median(c[1] for c in r_rgb),
            statistics.median(c[2] for c in r_rgb),
        ))

    # For photo mode, also measure top-strip horizontal vignette delta so neutral gray backdrop vignette NEVER leaks!
    top_delta = [(0.0, 0.0, 0.0)] * w
    if mode == "photo":
        l0, r0 = left_row[bh // 2], right_row[bh // 2]
        for x in range(w):
            t_x = x / max(1, w - 1)
            lin_r = l0[0] * (1.0 - t_x) + r0[0] * t_x
            lin_g = l0[1] * (1.0 - t_x) + r0[1] * t_x
            lin_b = l0[2] * (1.0 - t_x) + r0[2] * t_x
            col_top = [px[x, y] for y in range(bh)]
            mr = statistics.median(c[0] for c in col_top)
            mg = statistics.median(c[1] for c in col_top)
            mb = statistics.median(c[2] for c in col_top)
            # Only trust top border pixels that look like neutral studio backdrop (low sat)
            if max(mr, mg, mb) - min(mr, mg, mb) < 12.0:
                top_delta[x] = (mr - lin_r, mg - lin_g, mb - lin_b)

    mask = Image.new("L", (w, h), 0)
    mp = mask.load()

    for y in range(h):
        lr, lg, lb = left_row[y]
        rr, rg, rb = right_row[y]
        for x in range(w):
            t_x = x / max(1, w - 1)
            bgr = lr * (1.0 - t_x) + rr * t_x + top_delta[x][0]
            bgg = lg * (1.0 - t_x) + rg * t_x + top_delta[x][1]
            bgb = lb * (1.0 - t_x) + rb * t_x + top_delta[x][2]
            bg_lum = (bgr + bgg + bgb) / 3.0

            r, g, b = px[x, y]
            diff = math.sqrt((r - bgr) ** 2 + (g - bgg) ** 2 + (b - bgb) ** 2)
            sat = max(r, g, b) - min(r, g, b)
            lum = (r + g + b) / 3.0
            if mode == "photo":
                is_neutral_bg = (sat < 10.0) and (abs(lum - bg_lum) < 26.0)
                is_soft_shadow = (lum < bg_lum - 3.0) and (lum > bg_lum - 74.0) and (sat < 10.5)
                if (diff > 20.0 or sat > 15.0) and not is_soft_shadow and not is_neutral_bg:
                    mp[x, y] = 255
            else:
                is_floor_shadow = (lum < bg_lum - 2.0) and (sat < 14.0) and (diff < 28.0)
                if diff > 10.5 and not is_floor_shadow:
                    mp[x, y] = 255

    # Close tiny gaps
    mask = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    mp = mask.load()

    # Fill interior holes from 4 borders
    bg = [[False] * w for _ in range(h)]
    q = collections.deque()
    for x in range(w):
        if mp[x, 0] == 0:
            bg[0][x] = True
            q.append((x, 0))
        if mp[x, h - 1] == 0:
            bg[h - 1][x] = True
            q.append((x, h - 1))
    for y in range(h):
        if mp[0, y] == 0 and not bg[y][0]:
            bg[y][0] = True
            q.append((0, y))
        if mp[w - 1, y] == 0 and not bg[y][w - 1]:
            bg[y][w - 1] = True
            q.append((w - 1, y))
    while q:
        cx, cy = q.popleft()
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx] and mp[nx, ny] == 0:
                bg[ny][nx] = True
                q.append((nx, ny))
    for y in range(h):
        for x in range(w):
            if not bg[y][x]:
                mp[x, y] = 255

    # Keep largest connected component
    vis = [[False] * w for _ in range(h)]
    best_comp = []
    for y in range(h):
        for x in range(w):
            if mp[x, y] > 0 and not vis[y][x]:
                comp = []
                q = collections.deque([(x, y)])
                vis[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    comp.append((cx, cy))
                    for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                        if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and mp[nx, ny] > 0:
                            vis[ny][nx] = True
                            q.append((nx, ny))
                if len(comp) > len(best_comp):
                    best_comp = comp

    out = Image.new("L", (w, h), 0)
    op = out.load()
    for cx, cy in best_comp:
        op[cx, cy] = 255
    return out


def mask_bbox(mask):
    bb = mask.getbbox()
    if bb is None:
        return (0, 0, mask.width - 1, mask.height - 1)
    return (bb[0], bb[1], bb[2] - 1, bb[3] - 1)


def normalize_mask_grid(mask, size=200, align="center"):
    x0, y0, x1, y1 = mask_bbox(mask)
    cw, ch = max(1, x1 - x0 + 1), max(1, y1 - y0 + 1)
    crop = mask.crop((x0, y0, x1 + 1, y1 + 1))
    pad = 10
    avail = size - 2 * pad
    sc = min(avail / cw, avail / ch)
    nw, nh = max(1, int(round(cw * sc))), max(1, int(round(ch * sc)))
    rs = crop.resize((nw, nh), Image.Resampling.BILINEAR)
    rp = rs.load()
    grid = [[False] * size for _ in range(size)]
    ox = (size - nw) // 2
    oy = (size - nh - pad) if align == "bottom" else (size - nh) // 2
    for y in range(nh):
        row = grid[oy + y]
        for x in range(nw):
            if rp[x, y] > 127:
                row[ox + x] = True
    return grid, (cw, ch), (x0, y0, x1, y1)


def compute_best_iou(mask_ref, mask_live, align="center"):
    size = 200
    g_ref, (rw, rh), rbox = normalize_mask_grid(mask_ref, size, align=align)
    g_liv, (lw, lh), lbox = normalize_mask_grid(mask_live, size, align=align)

    ref_bits = [0] * size
    liv_bits = [0] * size
    for y in range(size):
        rb = 0
        lb = 0
        for x in range(size):
            if g_ref[y][x]:
                rb |= 1 << x
            if g_liv[y][x]:
                lb |= 1 << x
        ref_bits[y] = rb
        liv_bits[y] = lb

    full_mask = (1 << size) - 1
    best_iou = -1.0
    best_dx, best_dy = 0, 0
    for dy in range(-8, 9, 2):
        for dx in range(-8, 9, 2):
            inter = 0
            union = 0
            for y in range(size):
                sy = y - dy
                lb = liv_bits[sy] if 0 <= sy < size else 0
                if dx > 0:
                    lb = (lb << dx) & full_mask
                elif dx < 0:
                    lb = lb >> (-dx)
                rb = ref_bits[y]
                inter += (rb & lb).bit_count()
                union += (rb | lb).bit_count()
            iou = inter / max(1, union)
            if iou > best_iou:
                best_iou = iou
                best_dx, best_dy = dx, dy

    vis = Image.new("RGB", (size, size), (24, 24, 28))
    vp = vis.load()
    for y in range(size):
        sy = y - best_dy
        lb = liv_bits[sy] if 0 <= sy < size else 0
        if best_dx > 0:
            lb = (lb << best_dx) & full_mask
        elif best_dx < 0:
            lb = lb >> (-best_dx)
        rb = ref_bits[y]
        for x in range(size):
            in_r = (rb >> x) & 1
            in_l = (lb >> x) & 1
            if in_r and in_l:
                vp[x, y] = (72, 210, 128)
            elif in_r:
                vp[x, y] = (230, 82, 82)
            elif in_l:
                vp[x, y] = (82, 165, 245)

    return {
        "iou_pct": round(best_iou * 100.0, 1),
        "ref_wh_ratio": round(rw / max(rh, 1), 3),
        "live_wh_ratio": round(lw / max(lh, 1), 3),
        "ref_bbox": list(rbox),
        "live_bbox": list(lbox),
        "overlay": vis.resize((256, 256), Image.Resampling.NEAREST),
    }


def measure_width_profile(mask, fracs):
    x0, y0, x1, y1 = mask_bbox(mask)
    w_tot = max(1, x1 - x0 + 1)
    h_tot = max(1, y1 - y0)
    mp = mask.load()
    out = {}
    for name, f in fracs.items():
        yy = int(round(y0 + f * h_tot))
        xs = []
        for y in range(max(y0, yy - 1), min(y1 + 1, yy + 2)):
            for x in range(x0, x1 + 1):
                if mp[x, y] > 0:
                    xs.append(x)
        out[name] = round((max(xs) - min(xs) + 1) / w_tot, 3) if xs else 0.0
    return out


def measure_horiz_profile(mask, fracs):
    """Measure normalized vertical thickness along horizontal X (for Top/Back horizontal view: tail=0, head=1)."""
    x0, y0, x1, y1 = mask_bbox(mask)
    w_tot = max(1, x1 - x0)
    h_tot = max(1, y1 - y0 + 1)
    mp = mask.load()
    out = {}
    for name, f in fracs.items():
        xx = int(round(x0 + f * w_tot))
        ys = []
        for x in range(max(x0, xx - 1), min(x1 + 1, xx + 2)):
            for y in range(y0, y1 + 1):
                if mp[x, y] > 0:
                    ys.append(y)
        out[name] = round((max(ys) - min(ys) + 1) / h_tot, 3) if ys else 0.0
    return out


def measure_side_landmarks(mask):
    x0, y0, x1, y1 = mask_bbox(mask)
    w = max(1, x1 - x0)
    h = max(1, y1 - y0)
    mp = mask.load()

    tail_ys = []
    for x in range(x0 + int(0.03 * w), x0 + int(0.14 * w)):
        for y in range(y0, y1 + 1):
            if mp[x, y] > 0:
                tail_ys.append(y - y0)
    if tail_ys:
        tail_top_h = round((1.0 - min(tail_ys) / h) * 100.0, 1)
        tail_bot_h = round((1.0 - max(tail_ys) / h) * 100.0, 1)
    else:
        tail_top_h, tail_bot_h = 0.0, 0.0

    belly_ys = []
    for x in range(x0 + int(0.46 * w), x0 + int(0.62 * w)):
        for y in range(y0, y1 + 1):
            if mp[x, y] > 0:
                belly_ys.append(y - y0)
    belly_bot_h = round((1.0 - max(belly_ys) / h) * 100.0, 1) if belly_ys else 0.0

    return {
        "tail_bot_pct_h": tail_bot_h,
        "tail_top_pct_h": tail_top_h,
        "belly_clearance_pct_h": belly_bot_h,
    }


def fit_panel(img, w, h, bg=(20, 22, 27)):
    src = img.convert("RGB")
    scale = min(w / src.width, h / src.height)
    nw, nh = max(1, int(round(src.width * scale))), max(1, int(round(src.height * scale)))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (w, h), bg)
    canvas.paste(resized, ((w - nw) // 2, (h - nh) // 2))
    return canvas


def label_panel(img, title, subtitle="", accent=(115, 195, 255)):
    w, h = img.size
    bar_h = 46
    out = Image.new("RGB", (w, h + bar_h), (18, 20, 26))
    out.paste(img, (0, bar_h))
    d = ImageDraw.Draw(out)
    d.rectangle([0, 0, w, bar_h], fill=(20, 23, 30))
    d.rectangle([0, 0, 5, bar_h], fill=accent)
    d.text((14, 5), title, fill=(244, 246, 250), font=load_font(16))
    if subtitle:
        d.text((14, 26), subtitle, fill=(176, 186, 202), font=load_font(12))
    return out


def main():
    round_num = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    out_dir = os.path.join(ART_DIR, f"scratch/cat_3d_build/v5_4k_hero/debug/v7_round{round_num}")
    comp_out = os.path.join(ART_DIR, f"v7_round{round_num}_comparison.png")
    os.makedirs(out_dir, exist_ok=True)

    server, port = start_server()
    url = f"http://127.0.0.1:{port}/sunbeam_cats_3d_live.html"
    errors = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-webgl",
                    "--ignore-gpu-blocklist",
                    "--no-sandbox",
                ],
            )
            page = browser.new_page(viewport={"width": 768, "height": 768})
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_function("() => window.__CAT_3D_DEBUG && window.__CAT_3D_DEBUG.ready === true", timeout=30000)
            page.evaluate("() => { window.__CAT_3D_DEBUG.pauseLoop(true); }")

            # 1) Front 1-on-1 (tight square bust portrait matching Front photo head+ruff crop, strictly level gaze!)
            page.set_viewport_size({"width": 768, "height": 768})
            page.evaluate("""async () => {
                const d = window.__CAT_3D_DEBUG;
                await d.resetCalm();
                d.setScene(1);
                d.setTime(1);
                d.setShadows(true, false);
                d.resizeViewport(768, 768, false);
                d.setPositionAndYaw(0.0, 0.0, 0.0);
                d.lookAtWorld(0.0, 0.354, 1.50);
                d.stepFrames(8, 1/15, false);
                d.setCamRaw([0.0, 0.340, 0.68], [0.0, 0.332, 0.20], [0, 1, 0], true);
            }""")
            img_front = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))
            img_front.save(os.path.join(out_dir, "01_front.png"))
            page.evaluate("() => window.__CAT_3D_DEBUG.setShadows(false, true)")
            img_front_mask = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))

            # 2) Side 1-on-1 (cat facing RIGHT matching Side photo 960x720, centered neutral studio tail!)
            page.set_viewport_size({"width": 960, "height": 720})
            page.evaluate("""async () => {
                const d = window.__CAT_3D_DEBUG;
                await d.resetCalm();
                d.setScene(1);
                d.setTime(1);
                d.setShadows(true, false);
                d.resizeViewport(960, 720, false);
                d.setPositionAndYaw(0.0, 0.0, Math.PI * 0.5);
                d.lookAtWorld(1.30, 0.35, 0.0);
                d.stepFrames(1, 1/60, false);
                d.setCamRaw([-0.04, 0.22, 1.48], [-0.04, 0.21, 0.0], [0, 1, 0], true);
            }""")
            img_side = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))
            img_side.save(os.path.join(out_dir, "02_side.png"))
            page.evaluate("() => window.__CAT_3D_DEBUG.setShadows(false, true)")
            img_side_mask = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))

            # 3) Top/Back 1-on-1 (TRUE 90-deg horizontal overhead matching Top/Back photo: tail LEFT, head RIGHT!)
            page.set_viewport_size({"width": 960, "height": 720})
            page.evaluate("""async () => {
                const d = window.__CAT_3D_DEBUG;
                d.setShadows(true, false);
                d.setCamRaw([-0.04, 1.48, 0.0], [-0.04, 0.18, 0.0], [0, 0, -1], true);
            }""")
            img_top = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))
            img_top.save(os.path.join(out_dir, "03_top_back.png"))
            page.evaluate("() => window.__CAT_3D_DEBUG.setShadows(false, true)")
            img_top_mask = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))

            # 4) Oblique Front 3/4 (check eye depth, cheeks, ruff, ears, fur mantle)
            page.set_viewport_size({"width": 768, "height": 768})
            page.evaluate("""async () => {
                const d = window.__CAT_3D_DEBUG;
                await d.resetCalm();
                d.setScene(1);
                d.setTime(1);
                d.setShadows(true, false);
                d.resizeViewport(768, 768, false);
                d.setPositionAndYaw(0.0, 0.0, 0.0);
                d.lookAtWorld(0.45, 0.34, 1.15);
                d.stepFrames(6, 1/15, false);
                d.setCamRaw([0.78, 0.36, 0.94], [0.0, 0.22, 0.02], [0, 1, 0], true);
            }""")
            img_3q = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))
            img_3q.save(os.path.join(out_dir, "04_oblique_3q.png"))

            # 5) Rear 3/4 (check snowy collar, oval torso, hind britches, plush low bottle-brush tail)
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.setShadows(true, false);
                d.setCamRaw([0.84, 0.38, -0.96], [0.0, 0.20, -0.05], [0, 1, 0], true);
            }""")
            img_back3q = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))
            img_back3q.save(os.path.join(out_dir, "05_back_3q.png"))

            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    ref_front_img = Image.open(REF_FRONT).convert("RGB")
    ref_side_img = Image.open(REF_SIDE).convert("RGB")
    ref_top_img = Image.open(REF_TOP).convert("RGB")

    m_rf = extract_fg_mask(ref_front_img, mode="photo")
    m_lf = extract_fg_mask(img_front_mask, mode="live")
    m_rs = extract_fg_mask(ref_side_img, mode="photo")
    m_ls = extract_fg_mask(img_side_mask, mode="live")
    m_rt = extract_fg_mask(ref_top_img, mode="photo")
    m_lt = extract_fg_mask(img_top_mask, mode="live")

    res_front = compute_best_iou(m_rf, m_lf, align="bottom")
    res_side = compute_best_iou(m_rs, m_ls, align="bottom")
    res_top = compute_best_iou(m_rt, m_lt, align="center")

    front_fracs = {"ear_tips": 0.14, "forehead": 0.28, "eyes": 0.42, "cheeks": 0.56, "ruff_top": 0.72, "ruff_wide": 0.88}
    fp_ref = measure_width_profile(m_rf, front_fracs)
    fp_liv = measure_width_profile(m_lf, front_fracs)

    side_ref_lm = measure_side_landmarks(m_rs)
    side_liv_lm = measure_side_landmarks(m_ls)

    top_fracs = {"tail_mid": 0.14, "hips": 0.36, "waist": 0.50, "shoulders": 0.64, "collar": 0.76, "head": 0.88}
    tp_ref = measure_horiz_profile(m_rt, top_fracs)
    tp_liv = measure_horiz_profile(m_lt, top_fracs)

    ov_strip = Image.new("RGB", (256 * 3 + 32, 304), (16, 18, 24))
    ov_panels = [
        label_panel(res_front["overlay"], f"Front IoU: {res_front['iou_pct']}%", "Green=match Red=photo Blue=live"),
        label_panel(res_side["overlay"], f"Side IoU: {res_side['iou_pct']}%", "Green=match Red=photo Blue=live"),
        label_panel(res_top["overlay"], f"Top/Back IoU: {res_top['iou_pct']}%", "Green=match Red=photo Blue=live"),
    ]
    for i, pan in enumerate(ov_panels):
        ov_strip.paste(pan, (8 + i * 264, 0))
    ov_strip.save(os.path.join(out_dir, "06_iou_overlays.png"))

    pw, ph = 520, 460
    grid = Image.new("RGB", (pw * 4 + 24, (ph + 46) * 2 + 24), (14, 16, 22))
    row1 = [
        label_panel(fit_panel(ref_front_img, pw, ph), "TARGET: Front Photo", "Studio Ragdoll portrait", (120, 215, 165)),
        label_panel(fit_panel(ref_side_img, pw, ph), "TARGET: Side Photo", f"W/H={res_side['ref_wh_ratio']} belly={side_ref_lm['belly_clearance_pct_h']}%H tail={side_ref_lm['tail_bot_pct_h']}-{side_ref_lm['tail_top_pct_h']}%H", (120, 215, 165)),
        label_panel(fit_panel(ref_top_img, pw, ph), "TARGET: Top/Back Photo", f"W/H={res_top['ref_wh_ratio']} oval longhair", (120, 215, 165)),
        label_panel(fit_panel(img_3q, pw, ph), f"LIVE R{round_num}: Oblique 3/4", "Eye socket depth + cheeks + ruff", (115, 195, 255)),
    ]
    row2 = [
        label_panel(fit_panel(img_front, pw, ph), f"LIVE R{round_num}: Front 1-on-1", f"Silhouette IoU={res_front['iou_pct']}%", (115, 195, 255)),
        label_panel(fit_panel(img_side, pw, ph), f"LIVE R{round_num}: Side 1-on-1", f"IoU={res_side['iou_pct']}% W/H={res_side['live_wh_ratio']} belly={side_liv_lm['belly_clearance_pct_h']}%H tail={side_liv_lm['tail_bot_pct_h']}-{side_liv_lm['tail_top_pct_h']}%H", (115, 195, 255)),
        label_panel(fit_panel(img_top, pw, ph), f"LIVE R{round_num}: Top/Back 1-on-1", f"IoU={res_top['iou_pct']}% W/H={res_top['live_wh_ratio']}", (115, 195, 255)),
        label_panel(fit_panel(img_back3q, pw, ph), f"LIVE R{round_num}: Back 3/4", "Collar + oval hips + plush brush tail", (115, 195, 255)),
    ]
    for ci, pan in enumerate(row1):
        grid.paste(pan, (8 + ci * (pw + 4), 8))
    for ci, pan in enumerate(row2):
        grid.paste(pan, (8 + ci * (pw + 4), 16 + ph + 46))
    grid.save(comp_out)

    summary = {
        "round": round_num,
        "errors": errors,
        "front": {
            "iou_pct": res_front["iou_pct"],
            "ref_wh": res_front["ref_wh_ratio"],
            "live_wh": res_front["live_wh_ratio"],
            "width_profile_ref": fp_ref,
            "width_profile_live": fp_liv,
        },
        "side": {
            "iou_pct": res_side["iou_pct"],
            "ref_wh": res_side["ref_wh_ratio"],
            "live_wh": res_side["live_wh_ratio"],
            "landmarks_ref": side_ref_lm,
            "landmarks_live": side_liv_lm,
        },
        "top_back": {
            "iou_pct": res_top["iou_pct"],
            "ref_wh": res_top["ref_wh_ratio"],
            "live_wh": res_top["live_wh_ratio"],
            "width_profile_ref": tp_ref,
            "width_profile_live": tp_liv,
        },
        "avg_iou_pct": round((res_front["iou_pct"] + res_side["iou_pct"] + res_top["iou_pct"]) / 3.0, 1),
        "comparison_png": comp_out,
        "overlays_png": os.path.join(out_dir, "06_iou_overlays.png"),
    }
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2), flush=True)
    if errors:
        print("ERRORS FOUND:", errors, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
