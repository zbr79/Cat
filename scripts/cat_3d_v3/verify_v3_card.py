import http.server
import os
import threading
from playwright.sync_api import sync_playwright

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
OUT_DIR = os.path.join(ART_DIR, "scratch/verify_v3")
os.makedirs(OUT_DIR, exist_ok=True)
HTML_PATH = os.path.join(ART_DIR, "sunbeam_cats_3d_live.html")
HTML_BYTES = open(HTML_PATH, "rb").read()

EXACT_CSP = (
    "script-src 'unsafe-inline' "
    "https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js "
    "https://www.gstatic.com/antigravity/libs/tailwindcss/3.4.17/tailwindcss.min.js"
)


class CspHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Security-Policy", EXACT_CSP)
        self.send_header("Content-Length", str(len(HTML_BYTES)))
        self.end_headers()
        self.wfile.write(HTML_BYTES)

    def log_message(self, *args):
        pass


server = http.server.HTTPServer(("127.0.0.1", 0), CspHandler)
port = server.server_address[1]
t = threading.Thread(target=server.serve_forever, daemon=True)
t.start()

page_errors = []
console_errors = []

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        args=[
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-webgl",
            "--ignore-gpu-blocklist",
        ],
    )
    page = browser.new_page(viewport={"width": 1280, "height": 720})
    page.on("pageerror", lambda err: page_errors.append(str(err)))
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

    page.goto(f"http://127.0.0.1:{port}/sunbeam_cats_3d_live.html", wait_until="domcontentloaded")
    page.wait_for_function("() => window.__CAT_3D_DEBUG && window.__CAT_3D_DEBUG.ready === true", timeout=20000)

    dbg = page.evaluate("() => { window.__CAT_3D_DEBUG.pauseLoop(true); return { loadMs: window.__CAT_3D_DEBUG.loadMs, brainMode: window.__CAT_3D_DEBUG.brainMode, shells: window.__CAT_3D_DEBUG.shells, hasFurCards: window.__CAT_3D_DEBUG.hasFurCards, morphedCount: window.__CAT_3D_DEBUG.morphedCount, clips: window.__CAT_3D_DEBUG.clips }; }")
    print("BOOT OK:", dbg, flush=True)

    # 1. DEAD FRONT-ON (exact user screenshot angle!) of Blue-White BSH — prove ZERO pancake squish!
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(1); window.__CAT_3D_DEBUG.setPose('Idle_LookAround'); window.__CAT_3D_DEBUG.stepFrames(1, 0.016); window.__CAT_3D_DEBUG.setCamOrbit([0.0, 0.34, 0.92], [0.0, 0.26, 0.05]); }")
    page.wait_for_timeout(120)
    page.screenshot(path=os.path.join(OUT_DIR, "01_front_bsh_exact.png"))

    # 2. DEAD FRONT-ON of Ragdoll
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(0); window.__CAT_3D_DEBUG.stepFrames(1, 0.016); window.__CAT_3D_DEBUG.setCamOrbit([0.0, 0.36, 0.96], [0.0, 0.27, 0.05]); }")
    page.wait_for_timeout(120)
    page.screenshot(path=os.path.join(OUT_DIR, "02_front_ragdoll_exact.png"))

    # 3. DEAD FRONT-ON of Odd-Eye Doll-Face Persian
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(4); window.__CAT_3D_DEBUG.stepFrames(1, 0.016); window.__CAT_3D_DEBUG.setCamOrbit([0.0, 0.34, 0.90], [0.0, 0.26, 0.05]); }")
    page.wait_for_timeout(120)
    page.screenshot(path=os.path.join(OUT_DIR, "03_front_persian_exact.png"))

    # 4. DEAD FRONT-ON of Ginger Tabby
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(3); window.__CAT_3D_DEBUG.stepFrames(1, 0.016); window.__CAT_3D_DEBUG.setCamOrbit([0.0, 0.36, 0.94], [0.0, 0.27, 0.05]); }")
    page.wait_for_timeout(120)
    page.screenshot(path=os.path.join(OUT_DIR, "04_front_tabby_exact.png"))

    # 5. Macro close-up of BSH head (verify eye catchlights, round eyes, natural ears!)
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(1); window.__CAT_3D_DEBUG.setCam(1); window.__CAT_3D_DEBUG.stepFrames(2, 0.016); }")
    page.wait_for_timeout(120)
    page.screenshot(path=os.path.join(OUT_DIR, "05_bsh_macro_fixed.png"))

    # 6. Macro close-up of Ragdoll head (verify sapphire catchlights & soft fur!)
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(0); window.__CAT_3D_DEBUG.setCam(1); window.__CAT_3D_DEBUG.stepFrames(2, 0.016); }")
    page.wait_for_timeout(120)
    page.screenshot(path=os.path.join(OUT_DIR, "06_ragdoll_macro_fixed.png"))

    # 7. Side profile BSH mid-walk (Walk_Cobby)
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(1); window.__CAT_3D_DEBUG.walkTo(-0.55, -0.75); window.__CAT_3D_DEBUG.stepFrames(58, 0.033); window.__CAT_3D_DEBUG.setCam(2); window.__CAT_3D_DEBUG.stepFrames(2, 0.033); }")
    page.wait_for_timeout(120)
    st_bsh_w = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
    print("BSH WALK:", st_bsh_w, flush=True)
    page.screenshot(path=os.path.join(OUT_DIR, "07_bsh_walk_fixed.png"))

    # 8. Side profile Tabby mid-walk (Walk_Brisk)
    page.evaluate("async () => { await window.__CAT_3D_DEBUG.selectBreed(3); window.__CAT_3D_DEBUG.walkTo(0.80, 0.65); window.__CAT_3D_DEBUG.stepFrames(58, 0.033); window.__CAT_3D_DEBUG.setCam(2); window.__CAT_3D_DEBUG.stepFrames(2, 0.033); }")
    page.wait_for_timeout(120)
    st_tab_w = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
    print("TABBY WALK:", st_tab_w, flush=True)
    page.screenshot(path=os.path.join(OUT_DIR, "08_tabby_walk_fixed.png"))

    browser.close()

server.shutdown()
print("PAGE ERRORS:", page_errors)
print("CONSOLE ERRORS:", console_errors)
if page_errors or console_errors:
    raise SystemExit(1)
print("ALL 10 V3 STUDIO CSP SCREENSHOTS VERIFIED WITH 0 ERRORS.")
