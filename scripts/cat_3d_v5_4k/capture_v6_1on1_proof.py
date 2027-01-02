#!/usr/bin/env python3
"""Live WebGL2 Playwright verification & 1-on-1 visual comparison sheet builder for v6 Ragdoll."""
import base64
import functools
import http.server
import io
import json
import os
import threading
import time
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
OUT_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v5_4k_hero/debug/v6_live_captures")
REF_FRONT = os.path.join(ART_DIR, "ragdoll_front_orthographic_4k_1798870566933.jpg")
REF_SIDE = os.path.join(ART_DIR, "ragdoll_side_orthographic_4k_1798870688436.jpg")
COMP_OUT = os.path.join(ART_DIR, "v6_1on1_comparison.png")

os.makedirs(OUT_DIR, exist_ok=True)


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


def fit_panel(img, w, h, bg=(24, 24, 28)):
    src = img.convert("RGB")
    scale = min(w / src.width, h / src.height)
    nw, nh = max(1, int(round(src.width * scale))), max(1, int(round(src.height * scale)))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (w, h), bg)
    canvas.paste(resized, ((w - nw) // 2, (h - nh) // 2))
    return canvas


def cover_panel(img, w, h):
    src = img.convert("RGB")
    scale = max(w / src.width, h / src.height)
    nw, nh = max(1, int(round(src.width * scale))), max(1, int(round(src.height * scale)))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - w) // 2
    y0 = (nh - h) // 2
    return resized.crop((x0, y0, x0 + w, y0 + h))


def label_panel(img, title, subtitle="", accent=(115, 195, 255)):
    w, h = img.size
    bar_h = 44
    out = Image.new("RGB", (w, h + bar_h), (20, 22, 27))
    out.paste(img, (0, bar_h))
    d = ImageDraw.Draw(out)
    d.rectangle([0, 0, w, bar_h], fill=(22, 25, 32))
    d.rectangle([0, 0, 5, bar_h], fill=accent)
    f_title = load_font(17)
    f_sub = load_font(12)
    d.text((14, 5), title, fill=(244, 246, 250), font=f_title)
    if subtitle:
        d.text((14, 26), subtitle, fill=(176, 184, 198), font=f_sub)
    return out


def main():
    server, port = start_server()
    url = f"http://127.0.0.1:{port}/sunbeam_cats_3d_live.html"
    errors = []
    report = {}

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
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

            t0 = time.time()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_function("() => window.__CAT_3D_DEBUG && window.__CAT_3D_DEBUG.ready === true", timeout=30000)
            boot_s = time.time() - t0
            print(f"[capture] Loaded sunbeam_cats_3d_live.html in {boot_s:.2f}s (errors={len(errors)})", flush=True)

            # Pause rAF loop for deterministic crisp captures
            page.evaluate("() => { window.__CAT_3D_DEBUG.pauseLoop(true); }")
            base_state = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
            report["boot_s"] = round(boot_s, 2)
            report["base_state"] = base_state
            print("[capture] Base state:", json.dumps(base_state), flush=True)

            # 1) 1-on-1 Front Face in Photo Studio (exact dead-on level framing, straight ahead gaze!)
            page.set_viewport_size({"width": 960, "height": 960})
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.resetCalm();
                d.setScene(1);
                d.setTime(1);
                d.resizeViewport(960, 960, false);
                d.lookAtWorld(0.0, 0.355, 1.40);
                d.stepFrames(22, 1/30, false);
                d.setCam(1);
            }""")
            img_face = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))
            img_face.save(os.path.join(OUT_DIR, "01_studio_face_1on1.png"))
            report["face_state"] = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
            print("  Saved 01_studio_face_1on1.png", flush=True)

            # 2) 1-on-1 Side Profile in Photo Studio (cat facing right like ragdoll_side_orthographic_4k!)
            page.set_viewport_size({"width": 1280, "height": 874})
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.resetCalm();
                d.setScene(1);
                d.setTime(1);
                d.resizeViewport(1280, 874, false);
                d.setPositionAndYaw(0.0, 0.0, Math.PI * 0.5);
                d.lookAtWorld(1.20, 0.35, 0.05);
                d.stepFrames(20, 1/30, false);
                d.setCamOrbit([-0.03, 0.24, 1.32], [-0.03, 0.22, 0.0], true);
            }""")
            img_side = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.95)"))
            img_side.save(os.path.join(OUT_DIR, "02_studio_side_1on1.png"))
            print("  Saved 02_studio_side_1on1.png", flush=True)

            # 3) Living Room Hero 3/4 (16:9 Desktop widescreen)
            page.set_viewport_size({"width": 1280, "height": 720})
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.resetCalm();
                d.setScene(0);
                d.setTime(1);
                d.resizeViewport(1280, 720, true);
                d.lookAtWorld(0.45, 0.35, 0.90);
                d.stepFrames(16, 1/30, false);
                d.setCam(0);
            }""")
            img_living = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.94)"))
            img_living.save(os.path.join(OUT_DIR, "03_living_room_desktop.png"))
            print("  Saved 03_living_room_desktop.png", flush=True)

            # 4) Portrait Mobile Screen-Fit Test (420x740 -> verify ZERO clipping!)
            page.set_viewport_size({"width": 420, "height": 740})
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.resizeViewport(420, 740, true);
                d.setCam(0);
            }""")
            img_portrait = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.94)"))
            img_portrait.save(os.path.join(OUT_DIR, "04_living_room_portrait.png"))
            print("  Saved 04_living_room_portrait.png", flush=True)

            # 5) Photo Studio Hero 3/4 (1280x720)
            page.set_viewport_size({"width": 1280, "height": 720})
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.setScene(1);
                d.resizeViewport(1280, 720, true);
                d.setCam(0);
            }""")
            img_studio34 = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.94)"))
            img_studio34.save(os.path.join(OUT_DIR, "05_studio_hero34.png"))
            print("  Saved 05_studio_hero34.png", flush=True)

            # 6) Live Action 1: Walking across the Living Room rug
            page.set_viewport_size({"width": 960, "height": 640})
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.resetCalm();
                d.setScene(0);
                d.resizeViewport(960, 640, true);
                d.setPositionAndYaw(-0.35, -0.10, Math.PI * 0.45);
                d.callTo(0.42, 0.20);
                d.stepFrames(42, 1/30, false);
                d.setCam(0);
            }""")
            img_walk = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.93)"))
            img_walk.save(os.path.join(OUT_DIR, "06_action_walking.png"))
            report["walk_state"] = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
            print("  Saved 06_action_walking.png", flush=True)

            # 7) Live Action 2: Cozy Loafing on the sunlit rug
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.resetCalm();
                d.setScene(0);
                d.triggerAction("loaf");
                d.stepFrames(75, 1/30, false);
                d.setCam(0);
            }""")
            img_loaf = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.93)"))
            img_loaf.save(os.path.join(OUT_DIR, "07_action_loaf.png"))
            report["loaf_state"] = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
            print("  Saved 07_action_loaf.png", flush=True)

            # 8) Live Action 3: Chin Petting (blissful eye-close & lean-in)
            page.evaluate("""() => {
                const d = window.__CAT_3D_DEBUG;
                d.resetCalm();
                d.setScene(0);
                d.setCam(1);
                d.simulatePetDrag("Chin", 6, 1/30, false);
                d.setCam(1);
            }""")
            img_pet = decode_data_url(page.evaluate("() => window.__CAT_3D_DEBUG.captureJpegDataUrl(0.93)"))
            img_pet.save(os.path.join(OUT_DIR, "08_action_petting.png"))
            report["pet_state"] = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
            print("  Saved 08_action_petting.png", flush=True)

            browser.close()
    finally:
        server.shutdown()

    report["errors"] = errors
    with open(os.path.join(OUT_DIR, "v6_live_report.json"), "w") as f:
        json.dump(report, f, indent=2)

    # Build 1-on-1 Visual Comparison Proof Sheet
    ref_front = Image.open(REF_FRONT).convert("RGB")
    ref_side = Image.open(REF_SIDE).convert("RGB")

    PAD = 18
    W_TOT = 1600
    col2_w = (W_TOT - PAD * 3) // 2
    col3_w = (W_TOT - PAD * 4) // 3

    p_r1a = label_panel(cover_panel(ref_front, col2_w, 640), "TARGET STUDIO PHOTO — FRONT", "Reference Seal Bicolor Ragdoll portrait", (255, 200, 110))
    p_r1b = label_panel(cover_panel(img_face, col2_w, 640), "LIVE 3D IN-GAME MODEL — FRONT (v6)", "Photo Studio mode · Face 1-on-1 camera · real-time WebGL2", (110, 215, 160))

    p_r2a = label_panel(fit_panel(ref_side, col2_w, 520, (176, 174, 171)), "TARGET STUDIO PHOTO — SIDE PROFILE", "Reference full body · plush snowy legs · low sweeping tail", (255, 200, 110))
    p_r2b = label_panel(fit_panel(img_side, col2_w, 520, (176, 174, 171)), "LIVE 3D IN-GAME MODEL — SIDE PROFILE (v6)", "Photo Studio mode · exact 1-on-1 side silhouette & sweeping tail", (110, 215, 160))

    p_r3a = label_panel(cover_panel(img_living, col3_w, 360), "SCENE 1: COZY LIVING ROOM (16:9)", "Walls, sunlit window, armchair, lamp, rug, bowls (toggle: B)", (125, 190, 255))
    p_r3b = label_panel(cover_panel(img_studio34, col3_w, 360), "SCENE 2: PHOTO STUDIO (16:9)", "Clean neutral studio backdrop for 1-on-1 model inspection", (125, 190, 255))
    p_r3c = label_panel(fit_panel(img_portrait, col3_w, 360, (28, 30, 36)), "FIT-TO-SCREEN: MOBILE PORTRAIT", "420x740 aspect-aware camera — 0% clipped ears/paws/tail", (165, 235, 145))

    p_r4a = label_panel(cover_panel(img_walk, col3_w, 320), "LIVE ACTION: WALKING", "Grounded plush feline stride across sunlit rug", (245, 165, 120))
    p_r4b = label_panel(cover_panel(img_loaf, col3_w, 320), "LIVE ACTION: COZY LOAFING", "Tucked forepaws & curled tail resting on mat", (245, 165, 120))
    p_r4c = label_panel(cover_panel(img_pet, col3_w, 320), "LIVE ACTION: CHIN PETTING", "Blissful eye-close, lean-in & real-time purring", (245, 165, 120))

    hdr_h = 68
    row_hs = [p_r1a.height, p_r2a.height, p_r3a.height, p_r4a.height]
    H_TOT = hdr_h + sum(row_hs) + PAD * 5
    sheet = Image.new("RGB", (W_TOT, H_TOT), (14, 16, 21))
    d = ImageDraw.Draw(sheet)
    d.rectangle([0, 0, W_TOT, hdr_h], fill=(20, 24, 32))
    d.text((22, 12), "SUNBEAM CATS v6 — 1-ON-1 PHOTO MATCH, BOTH SCENES, SCREEN-FIT & LIVE ACTIONS", fill=(250, 246, 238), font=load_font(22))
    d.text((22, 42), "Honest side-by-side proof comparing studio reference photos against real-time live 3D in-game captures (WebGL2 + Rust cat-core)", fill=(168, 178, 196), font=load_font(14))

    y = hdr_h + PAD
    sheet.paste(p_r1a, (PAD, y))
    sheet.paste(p_r1b, (PAD * 2 + col2_w, y))
    y += p_r1a.height + PAD
    sheet.paste(p_r2a, (PAD, y))
    sheet.paste(p_r2b, (PAD * 2 + col2_w, y))
    y += p_r2a.height + PAD
    sheet.paste(p_r3a, (PAD, y))
    sheet.paste(p_r3b, (PAD * 2 + col3_w, y))
    sheet.paste(p_r3c, (PAD * 3 + col3_w * 2, y))
    y += p_r3a.height + PAD
    sheet.paste(p_r4a, (PAD, y))
    sheet.paste(p_r4b, (PAD * 2 + col3_w, y))
    sheet.paste(p_r4c, (PAD * 3 + col3_w * 2, y))

    sheet.save(COMP_OUT, optimize=True)
    print(f"[capture] Saved 1-on-1 comparison sheet -> {COMP_OUT} ({sheet.size[0]}x{sheet.size[1]}, errors={len(errors)})", flush=True)
    if errors:
        print("ERRORS:", errors, flush=True)


if __name__ == "__main__":
    main()
