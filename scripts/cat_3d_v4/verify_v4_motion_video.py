import http.server
import io
import json
import math
import os
import threading
import time
import av
from PIL import Image
from playwright.sync_api import sync_playwright

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
HTML_PATH = os.path.join(ART_DIR, "sunbeam_cats_3d_live.html")
OUT_DIR = os.path.join(ART_DIR, "scratch/verify_v4")
os.makedirs(OUT_DIR, exist_ok=True)

HTML_BYTES = open(HTML_PATH, "rb").read()

EXACT_CSP = (
    "default-src 'none'; "
    "script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; "
    "img-src data: blob:; "
    "media-src data: blob:; "
    "connect-src blob:"
)


class StrictCspHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Security-Policy", EXACT_CSP)
        self.send_header("Content-Length", str(len(HTML_BYTES)))
        self.end_headers()
        self.wfile.write(HTML_BYTES)

    def log_message(self, *args):
        pass


def write_vp9_webm(out_path, frames_pil, fps=18, bit_rate=1_100_000):
    w, h = frames_pil[0].size
    container = av.open(out_path, mode="w", format="webm")
    stream = container.add_stream("libvpx-vp9", rate=fps)
    stream.width = w
    stream.height = h
    stream.pix_fmt = "yuv420p"
    stream.bit_rate = bit_rate
    stream.options = {"crf": "28", "b:v": "0", "deadline": "realtime", "cpu-used": "6"}
    for im in frames_pil:
        rgb = im.convert("RGB")
        if rgb.size != (w, h):
            rgb = rgb.resize((w, h), Image.Resampling.LANCZOS)
        frame = av.VideoFrame.from_image(rgb)
        for pkt in stream.encode(frame):
            container.mux(pkt)
    for pkt in stream.encode():
        container.mux(pkt)
    container.close()
    return os.path.getsize(out_path)


def grab_frame_pil(page, quality=0.92):
    data_url = page.evaluate("([q]) => window.__CAT_3D_DEBUG.captureJpegDataUrl(q)", [quality])
    b64 = data_url.split(",", 1)[1]
    import base64
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")


server = http.server.HTTPServer(("127.0.0.1", 0), StrictCspHandler)
port = server.server_address[1]
t = threading.Thread(target=server.serve_forever, daemon=True)
t.start()

page_errors = []
console_errors = []
report = {"gates": {}, "pngs": [], "videos": []}
t_start = time.time()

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

    print(f"[verify_v4] Loading under exact CSP on port {port}...", flush=True)
    page.goto(f"http://127.0.0.1:{port}/sunbeam_cats_3d_live.html", wait_until="domcontentloaded")
    page.wait_for_function("() => window.__CAT_3D_DEBUG && window.__CAT_3D_DEBUG.ready === true", timeout=25000)

    boot = page.evaluate("""() => {
      const D = window.__CAT_3D_DEBUG;
      D.pauseLoop(true);
      return {
        ready: D.ready,
        loadMs: D.loadMs,
        brainMode: D.brainMode,
        breeds: D.breeds,
        boneCount: D.boneCount,
        clipCount: D.clipCount,
        morphedCount: D.morphedCount,
        shells: D.shells,
        hasFurCards: D.hasFurCards,
        clips: D.clips,
      };
    }""")
    print("BOOT OK:", json.dumps(boot), flush=True)
    report["boot"] = boot

    assert boot["brainMode"] == "rust-wasm2js", f"Expected rust-wasm2js, got {boot['brainMode']}"
    assert boot["morphedCount"] >= 1, f"Expected morphedCount >= 1, got {boot['morphedCount']}"
    assert boot["boneCount"] == 45, f"Expected boneCount == 45, got {boot['boneCount']}"
    assert boot["clipCount"] == 19, f"Expected clipCount == 19, got {boot['clipCount']}"

    # ── 1. CAPTURE 6 CRISP PNGs (1280x720) ──
    print("[verify_v4] Capturing 6 crisp hero/macro PNGs...", flush=True)
    png_specs = [
        ("01_front_bsh_v4.png",        1, [0.06, 0.35, 0.90], [0.0, 0.25, 0.04], False),
        ("02_front_ragdoll_v4.png",    0, [0.06, 0.36, 0.96], [0.0, 0.26, 0.04], False),
        ("03_front_persian_v4.png",    4, [0.06, 0.34, 0.88], [0.0, 0.25, 0.04], False),
        ("04_front_chinchilla_v4.png", 7, [0.06, 0.34, 0.88], [0.0, 0.25, 0.04], False),
        ("05_macro_bsh_eye_v4.png",    1, None,               None,              True),
        ("06_macro_ragdoll_eye_v4.png",0, None,               None,              True),
    ]
    for fname, b_idx, pos, tgt, is_macro in png_specs:
        page.evaluate(
            """async ([bIdx, pos, tgt, isMacro]) => {
              const D = window.__CAT_3D_DEBUG;
              D.setTime(1);
              D.setPositionAndYaw(0, 0, 0);
              await D.selectBreed(bIdx);
              D.triggerAction("stand");
              D.stepFrames(8, 1/60, false);
              if (isMacro) {
                D.setCam(1);
              } else {
                D.setCamOrbit(pos, tgt);
              }
            }""",
            [b_idx, pos, tgt, is_macro],
        )
        page.wait_for_timeout(40)
        out_p = os.path.join(OUT_DIR, fname)
        page.screenshot(path=out_p)
        st = page.evaluate("() => window.__CAT_3D_DEBUG.getState()")
        report["pngs"].append({"file": fname, "breed": st["breed"], "pawWorldY": st["pawWorldY"], "lidUpperDeg": st["lidUpperDeg"], "pupilDilation": round(st["pupilDilation"], 3)})
        print(f"  PNG {fname}: breed={st['breed']} pawY={st['pawWorldY']} lidUp={st['lidUpperDeg']}deg pupil={st['pupilDilation']:.3f}", flush=True)

    # ── 2. NUMERIC KINEMATICS GATES ──
    print("[verify_v4] Running numeric kinematics gates...", flush=True)

    # Gate 1: Idle_Stand 6s test (180 steps @ dt=1/30 = 6.0s)
    page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      await D.selectBreed(0);
      D.setPositionAndYaw(0, 0, 0);
      D.triggerAction("stand");
      D.setCamOrbit([0.36, 0.34, 0.72], [0.0, 0.28, 0.14]);
    }""")
    idle_lid_min = 0.0
    idle_eye_max = 0.0
    idle_ear_diff_max = 0.0
    idle_head_yaws = []
    for f in range(180):
        if f == 36:
            page.mouse.move(980, 320)
        elif f == 96:
            page.mouse.move(260, 340)
        elif f == 120:
            page.evaluate("() => window.__CAT_3D_DEBUG.triggerAction('slow_blink')")
        st = page.evaluate("() => { window.__CAT_3D_DEBUG.stepFrames(1, 1/30, false); return window.__CAT_3D_DEBUG.getState(); }")
        idle_lid_min = min(idle_lid_min, st["lidUpperDeg"])
        idle_eye_max = max(idle_eye_max, abs(st["eyeLocalYawL"]))
        idle_ear_diff_max = max(idle_ear_diff_max, st["earDiffDeg"])
        idle_head_yaws.append(st["headYawWorld"])

    reversals = 0
    prev_sign = 0
    for i in range(2, len(idle_head_yaws)):
        dv = idle_head_yaws[i] - idle_head_yaws[i - 1]
        if abs(dv) > 0.008:
            sgn = 1 if dv > 0 else -1
            if prev_sign != 0 and sgn != prev_sign:
                reversals += 1
            prev_sign = sgn

    gate1 = {
        "minLidUpperDeg": round(idle_lid_min, 2),
        "maxEyeLocalYawRad": round(idle_eye_max, 4),
        "maxEarDiffDeg": round(idle_ear_diff_max, 2),
        "headSignReversals": reversals,
        "pass": (idle_lid_min >= -70.0) and (idle_eye_max > 0.01) and (idle_ear_diff_max > 2.0) and (reversals < 18),
    }
    report["gates"]["idle_6s"] = gate1
    print("  GATE 1 (Idle 6s):", json.dumps(gate1), flush=True)

    # Gate 2: Walk + 129 deg turn causality (t_eye < t_head < t_pelvis) & grounded paws
    turn_metrics = page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      await D.selectBreed(0); // Walk_Plush
      D.setPositionAndYaw(0, 0, 0);
      D.triggerAction("stand");
      D.stepFrames(15, 1/60, false);
      D.callTo(-0.72, -0.58); // ~129 deg behind-right!
      let tEye = null, tHead = null, tChest = null, tPelvis = null;
      let minPawY = 99, maxSpine = 0, maxSlip = 0;
      const clipsSeen = new Set();
      const dt = 1/60;
      for (let i = 1; i <= 210; i++) {
        D.stepFrames(1, dt, false);
        const s = D.getState();
        const t = i * dt;
        clipsSeen.add(s.activeClip);
        if (tEye === null && Math.abs(s.eyeYawWorld) > 0.14) tEye = t;
        if (tHead === null && Math.abs(s.headYawWorld) > 0.14) tHead = t;
        if (tChest === null && Math.abs(s.chestYawWorld) > 0.14) tChest = t;
        if (tPelvis === null && Math.abs(s.pelvisYawWorld) > 0.14) tPelvis = t;
        if (s.pawWorldY.minPawY < minPawY) minPawY = s.pawWorldY.minPawY;
        if (Math.abs(s.spineYawRad) > maxSpine) maxSpine = Math.abs(s.spineYawRad);
        if (s.footSlipMmPerFrame > maxSlip) maxSlip = s.footSlipMmPerFrame;
      }
      const fin = D.getState();
      const distMoved = Math.hypot(fin.pos[0], fin.pos[2]);

      await D.selectBreed(1);
      D.setPositionAndYaw(0, 0, 0);
      D.callTo(0.0, 0.85);
      D.stepFrames(55, 1/60, false);
      const stCobby = D.getState();

      await D.selectBreed(3);
      D.setPositionAndYaw(0, 0, 0);
      D.callTo(0.0, 0.85);
      D.stepFrames(55, 1/60, false);
      const stBrisk = D.getState();

      return {
        tEye: tEye !== null ? Number(tEye.toFixed(4)) : null,
        tHead: tHead !== null ? Number(tHead.toFixed(4)) : null,
        tChest: tChest !== null ? Number(tChest.toFixed(4)) : null,
        tPelvis: tPelvis !== null ? Number(tPelvis.toFixed(4)) : null,
        minPawY: Number(minPawY.toFixed(5)),
        maxSpineRad: Number(maxSpine.toFixed(3)),
        distMoved: Number(distMoved.toFixed(3)),
        maxFootSlipMm: Number(maxSlip.toFixed(2)),
        clipsSeen: Array.from(clipsSeen),
        cobbyClip: stCobby.activeClip,
        cobbyMinPawY: stCobby.pawWorldY.minPawY,
        briskClip: stBrisk.activeClip,
        briskMinPawY: stBrisk.pawWorldY.minPawY,
      };
    }""")
    g2_causal = (
        turn_metrics["tEye"] is not None
        and turn_metrics["tHead"] is not None
        and turn_metrics["tPelvis"] is not None
        and turn_metrics["tEye"] < turn_metrics["tHead"] < turn_metrics["tPelvis"]
    )
    g2_pass = (
        g2_causal
        and turn_metrics["minPawY"] >= -0.005
        and turn_metrics["cobbyMinPawY"] >= -0.005
        and turn_metrics["briskMinPawY"] >= -0.005
        and turn_metrics["distMoved"] > 0.25
        and turn_metrics["maxSpineRad"] > 0.12
    )
    turn_metrics["causalOrderOk"] = g2_causal
    turn_metrics["pass"] = g2_pass
    report["gates"]["walk_turn_120"] = turn_metrics
    print("  GATE 2 (Walk + 129deg Turn):", json.dumps(turn_metrics), flush=True)

    # Gate 3: Sit_Alert, Loaf_Rest, Sleep_Curl grounding
    posture_metrics = page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      await D.selectBreed(0);
      D.setPositionAndYaw(0, 0, 0);
      const out = {};
      for (const act of ["sit", "loaf", "sleep"]) {
        D.triggerAction(act);
        D.stepFrames(80, 1/30, false);
        const s = D.getState();
        out[act] = {
          posture: s.posture,
          activeClip: s.activeClip,
          pawWorldY: s.pawWorldY,
          tailMinWorldY: Number(s.tailMinWorldY.toFixed(4)),
        };
      }
      return out;
    }""")
    g3_pass = all(
        posture_metrics[k]["pawWorldY"]["minPawY"] >= -0.005
        and posture_metrics[k]["pawWorldY"]["minPawY"] <= 0.055
        for k in ("sit", "loaf", "sleep")
    ) and posture_metrics["loaf"]["pawWorldY"]["bellyY"] < 0.15 and posture_metrics["sleep"]["pawWorldY"]["bellyY"] < 0.15
    posture_metrics["pass"] = g3_pass
    report["gates"]["posture_grounding"] = posture_metrics
    print("  GATE 3 (Postures Grounding):", json.dumps(posture_metrics), flush=True)

    # Gate 4: Belly overstimulation drag test
    overstim_metrics = page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      await D.selectBreed(1);
      D.setPositionAndYaw(0, 0, 0);
      D.triggerAction("stand");
      D.stepFrames(30, 1/30, false);
      const before = D.getState();
      const after = D.simulatePetDrag("Belly", 16, 1/30);
      D.stepFrames(15, 1/30, false);
      const post = D.getState();
      return {
        beforeStage: before.overstimStage,
        afterStage: after.overstimStage,
        afterStimLoad: after.stimLoad,
        afterCoreOverstim: after.coreOverstimStage,
        warningCue: after.warningCue || post.warningCue,
        postLocoState: post.locoState,
      };
    }""")
    g4_pass = overstim_metrics["afterStage"] >= 3 and bool(overstim_metrics["warningCue"])
    overstim_metrics["pass"] = g4_pass
    report["gates"]["belly_overstim"] = overstim_metrics
    print("  GATE 4 (Belly Overstim):", json.dumps(overstim_metrics), flush=True)

    # ── 3. RECORD 4 REAL VP9 .WEBM MOTION VIDEOS (640x360 @ 12 fps, 1 WebGL render/frame!) ──
    print("[verify_v4] Resizing WebGL canvas to 640x360 for 4 smooth VP9 .webm motion videos...", flush=True)
    page.evaluate("() => window.__CAT_3D_DEBUG.resizeViewport(640, 360)")

    # Video 1: v4_01_idle_gaze_blink.webm (42 frames @ 12 fps = 3.5s) — BSH closeup: alert upright ears, gaze snaps, slow blink & evening pupil bloom!
    t_v = time.time()
    print("  Recording v4_01_idle_gaze_blink.webm...", flush=True)
    page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      D.setTime(1);
      await D.resetCalm(1);
      D.stepFrames(8, 1/30, false);
      D.setCamOrbit([0.14, 0.36, 0.44], [0.0, 0.31, 0.16], false);
    }""")
    frames_v1 = []
    for i in range(42):
        if i == 6:
            page.evaluate("() => window.__CAT_3D_DEBUG.lookAtWorld(0.65, 0.42, 0.65)")
        elif i == 14:
            page.evaluate("() => window.__CAT_3D_DEBUG.triggerAction('slow_blink')")
        elif i == 25:
            page.evaluate("() => window.__CAT_3D_DEBUG.lookAtWorld(-0.65, 0.38, 0.55)")
        elif i == 29:
            page.evaluate("() => window.__CAT_3D_DEBUG.setTime(3)")
        page.evaluate("() => window.__CAT_3D_DEBUG.stepFrames(3, 1/32, false)")
        frames_v1.append(grab_frame_pil(page))
        if (i + 1) % 14 == 0:
            print(f"    v1 {i+1}/42 ({time.time()-t_v:.1f}s)", flush=True)
    v1_path = os.path.join(OUT_DIR, "v4_01_idle_gaze_blink.webm")
    v1_sz = write_vp9_webm(v1_path, frames_v1, fps=12)
    report["videos"].append({"file": "v4_01_idle_gaze_blink.webm", "frames": len(frames_v1), "fps": 12, "kb": round(v1_sz / 1024, 1)})
    print(f"    -> {v1_path} ({v1_sz/1024:.1f} KB in {time.time()-t_v:.1f}s)", flush=True)

    # Video 2: v4_02_walk_and_turn.webm (44 frames @ 12 fps = 3.7s) — Calm Ragdoll plush walk + full C-spine 180 turn + walk back across rug!
    t_v = time.time()
    print("  Recording v4_02_walk_and_turn.webm...", flush=True)
    page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      D.setTime(1);
      await D.resetCalm(0);
      D.setPositionAndYaw(-0.52, -0.25, 0.35);
      D.stepFrames(6, 1/30, false);
      D.callTo(0.55, 0.32);
    }""")
    frames_v2 = []
    for i in range(44):
        if i == 20:
            page.evaluate("() => window.__CAT_3D_DEBUG.callTo(-0.55, -0.22)")
        page.evaluate(
            """([idx]) => {
              const D = window.__CAT_3D_DEBUG;
              D.stepFrames(4, 1/36, false);
              const s = D.getState();
              const ang = 0.68 + idx * 0.014;
              const cx = s.pos[0] + Math.sin(ang) * 1.05;
              const cz = s.pos[2] + Math.cos(ang) * 1.05;
              D.setCamOrbit([cx, 0.42, cz], [s.pos[0], 0.19, s.pos[2]], false);
            }""",
            [i],
        )
        frames_v2.append(grab_frame_pil(page))
        if (i + 1) % 14 == 0:
            print(f"    v2 {i+1}/44 ({time.time()-t_v:.1f}s)", flush=True)
    v2_path = os.path.join(OUT_DIR, "v4_02_walk_and_turn.webm")
    v2_sz = write_vp9_webm(v2_path, frames_v2, fps=12)
    report["videos"].append({"file": "v4_02_walk_and_turn.webm", "frames": len(frames_v2), "fps": 12, "kb": round(v2_sz / 1024, 1)})
    print(f"    -> {v2_path} ({v2_sz/1024:.1f} KB in {time.time()-t_v:.1f}s)", flush=True)

    # Video 3: v4_03_postures_eat_groom.webm (48 frames @ 12 fps = 4.0s) — Golden hour: Sit -> Loaf -> Sleep_Curl -> Wake_Stretch -> Eat -> Groom!
    t_v = time.time()
    print("  Recording v4_03_postures_eat_groom.webm...", flush=True)
    page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      D.setTime(2);
      await D.resetCalm(0);
      D.setPositionAndYaw(0.0, 0.0, 0.28);
      D.stepFrames(6, 1/30, false);
      D.setCamOrbit([0.56, 0.36, 0.72], [0.0, 0.16, 0.04], false);
    }""")
    frames_v3 = []
    cue_map = {1: "sit", 8: "loaf", 16: "sleep", 28: "stretch", 36: "eat_now", 42: "groom"}
    for i in range(48):
        if i in cue_map:
            page.evaluate("([act]) => window.__CAT_3D_DEBUG.triggerAction(act)", [cue_map[i]])
        page.evaluate("() => window.__CAT_3D_DEBUG.stepFrames(6, 1/24, false)")
        frames_v3.append(grab_frame_pil(page))
        if (i + 1) % 16 == 0:
            print(f"    v3 {i+1}/48 ({time.time()-t_v:.1f}s)", flush=True)
    v3_path = os.path.join(OUT_DIR, "v4_03_postures_eat_groom.webm")
    v3_sz = write_vp9_webm(v3_path, frames_v3, fps=12)
    report["videos"].append({"file": "v4_03_postures_eat_groom.webm", "frames": len(frames_v3), "fps": 12, "kb": round(v3_sz / 1024, 1)})
    print(f"    -> {v3_path} ({v3_sz/1024:.1f} KB in {time.time()-t_v:.1f}s)", flush=True)

    # Video 4: v4_04_pet_and_play.webm (44 frames @ 12 fps = 3.7s) — Calm Ginger Tabby: Chin pet lean-in -> Belly overstim swat/retreat -> Calm yarn ball chase & pounce!
    t_v = time.time()
    print("  Recording v4_04_pet_and_play.webm...", flush=True)
    page.evaluate("""async () => {
      const D = window.__CAT_3D_DEBUG;
      D.setTime(1);
      await D.resetCalm(3);
      D.setPositionAndYaw(0.0, 0.0, 0.18);
      D.stepFrames(6, 1/30, false);
      D.setCamOrbit([0.48, 0.35, 0.68], [0.0, 0.21, 0.06], false);
    }""")
    frames_v4 = []
    for i in range(44):
        if i < 11:
            page.evaluate("() => window.__CAT_3D_DEBUG.simulatePetDrag('Chin', 1, 1/24, false)")
        elif i < 22:
            page.evaluate("() => window.__CAT_3D_DEBUG.simulatePetDrag('Belly', 1, 1/24, false)")
        else:
            if i == 22:
                page.evaluate("""async () => {
                  const D = window.__CAT_3D_DEBUG;
                  await D.resetCalm(3);
                  D.triggerAction("toy");
                }""")
            page.evaluate("""() => {
              const D = window.__CAT_3D_DEBUG;
              D.stepFrames(4, 1/32, false);
              const s = D.getState();
              D.setCamOrbit([s.pos[0] + 0.72, 0.48, s.pos[2] + 0.88], [s.pos[0], 0.18, s.pos[2]], false);
            }""")
        frames_v4.append(grab_frame_pil(page))
        if (i + 1) % 14 == 0:
            print(f"    v4 {i+1}/44 ({time.time()-t_v:.1f}s)", flush=True)
    v4_path = os.path.join(OUT_DIR, "v4_04_pet_and_play.webm")
    v4_sz = write_vp9_webm(v4_path, frames_v4, fps=12)
    report["videos"].append({"file": "v4_04_pet_and_play.webm", "frames": len(frames_v4), "fps": 12, "kb": round(v4_sz / 1024, 1)})
    print(f"    -> {v4_path} ({v4_sz/1024:.1f} KB in {time.time()-t_v:.1f}s)", flush=True)

    browser.close()

server.shutdown()
report["page_errors"] = page_errors
report["console_errors"] = console_errors
report["elapsed_s"] = round(time.time() - t_start, 2)

with open(os.path.join(OUT_DIR, "verify_v4_report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("\nPAGE ERRORS:", page_errors)
print("CONSOLE ERRORS:", console_errors)
print(f"TOTAL TIME: {report['elapsed_s']}s")

all_gates_ok = all(g["pass"] for g in report["gates"].values())
if page_errors or console_errors or not all_gates_ok:
    print("FAIL! Gates summary:", {k: v["pass"] for k, v in report["gates"].items()})
    raise SystemExit(1)

print("ALL V4 CSP, KINEMATICS GATES, 6 PNGs & 4 VP9 WEBM VIDEOS PASSED WITH 0 ERRORS!")
