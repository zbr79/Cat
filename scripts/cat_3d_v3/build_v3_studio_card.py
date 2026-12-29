import base64
import gzip
import io
import json
import os
import subprocess
from PIL import Image

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
V3_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v3_cat_studio")
HERO_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/hero_cat_v1")
TEX_DIR = os.path.join(V3_DIR, "textures")
THREE_BUNDLE_DIR = os.path.join(ART_DIR, "scratch/three_bundle")
THREE_KIT_JS = os.path.join(THREE_BUNDLE_DIR, "three_kit.min.js")
CAT_GLB_PATH = os.path.join(V3_DIR, "cat_v3_studio_web.glb")
META_PATH = os.path.join(V3_DIR, "v3_cat_meta.json")
FUR_TEX_PATH = os.path.join(HERO_DIR, "textures/fur_strands_256.png")
FUR_CARD_SHEET_PATH = os.path.join(TEX_DIR, "fur_card_sheet.png")
NORM_PATH = os.path.join(HERO_DIR, "textures/cat_normal_1k.jpg")
WASM_PATH = "~/zbr79/Cat/target/wasm32-unknown-unknown/release/cat_wasm.wasm"
AUDIO_JS = "~/zbr79/Cat/crates/cat-wasm/web/audio.js"
OUT_HTML = os.path.join(ART_DIR, "sunbeam_cats_3d_live.html")


def img_to_jpg_b64(src_path, size, quality=88):
    im = Image.open(src_path).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def img_to_png_b64(src_path, size=None):
    im = Image.open(src_path).convert("RGBA")
    if size is not None and im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def file_to_gz_b64(path):
    raw = open(path, "rb").read()
    gz = gzip.compress(raw, compresslevel=9)
    return base64.b64encode(gz).decode("ascii"), len(raw), len(gz)


with open(META_PATH) as f:
    CAT_META = json.load(f)

audio_min = subprocess.check_output(
    [os.path.join(THREE_BUNDLE_DIR, "node_modules/.bin/esbuild"), AUDIO_JS, "--minify"],
    text=True,
)

# Morph target order in GLB: [Morph_CobbyBSH, Morph_DollPersian, Morph_RegalRagdoll, Morph_SleekTabby]
BREED_DEFS = [
    {
        "id": "01_ragdoll", "core": 2, "label": "布偶 Ragdoll",
        "sub": "Large Plush Longhair · Sapphire Eyes · Gliding Stride",
        "build": "Large Plush · Soft Glide",
        "il": "iris_blue", "ir": "iris_blue",
        "fur": 1.38, "lid": "#3b271c", "sheen": "#f2e4d4",
        "morphs": [0.0, 0.0, 1.0, 0.0],
        "scale": [1.06, 1.06, 1.06], "headScale": 1.00, "tailScale": 1.14,
        "cards": [0.95, 0.96, 1.12], "walk": "Walk_Plush",
    },
    {
        "id": "02_bsh_blue_white", "core": 2, "label": "蓝白英短 Blue-White",
        "sub": "Round Plush British Shorthair · Copper Eyes · Sturdy Waddle",
        "build": "Sturdy Plush · Cobby Waddle",
        "il": "iris_copper", "ir": "iris_copper",
        "fur": 0.86, "lid": "#424c5c", "sheen": "#dce3ee",
        "morphs": [1.0, 0.0, 0.0, 0.0],
        "scale": [0.98, 0.98, 0.98], "headScale": 1.02, "tailScale": 1.00,
        "cards": [0.38, 0.30, 0.0], "walk": "Walk_Cobby",
    },
    {
        "id": "03_blh_cream_white", "core": 2, "label": "乳白英长 Cream-White",
        "sub": "Fluffy British Longhair · Copper Eyes · Soft Glide",
        "build": "Fluffy Round · Soft Glide",
        "il": "iris_copper", "ir": "iris_copper",
        "fur": 1.32, "lid": "#cfa46d", "sheen": "#fae8cc",
        "morphs": [0.68, 0.35, 0.0, 0.0],
        "scale": [1.00, 1.00, 1.00], "headScale": 1.01, "tailScale": 1.10,
        "cards": [0.90, 0.95, 1.08], "walk": "Walk_Plush",
    },
    {
        "id": "04_ginger_tabby", "core": 0, "label": "橘毛 Ginger Tabby",
        "sub": "Sleek Athletic Hunter · Tall Alert Ears · Brisk Walk",
        "build": "Lean Athletic · Brisk Stalk",
        "il": "iris_amber", "ir": "iris_amber",
        "fur": 0.72, "lid": "#b8642d", "sheen": "#f0c292",
        "morphs": [0.0, 0.0, 0.0, 1.0],
        "scale": [1.02, 1.02, 1.02], "headScale": 0.99, "tailScale": 0.92,
        "cards": [0.28, 0.0, 0.0], "walk": "Walk_Brisk",
    },
    {
        "id": "05_persian_oddeye", "core": 2, "label": "球球 Odd-Eye",
        "sub": "Doll-Face White Persian · Amber & Blue Eyes · Cloud Ruff",
        "build": "Compact Cloud · Plush Glide",
        "il": "iris_amber", "ir": "iris_blue",
        "fur": 1.44, "lid": "#ebe6df", "sheen": "#ffffff",
        "morphs": [0.0, 1.0, 0.0, 0.0],
        "scale": [0.95, 0.95, 0.95], "headScale": 1.02, "tailScale": 1.16,
        "cards": [1.00, 1.06, 1.18], "walk": "Walk_Plush",
    },
    {
        "id": "06_golden_tabby", "core": 0, "label": "花花 Golden Tabby",
        "sub": "Fluffy Doll-Face · Blue-Grey Eyes · Gentle Stride",
        "build": "Fluffy Doll · Plush Glide",
        "il": "iris_bluegrey", "ir": "iris_bluegrey",
        "fur": 1.30, "lid": "#967448", "sheen": "#f2d8ac",
        "morphs": [0.25, 0.80, 0.0, 0.0],
        "scale": [0.97, 0.97, 0.97], "headScale": 1.01, "tailScale": 1.10,
        "cards": [0.92, 0.96, 1.08], "walk": "Walk_Plush",
    },
    {
        "id": "07_tuxedo_longhair", "core": 0, "label": "妃妃 Tuxedo",
        "sub": "Lithe Aristocratic Longhair · Amber Eyes · Brisk Walk",
        "build": "Lithe Longhair · Brisk Stride",
        "il": "iris_amber", "ir": "iris_amber",
        "fur": 1.18, "lid": "#1c1c22", "sheen": "#a4aab8",
        "morphs": [0.0, 0.0, 0.42, 0.65],
        "scale": [1.03, 1.03, 1.03], "headScale": 1.00, "tailScale": 1.08,
        "cards": [0.85, 0.82, 1.00], "walk": "Walk_Brisk",
    },
    {
        "id": "08_silver_chinchilla", "core": 2, "label": "糖糖 Chinchilla",
        "sub": "Dainty Silver Cloud · Violet Eyes · Soft Glide",
        "build": "Dainty Cloud · Plush Glide",
        "il": "iris_violet", "ir": "iris_violet",
        "fur": 1.38, "lid": "#d2d5de", "sheen": "#f2f5ff",
        "morphs": [0.0, 0.92, 0.0, 0.0],
        "scale": [0.93, 0.93, 0.93], "headScale": 1.02, "tailScale": 1.15,
        "cards": [0.98, 1.04, 1.14], "walk": "Walk_Plush",
    },
    {
        "id": "09_seal_himalayan", "core": 1, "label": "桃桃 Seal Point",
        "sub": "Compact Colorpoint Cloud · Blue Eyes · Plush Glide",
        "build": "Compact Plush · Soft Glide",
        "il": "iris_blue", "ir": "iris_blue",
        "fur": 1.38, "lid": "#24160f", "sheen": "#e6d2bc",
        "morphs": [0.0, 0.88, 0.25, 0.0],
        "scale": [0.96, 0.96, 0.96], "headScale": 1.02, "tailScale": 1.15,
        "cards": [0.96, 1.04, 1.14], "walk": "Walk_Plush",
    },
]

coats_b64 = {}
for b in BREED_DEFS:
    bid = b["id"]
    # Higher 896px crisp coat resolution for macro head close-ups!
    coats_b64[bid] = img_to_jpg_b64(os.path.join(TEX_DIR, f"{bid}.png"), 896, quality=88)

irises_b64 = {}
for ik in ("iris_amber", "iris_copper", "iris_blue", "iris_violet", "iris_bluegrey"):
    irises_b64[ik] = img_to_jpg_b64(os.path.join(TEX_DIR, f"{ik}.png"), 256, quality=92)

norm_b64 = img_to_jpg_b64(NORM_PATH, 512, quality=84)
fur_b64 = base64.b64encode(open(FUR_TEX_PATH, "rb").read()).decode("ascii")
fur_card_b64 = img_to_png_b64(FUR_CARD_SHEET_PATH, 512)
three_code = open(THREE_KIT_JS, "r", encoding="utf-8").read()
cat_glb_gz_b64, cat_raw_b, cat_gz_b = file_to_gz_b64(CAT_GLB_PATH)
wasm_gz_b64, wasm_raw_b, wasm_gz_b = file_to_gz_b64(WASM_PATH)

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
<title>Sunbeam Cats 3D Studio — Open 360° Cat Focus</title>
<style>
  :root {
    --bg: #1c1814;
    --panel: rgba(20, 16, 13, 0.78);
    --border: rgba(255, 226, 190, 0.22);
    --accent: #f2a452;
    --accent-soft: rgba(242, 164, 82, 0.24);
    --text: #f8f0e7;
    --muted: #cbbba8;
    --ok: #7cd992;
    --water: #6ec8f2;
    --trust: #f49bb4;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; user-select: none; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    overflow: hidden; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    touch-action: none;
  }
  #stage { position: fixed; inset: 0; width: 100%; height: 100%; display: block; cursor: grab; }
  #stage:active { cursor: grabbing; }

  .top-bar {
    position: fixed;
    top: max(12px, env(safe-area-inset-top));
    left: 12px; right: 12px;
    display: flex; align-items: flex-start; justify-content: space-between;
    gap: 10px; pointer-events: none; z-index: 20;
  }
  .hud-left { display: flex; flex-direction: column; gap: 6px; pointer-events: auto; }
  .pill-row { display: flex; align-items: center; gap: 6px; pointer-events: auto; flex-wrap: wrap; }
  .pill {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 7px 12px; border-radius: 999px;
    background: var(--panel); border: 1px solid var(--border);
    backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
    color: var(--text); font-size: 12px; font-weight: 600; line-height: 1; white-space: nowrap;
    box-shadow: 0 4px 16px rgba(0,0,0,0.28);
  }
  button.pill { cursor: pointer; transition: background 0.15s ease, border-color 0.15s ease; }
  button.pill:hover { background: rgba(38, 31, 25, 0.92); border-color: rgba(255, 226, 190, 0.42); }
  button.pill.active { background: var(--accent-soft); border-color: var(--accent); color: #ffe6c4; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--ok); box-shadow: 0 0 8px var(--ok); }

  .stats-card {
    display: flex; align-items: center; gap: 10px;
    padding: 6px 12px; border-radius: 14px;
    background: var(--panel); border: 1px solid var(--border);
    backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
    font-size: 11px; color: var(--muted);
  }
  .stat { display: flex; align-items: center; gap: 5px; }
  .meter { width: 38px; height: 5px; border-radius: 999px; background: rgba(255,255,255,0.12); overflow: hidden; }
  .meter > i { display: block; height: 100%; border-radius: 999px; transition: width 0.25s ease; }
  .m-fed > i { background: var(--accent); }
  .m-water > i { background: var(--water); }
  .m-trust > i { background: var(--trust); }
  #mood-badge { color: #ffe6c4; font-weight: 600; padding-left: 6px; border-left: 1px solid rgba(255,226,190,0.18); }

  #toast {
    position: fixed;
    top: calc(max(12px, env(safe-area-inset-top)) + 48px);
    left: 50%; transform: translateX(-50%) translateY(-4px);
    padding: 7px 14px; border-radius: 999px;
    background: rgba(18, 14, 11, 0.90); border: 1px solid var(--border);
    backdrop-filter: blur(10px);
    font-size: 12px; font-weight: 500; color: #ffebd2;
    opacity: 0; pointer-events: none; transition: opacity 0.2s ease, transform 0.2s ease;
    z-index: 26; white-space: nowrap; max-width: 86vw; overflow: hidden; text-overflow: ellipsis;
  }
  #toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

  .hint-pill {
    position: fixed;
    bottom: calc(max(12px, env(safe-area-inset-bottom)) + 114px);
    left: 50%; transform: translateX(-50%);
    padding: 4px 12px; border-radius: 999px;
    background: rgba(18, 15, 12, 0.56); border: 1px solid rgba(255, 226, 190, 0.14);
    font-size: 10.5px; color: #d8c8b6; pointer-events: none; z-index: 16;
    white-space: nowrap;
  }

  .dock-wrap {
    position: fixed;
    bottom: max(12px, env(safe-area-inset-bottom));
    left: 12px; right: 12px;
    display: flex; flex-direction: column; align-items: center; gap: 7px;
    pointer-events: none; z-index: 20;
  }
  .breed-bar {
    pointer-events: auto;
    display: flex; flex-wrap: nowrap; align-items: center; gap: 3px;
    max-width: min(1040px, 100%);
    overflow-x: auto; scrollbar-width: none;
    padding: 3px 5px; border-radius: 999px;
    background: rgba(18, 15, 12, 0.66); border: 1px solid rgba(255, 226, 190, 0.18);
    backdrop-filter: blur(10px);
  }
  .breed-bar::-webkit-scrollbar { display: none; }
  .breed-chip {
    flex: 0 0 auto;
    padding: 4px 8px; border-radius: 999px;
    background: transparent; border: 1px solid transparent; outline: none;
    color: var(--muted); font-size: 10.5px; font-weight: 600; cursor: pointer;
    white-space: nowrap; transition: background 0.05s ease, border-color 0.05s ease, color 0.05s ease;
  }
  .breed-chip:hover { color: var(--text); background: rgba(255,255,255,0.08); }
  .breed-chip.active { background: var(--accent-soft); border-color: var(--accent); color: #ffe7c7; }

  .dock {
    pointer-events: auto;
    display: grid; grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 6px; width: min(560px, 100%);
    padding: 6px; border-radius: 18px;
    background: var(--panel); border: 1px solid var(--border);
    backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    box-shadow: 0 10px 28px rgba(0,0,0,0.40);
  }
  .act-btn {
    display: flex; align-items: center; justify-content: center;
    gap: 5px; min-height: 42px; padding: 6px 4px; border-radius: 12px;
    border: 1px solid transparent; background: rgba(255,255,255,0.05);
    color: var(--text); font-size: 12px; font-weight: 600; cursor: pointer;
    transition: all 0.14s ease;
  }
  .act-btn:hover { background: rgba(255,255,255,0.12); }
  .act-btn.active { background: var(--accent-soft); border-color: var(--accent); color: #ffe3be; }

  #loader, #no-webgl {
    position: fixed; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 12px; padding: 24px;
    background: #1c1814; z-index: 50; transition: opacity 0.25s ease; text-align: center;
  }
  #loader.hide, #no-webgl.hide { opacity: 0; pointer-events: none; display: none; }
  .bar-track { width: 220px; height: 6px; border-radius: 999px; background: rgba(255,255,255,0.12); overflow: hidden; }
  .bar-fill { width: 12%; height: 100%; border-radius: 999px; background: var(--accent); transition: width 0.18s ease; }
  #load-msg { font-size: 13px; color: #e2d5c4; }
  .err-card {
    max-width: 420px; padding: 20px 22px; border-radius: 18px;
    background: rgba(32, 26, 22, 0.96); border: 1px solid var(--border);
    line-height: 1.5; font-size: 13px; color: #e9dccb;
  }
  .err-card h2 { margin: 0 0 8px 0; font-size: 16px; color: #ffcf96; }
  .err-detail { margin-top: 8px; font-size: 11px; color: #b79f87; word-break: break-word; }
</style>
</head>
<body>
<canvas id="stage"></canvas>

<div class="top-bar">
  <div class="hud-left">
    <div class="pill-row">
      <div class="pill"><span class="dot"></span><span id="breed-title">布偶 Ragdoll</span></div>
      <div class="pill" id="build-pill" style="font-size:11px;color:#ffdcb4;">Large Regal · Plush Glide</div>
    </div>
    <div class="stats-card">
      <div class="stat">Fed <span class="meter m-fed"><i id="bar-fed" style="width:74%"></i></span></div>
      <div class="stat">Water <span class="meter m-water"><i id="bar-water" style="width:86%"></i></span></div>
      <div class="stat">Trust <span class="meter m-trust"><i id="bar-trust" style="width:48%"></i></span></div>
      <span id="mood-badge">Looking Around</span>
    </div>
  </div>
  <div class="pill-row">
    <button class="pill" id="btn-cam">🎥 Free 360°</button>
    <button class="pill" id="btn-time">☀️ Studio Day</button>
    <button class="pill" id="btn-sound">🔇 Sound</button>
  </div>
</div>

<div id="toast"></div>
<div class="hint-pill">Drag to spin 360° unobstructed · Click floor to call cat · Click cat to pet</div>

<div class="dock-wrap">
  <div class="breed-bar" id="breed-bar"></div>
  <div class="dock">
    <button class="act-btn" id="btn-turn"><span>🔄 Turn</span></button>
    <button class="act-btn" id="btn-feed"><span>🍖 Feed</span></button>
    <button class="act-btn" id="btn-water"><span>💧 Water</span></button>
    <button class="act-btn" id="btn-pet"><span>❤️ Pet</span></button>
    <button class="act-btn" id="btn-toy"><span>🧶 Toy</span></button>
    <button class="act-btn" id="btn-pose"><span>🐾 Idle</span></button>
  </div>
</div>

<div id="loader">
  <div style="font-size:16px;font-weight:700;color:#ffe6c7;">Sunbeam Cats 3D Studio</div>
  <div class="bar-track"><div class="bar-fill" id="bar-fill"></div></div>
  <div id="load-msg">Loading high-detail 3D cat studio...</div>
</div>

<div id="no-webgl" class="hide">
  <div class="err-card">
    <h2>3D Graphics Required</h2>
    <div>This preview viewer has WebGL 3D disabled. Open on desktop PC or run the standalone Windows 3D app — no 2D downgrade is used.</div>
    <div class="err-detail" id="err-detail"></div>
  </div>
</div>

<script>__THREE_KIT_JS__</script>
<script>__AUDIO_JS__</script>
<script>
(() => {
  "use strict";
  const T0 = performance.now();
  const barFill = document.getElementById("bar-fill");
  const loadMsg = document.getElementById("load-msg");
  let bootDone = false;

  function setProgress(pct, msg) {
    barFill.style.width = pct + "%";
    loadMsg.textContent = msg;
  }

  function show3dUnavailable(reason) {
    bootDone = true;
    clearTimeout(watchdog);
    document.getElementById("loader").classList.add("hide");
    document.getElementById("err-detail").textContent = String(reason || "WebGL unavailable");
    document.getElementById("no-webgl").classList.remove("hide");
    window.__CAT_3D_DEBUG = { ready: false, error: String(reason) };
  }

  window.addEventListener("error", (e) => { if (!bootDone) show3dUnavailable(e.message || "Script error"); });
  window.addEventListener("unhandledrejection", (e) => { if (!bootDone) show3dUnavailable((e.reason && e.reason.message) || String(e.reason)); });
  const watchdog = setTimeout(() => { if (!bootDone) show3dUnavailable("Timed out at: " + loadMsg.textContent); }, 18000);

  if (!window.THREE_KIT) { show3dUnavailable("Offline 3D engine bundle missing"); return; }
  const { THREE, GLTFLoader, OrbitControls, RoomEnvironment } = window.THREE_KIT;

  const BREEDS = __BREEDS_JSON__;
  const CAT_META = __CAT_META_JSON__;
  const COATS_B64 = __COATS_JSON__;
  const IRISES_B64 = __IRISES_JSON__;
  const NORM_B64 = "__NORM_B64__";
  const FUR_B64 = "__FUR_B64__";
  const FUR_CARD_B64 = "__FUR_CARD_B64__";
  const CAT_GLB_GZ_B64 = "__CAT_GLB_GZ_B64__";
  const WASM_GZ_B64 = "__WASM_GZ_B64__";

  function b64ToBytes(b64) {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  async function gunzipB64(b64) {
    if (typeof DecompressionStream === "undefined") throw new Error("Browser lacks DecompressionStream(gzip)");
    const ds = new DecompressionStream("gzip");
    const stream = new Blob([b64ToBytes(b64)]).stream().pipeThrough(ds);
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }

  function loadImgTexture(b64, mime = "image/jpeg", isColor = true, flipY = false, repeat = false) {
    return new Promise((resolve, reject) => {
      const done = (src) => {
        const tex = new THREE.Texture(src);
        if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
        tex.flipY = flipY;
        if (repeat) { tex.wrapS = tex.wrapT = THREE.RepeatWrapping; }
        tex.needsUpdate = true;
        resolve(tex);
      };
      if (typeof createImageBitmap === "function") {
        const blob = new Blob([b64ToBytes(b64)], { type: mime });
        createImageBitmap(blob).then(done).catch(() => {
          const img = new Image();
          img.onload = () => done(img);
          img.onerror = () => reject(new Error("Texture decode failed"));
          img.src = `data:${mime};base64,${b64}`;
        });
      } else {
        const img = new Image();
        img.onload = () => done(img);
        img.onerror = () => reject(new Error("Texture decode failed"));
        img.src = `data:${mime};base64,${b64}`;
      }
    });
  }

  function makeDataTex(w, h, fn, srgb = true, repeat = false) {
    const data = new Uint8Array(w * h * 4);
    fn(data, w, h);
    const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat);
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.magFilter = THREE.LinearFilter;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.generateMipmaps = true;
    t.needsUpdate = true;
    return t;
  }

  // Warm satin oak floor (open studio stage — ZERO walls or blocking furniture!)
  function makeOakTexture() {
    const t = makeDataTex(256, 256, (d, w, h) => {
      const planks = 6, ph = h / planks;
      for (let y = 0; y < h; y++) {
        const pi = Math.min(planks - 1, Math.floor(y / ph));
        const ly = y - pi * ph;
        const tone = 0.94 + Math.sin(pi * 2.1) * 0.05;
        const sx = ((pi * 97 + 40) % 220) + 18;
        for (let x = 0; x < w; x++) {
          const grain = Math.sin((ly * 1.45) + Math.sin(x * 0.048 + pi * 1.8) * 2.4) * 0.045;
          const seam = (ly < 1.5 || Math.abs(x - sx) < 1.2) ? 0.72 : 1.0;
          const f = (tone + grain) * seam;
          const idx = (y * w + x) * 4;
          d[idx]     = Math.min(255, Math.max(0, Math.round(186 * f)));
          d[idx + 1] = Math.min(255, Math.max(0, Math.round(146 * f)));
          d[idx + 2] = Math.min(255, Math.max(0, Math.round(106 * f)));
          d[idx + 3] = 255;
        }
      }
    }, true, true);
    t.repeat.set(9, 9);
    return t;
  }

  function makeStudioMatTexture() {
    return makeDataTex(256, 256, (d, w, h) => {
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const nx = (x - w * 0.5) / (w * 0.5), ny = (y - h * 0.5) / (h * 0.5);
          const r = Math.hypot(nx, ny);
          const weave = (((x % 3 === 0) ? -7 : 5) + ((y % 3 === 0) ? -6 : 4));
          const edge = r > 0.86 ? (1.0 - Math.min(1.0, (r - 0.86) / 0.14) * 0.16) : 1.0;
          const idx = (y * w + x) * 4;
          d[idx]     = Math.min(255, Math.max(0, Math.round((220 + weave) * edge)));
          d[idx + 1] = Math.min(255, Math.max(0, Math.round((208 + weave) * edge)));
          d[idx + 2] = Math.min(255, Math.max(0, Math.round((190 + weave) * edge)));
          d[idx + 3] = 255;
        }
      }
    }, true, false);
  }

  function makeEyelidTexture(hexColor) {
    const col = new THREE.Color(hexColor);
    const cr = Math.round(col.r * 255), cg = Math.round(col.g * 255), cb = Math.round(col.b * 255);
    return makeDataTex(32, 32, (d, w, h) => {
      for (let y = 0; y < h; y++) {
        const v = y / (h - 1);
        const f = Math.min(1.0, v / 0.18);
        const r = Math.round(18 * (1 - f) + cr * f);
        const g = Math.round(12 * (1 - f) + cg * f);
        const b = Math.round(8 * (1 - f) + cb * f);
        for (let x = 0; x < w; x++) {
          const idx = (y * w + x) * 4;
          d[idx] = r; d[idx + 1] = g; d[idx + 2] = b; d[idx + 3] = 255;
        }
      }
    }, true, false);
  }

  function makeContactShadowTex() {
    return makeDataTex(64, 64, (d, w, h) => {
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const r = Math.hypot((x - 31.5) / 30.0, (y - 31.5) / 30.0);
          const a = Math.max(0.0, 1.0 - r);
          const idx = (y * w + x) * 4;
          d[idx] = 28; d[idx + 1] = 20; d[idx + 2] = 14;
          d[idx + 3] = Math.round(a * a * 0.36 * 255);
        }
      }
    }, false, false);
  }

  function makeSunbeamTex() {
    return makeDataTex(128, 128, (d, w, h) => {
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const r = Math.hypot((x - 63.5) / 62.0, (y - 63.5) / 62.0);
          const a = Math.max(0.0, 1.0 - r);
          const idx = (y * w + x) * 4;
          d[idx] = 255; d[idx + 1] = 236; d[idx + 2] = 196;
          d[idx + 3] = Math.round(a * a * 0.28 * 255);
        }
      }
    }, true, false);
  }

  var toastTimer = 0;
  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2400);
  }

  let renderer, isSoftwareGl = false;
  const canvas = document.getElementById("stage");
  try {
    setProgress(12, "Starting WebGL2 3D renderer...");
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    const gl = renderer.getContext();
    const dbgExt = gl && gl.getExtension("WEBGL_debug_renderer_info");
    const gpuName = dbgExt ? String(gl.getParameter(dbgExt.UNMASKED_RENDERER_WEBGL) || "") : "";
    isSoftwareGl = /swiftshader|llvmpipe|software/i.test(gpuName);
    renderer.setPixelRatio(isSoftwareGl ? 1 : Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.94;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); show3dUnavailable("WebGL context lost"); });
  } catch (err) {
    show3dUnavailable("WebGL unavailable: " + (err && err.message ? err.message : err));
    return;
  }

  // Wide-open unobstructed photographic studio stage (ZERO walls or blocking furniture!)
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#cec2b2");
  scene.fog = new THREE.Fog("#cec2b2", 3.6, 8.8);

  if (RoomEnvironment && THREE.PMREMGenerator) {
    const pmrem = new THREE.PMREMGenerator(renderer);
    const envScene = new RoomEnvironment();
    // Add two crisp bright photographic studio softbox windows for lifelike wet cornea catchlights!
    const winMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(7.5, 7.2, 6.6) });
    const win1 = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 2.4), winMat);
    win1.position.set(3.2, 3.8, 4.6); win1.lookAt(0, 0.35, 0);
    envScene.add(win1);
    const win2 = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 1.8), new THREE.MeshBasicMaterial({ color: new THREE.Color(4.2, 4.5, 5.2) }));
    win2.position.set(-4.0, 2.8, 3.8); win2.lookAt(0, 0.35, 0);
    envScene.add(win2);
    scene.environment = pmrem.fromScene(envScene, 0.025).texture;
    if ("environmentIntensity" in scene) scene.environmentIntensity = 0.56;
    pmrem.dispose();
  }

  const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.03, 24);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 0.24;
  controls.maxDistance = 3.2;
  controls.maxPolarAngle = Math.PI * 0.492;
  controls.minPolarAngle = 0.12;
  controls.enablePan = false;

  // Clean Photographic 3-Point Studio Lighting Rig (sculpts fur depth, cheek tufts, & eye catchlights!)
  const hemi = new THREE.HemisphereLight("#eef4ff", "#9a7d60", 0.62);
  scene.add(hemi);

  const sunLight = new THREE.DirectionalLight("#fff3df", 1.85);
  sunLight.position.set(1.65, 2.55, 1.55);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(isSoftwareGl ? 512 : 2048, isSoftwareGl ? 512 : 2048);
  sunLight.shadow.camera.near = 0.4;
  sunLight.shadow.camera.far = 9.0;
  sunLight.shadow.camera.left = -2.2;
  sunLight.shadow.camera.right = 2.2;
  sunLight.shadow.camera.top = 2.2;
  sunLight.shadow.camera.bottom = -2.2;
  sunLight.shadow.bias = -0.0004;
  sunLight.shadow.normalBias = 0.010;
  scene.add(sunLight);

  const rimLight = new THREE.DirectionalLight("#ffdeb4", 0.92);
  rimLight.position.set(-1.45, 1.25, -1.50);
  scene.add(rimLight);

  const faceFill = new THREE.DirectionalLight("#fff8f0", 0.36);
  faceFill.position.set(0.35, 0.65, 1.85);
  scene.add(faceFill);

  // Open Satin Oak Studio Floor (radius 7m, fades cleanly into studio horizon fog!)
  const oakTex = makeOakTexture();
  const matTex = makeStudioMatTexture();
  const floorGeo = new THREE.CircleGeometry(7.2, 72);
  const floorMat = new THREE.MeshStandardMaterial({ map: oakTex, roughness: 0.42, metalness: 0.02, envMapIntensity: 0.42 });
  const floorMesh = new THREE.Mesh(floorGeo, floorMat);
  floorMesh.rotation.x = -Math.PI / 2;
  floorMesh.position.y = 0.0;
  floorMesh.receiveShadow = true;
  scene.add(floorMesh);

  // Subtle flat woven linen mat at center (8 mm thin, never blocks low angles!)
  const studioMat = new THREE.Mesh(
    new THREE.CylinderGeometry(0.92, 0.94, 0.006, 64),
    new THREE.MeshStandardMaterial({ map: matTex, roughness: 0.95, metalness: 0.0, envMapIntensity: 0.14 })
  );
  studioMat.position.set(0, 0.003, 0);
  studioMat.receiveShadow = true;
  scene.add(studioMat);

  const sunbeamMat = new THREE.MeshBasicMaterial({ map: makeSunbeamTex(), transparent: true, opacity: 0.34, depthWrite: false, blending: THREE.AdditiveBlending });
  const sunbeam = new THREE.Mesh(new THREE.PlaneGeometry(1.75, 1.50), sunbeamMat);
  sunbeam.rotation.x = -Math.PI / 2;
  sunbeam.position.set(0.08, 0.007, 0.04);
  scene.add(sunbeam);

  // Subtle golden floor-click marker ring (shows where you called the cat!)
  const clickRing = new THREE.Mesh(
    new THREE.RingGeometry(0.045, 0.068, 36),
    new THREE.MeshBasicMaterial({ color: "#f6ba68", transparent: true, opacity: 0.0, side: THREE.DoubleSide, depthWrite: false })
  );
  clickRing.rotation.x = -Math.PI / 2;
  clickRing.position.y = 0.009;
  scene.add(clickRing);
  let clickRingLife = 0;

  // On-demand ceramic bowl (hidden unless Feed/Water is active — NEVER blocks 360° orbit!)
  const bowlGroup = new THREE.Group();
  const bowlOuterMat = new THREE.MeshPhysicalMaterial({ color: "#f4eee5", roughness: 0.16, clearcoat: 0.92, clearcoatRoughness: 0.08, envMapIntensity: 0.95 });
  const bowlRim = new THREE.Mesh(new THREE.CylinderGeometry(0.088, 0.072, 0.044, 32, 1, true), bowlOuterMat);
  bowlRim.position.y = 0.022; bowlRim.castShadow = true; bowlRim.receiveShadow = true;
  bowlGroup.add(bowlRim);
  const bowlBottom = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.072, 0.008, 28), bowlOuterMat);
  bowlBottom.position.y = 0.004; bowlBottom.receiveShadow = true;
  bowlGroup.add(bowlBottom);
  const bowlTor = new THREE.Mesh(new THREE.TorusGeometry(0.086, 0.005, 10, 32), bowlOuterMat);
  bowlTor.rotation.x = Math.PI / 2; bowlTor.position.y = 0.044;
  bowlGroup.add(bowlTor);
  const foodMound = new THREE.Mesh(
    new THREE.SphereGeometry(0.064, 22, 12, 0, Math.PI * 2, 0, Math.PI * 0.50),
    new THREE.MeshStandardMaterial({ color: "#b6603c", roughness: 0.68 })
  );
  foodMound.position.y = 0.014; foodMound.scale.set(1.0, 0.34, 1.0);
  bowlGroup.add(foodMound);
  const waterDisc = new THREE.Mesh(
    new THREE.CylinderGeometry(0.078, 0.076, 0.004, 28),
    new THREE.MeshPhysicalMaterial({ color: "#7cccf0", roughness: 0.04, transparent: true, opacity: 0.85, clearcoat: 1.0, envMapIntensity: 1.8 })
  );
  waterDisc.position.y = 0.036;
  bowlGroup.add(waterDisc);
  bowlGroup.visible = false;
  scene.add(bowlGroup);

  // Plush Bouncing Yarn Ball Toy (hidden until toggled)
  const toyGroup = new THREE.Group();
  const yarnBall = new THREE.Mesh(new THREE.SphereGeometry(0.046, 22, 16), new THREE.MeshStandardMaterial({ map: matTex, color: "#e56d50", roughness: 0.92 }));
  yarnBall.castShadow = true; yarnBall.receiveShadow = true;
  toyGroup.add(yarnBall);
  const toyBell = new THREE.Mesh(new THREE.SphereGeometry(0.014, 12, 10), new THREE.MeshStandardMaterial({ color: "#f6c963", roughness: 0.22, metalness: 0.82 }));
  toyBell.position.set(0.040, 0.018, 0);
  toyGroup.add(toyBell);
  toyGroup.visible = false;
  scene.add(toyGroup);

  // Subtle golden pet sparkles
  const sparks = [];
  const sparkGeo = new THREE.SphereGeometry(0.005, 8, 8);
  const sparkMatBase = new THREE.MeshBasicMaterial({ color: "#ffd896", transparent: true, opacity: 0.9 });
  function spawnPetSpark(pt) {
    for (let i = 0; i < 5; i++) {
      const m = new THREE.Mesh(sparkGeo, sparkMatBase.clone());
      m.position.copy(pt).add(new THREE.Vector3((Math.random() - 0.5) * 0.06, 0.02 + Math.random() * 0.04, (Math.random() - 0.5) * 0.06));
      m.userData = { vy: 0.09 + Math.random() * 0.07, life: 0.85 };
      scene.add(m);
      sparks.push(m);
    }
  }

  const TIMES = [
    { label: "☀️ Studio Day",  hour: 10.5, bg: "#cfc3b3", sun: "#fff2dc", si: 1.82, sunPos: [1.65, 2.55, 1.55], hemiI: 0.58, faceI: 0.34, envI: 0.52, sunBeamOp: 0.30, exp: 0.92 },
    { label: "🌇 Golden Hour", hour: 17.5, bg: "#9c7c64", sun: "#ffa95e", si: 2.15, sunPos: [2.45, 1.42, 1.25], hemiI: 0.42, faceI: 0.24, envI: 0.38, sunBeamOp: 0.42, exp: 0.90 },
    { label: "🌙 Soft Studio", hour: 21.5, bg: "#272c3a", sun: "#b2c8ee", si: 1.15, sunPos: [1.25, 2.35, 1.65], hemiI: 0.36, faceI: 0.28, envI: 0.34, sunBeamOp: 0.00, exp: 0.96 },
  ];
  let timeIdx = 0;
  function applyLighting() {
    const t = TIMES[timeIdx];
    scene.background.set(t.bg);
    scene.fog.color.set(t.bg);
    if ("environmentIntensity" in scene) scene.environmentIntensity = t.envI;
    sunLight.color.set(t.sun);
    sunLight.intensity = t.si;
    sunLight.position.set(...t.sunPos);
    hemi.intensity = t.hemiI;
    faceFill.intensity = t.faceI;
    sunbeamMat.opacity = t.sunBeamOp;
    renderer.toneMappingExposure = t.exp;
    document.getElementById("btn-time").textContent = t.label;
  }
  applyLighting();

  // Cat root hierarchy: catGroup (position & facing yaw on ground) -> catScaleRoot (per-breed skeleton proportions!) -> glTF scene
  const catGroup = new THREE.Group();
  catGroup.position.set(0.0, 0.006, 0.0);
  catGroup.rotation.y = 0.0;
  scene.add(catGroup);

  const catScaleRoot = new THREE.Group();
  catGroup.add(catScaleRoot);

  const contactShadow = new THREE.Mesh(
    new THREE.PlaneGeometry(0.46, 0.58),
    new THREE.MeshBasicMaterial({ map: makeContactShadowTex(), transparent: true, depthWrite: false })
  );
  contactShadow.rotation.x = -Math.PI / 2;
  contactShadow.position.y = 0.002;
  catGroup.add(contactShadow);

  const CAM_MODES = ["🎥 Free 360°", "🎥 Head Macro", "🎥 Side Profile"];
  let camMode = 0;
  let camTween = null;

  function computeCamGoal(mode) {
    const p = catGroup.position;
    const yaw = catGroup.rotation.y;
    const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
    const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    if (mode === 0) {
      const tgt = new THREE.Vector3(p.x, p.y + 0.22, p.z);
      const pos = tgt.clone().addScaledVector(fwd, 0.84).addScaledVector(right, 0.58).add(new THREE.Vector3(0, 0.22, 0));
      return { pos, tgt };
    }
    if (mode === 1) {
      // Razor-close straight-on / gentle 3/4 Head Macro portrait (shows fur cards, eye rims, nostrils, whiskers!)
      const headWorld = bones.Head ? bones.Head.getWorldPosition(new THREE.Vector3()) : p.clone().add(new THREE.Vector3(0, 0.35, 0.22));
      const tgt = headWorld.clone().addScaledVector(fwd, 0.035).add(new THREE.Vector3(0, -0.005, 0));
      const pos = tgt.clone().addScaledVector(fwd, 0.38).addScaledVector(right, 0.07).add(new THREE.Vector3(0, 0.02, 0));
      return { pos, tgt };
    }
    // Mode 2: Side Profile (shows full breed silhouette, muzzle length, leg proportions & grounded walk stride!)
    const tgt = new THREE.Vector3(p.x, p.y + 0.22, p.z);
    const pos = tgt.clone().addScaledVector(right, 1.04).addScaledVector(fwd, 0.14).add(new THREE.Vector3(0, 0.10, 0));
    return { pos, tgt };
  }

  function applyCam(mode, instant = false) {
    camMode = mode % CAM_MODES.length;
    document.getElementById("btn-cam").textContent = CAM_MODES[camMode];
    const g = computeCamGoal(camMode);
    if (instant) {
      camera.position.copy(g.pos);
      controls.target.copy(g.tgt);
      controls.update();
      camTween = null;
    } else {
      camTween = { t: 0, dur: 0.45, p0: camera.position.clone(), t0: controls.target.clone(), p1: g.pos, t1: g.tgt };
    }
  }
  applyCam(0, true);

  // CSP-safe simulation bridge
  let wasm = null, snap = null, audio = null, brainMode = "rust-wasm";
  const dec = new TextDecoder("utf-8");
  function splitMs(ms) { return [ms >>> 0, Math.floor(ms / 4294967296) >>> 0]; }
  function createCspSafeCatBrain() {
    const st = {
      hunger: 0.26, thirst: 0.14, trust: 0.48, energy: 0.82,
      food_fill: 0.80, water_fill: 0.88, hour: 10.5,
      posture: "stand", action: "looking_around",
      petting: false, purr_intensity: 0.0, breath_phase: 0.0,
      vocal_seq: 0, vocal_event: "None", foley_seq: 0, foley_event: "None",
    };
    return {
      isJsMirror: true,
      cat_init() {}, cat_set_breed() {}, cat_set_clock_hour(h) { st.hour = h; },
      cat_serve_food() { st.food_fill = 1.0; st.hunger = Math.max(0.05, st.hunger - 0.35); st.action = "eating"; st.foley_seq += 1; st.foley_event = "KibbleCrunch"; },
      cat_refresh_water() { st.water_fill = 1.0; st.thirst = Math.max(0.04, st.thirst - 0.35); st.action = "drinking"; st.foley_seq += 1; st.foley_event = "WaterLap"; },
      cat_slow_blink() { st.trust = Math.min(1.0, st.trust + 0.06); },
      cat_brush_stroke() { st.trust = Math.min(1.0, st.trust + 0.08); st.purr_intensity = 0.85; st.action = "purring"; st.vocal_seq += 1; st.vocal_event = "Trill"; },
      cat_set_toy(active) { st.action = active ? "chasing_toy" : "looking_around"; },
      cat_set_pointer(_x, _y, _sp, pet) { st.petting = !!pet; if (st.petting) { st.purr_intensity = 0.88; st.action = "purring"; } },
      cat_tick(dt) {
        st.hunger = Math.min(1.0, st.hunger + dt * 0.0018);
        st.thirst = Math.min(1.0, st.thirst + dt * 0.0014);
        st.breath_phase = (st.breath_phase + dt * 0.35) % 1.0;
        if (st.petting) { st.purr_intensity = Math.min(1.0, st.purr_intensity + dt * 0.6); st.trust = Math.min(1.0, st.trust + dt * 0.012); }
        else { st.purr_intensity = Math.max(0.0, st.purr_intensity - dt * 0.25); }
      },
      getSnapshot() {
        return {
          drives: { hunger: st.hunger, thirst: st.thirst, trust: st.trust, energy: st.energy },
          room: { food_fill: st.food_fill, water_fill: st.water_fill },
          cat: { posture: st.posture, action: st.action },
          audio: {
            purr_intensity: st.purr_intensity, solicitation_weight: st.hunger * 0.4,
            breathing_phase: st.breath_phase, vocal_seq: st.vocal_seq,
            vocal_event: st.vocal_event, foley_seq: st.foley_seq, foley_event: st.foley_event,
          },
        };
      },
    };
  }
  function readSnap() {
    if (!wasm) return null;
    if (wasm.isJsMirror) return wasm.getSnapshot();
    const p = wasm.cat_snapshot_ptr(), l = wasm.cat_snapshot_len();
    if (!p || !l) return null;
    try { return JSON.parse(dec.decode(new Uint8Array(wasm.memory.buffer, p, l))); } catch { return null; }
  }

  let bodyMesh = null, furCardsMesh = null, irisLMesh = null, irisRMesh = null;
  let lidMeshes = [], shellMeshes = [], shellUniforms = [], morphedMeshes = [];
  let furCardUniforms = null;
  let bones = {};
  let mixer = null, actions = {}, currentAnim = "Idle_LookAround";
  const coatCache = {}, irisCache = {}, lidTexCache = {};
  let currentBreedIdx = 0;

  // Live smooth breed morph + bone proportion interpolation!
  const curMorphs = [0, 0, 1, 0], tgtMorphs = [0, 0, 1, 0];
  const curScale = new THREE.Vector3(1.06, 1.06, 1.06), tgtScale = new THREE.Vector3(1.06, 1.06, 1.06);
  let curHeadScale = 1.02, tgtHeadScale = 1.02;
  let curTailScale = 1.12, tgtTailScale = 1.12;
  const curCardZones = new THREE.Vector3(1.05, 1.04, 1.18), tgtCardZones = new THREE.Vector3(1.05, 1.04, 1.18);

  // Grounded 360° exploration & turn-around state!
  let targetPos = catGroup.position.clone();
  let pendingArrivalMode = null; // null | "eat" | "drink"
  let arrivalFaceTarget = null;
  let eatDrinkTimer = 0;
  let currentSpeed = 0.0;
  let purrTimer = 0;
  let pettingActive = false;
  let manualPoseTimer = 0;
  let toyActive = false;
  let toyAngle = 0;
  let wanderCountdown = 7.5;

  // Procedural live gaze & natural involuntary blinking!
  let mouseNdcX = 0, mouseNdcY = 0;
  let gazeYaw = 0, gazePitch = 0;
  let blinkCountdown = 3.2, blinkPhase = 0, slowBlinkDur = 0.22;

  function activeWalkClipName() {
    return BREEDS[currentBreedIdx].walk || "Walk_Plush";
  }
  function activeNaturalWalkSpeed() {
    const wn = activeWalkClipName();
    const base = (CAT_META.walks && CAT_META.walks[wn] && CAT_META.walks[wn].natural_speed_mps) || 0.16;
    // Match forward body Z scale so stride speed stays 1:1 foot-locked across every breed's bone lengths!
    return base * curScale.z;
  }

  function playAnim(name, fade = 0.24) {
    if (!actions[name] || currentAnim === name) return;
    const next = actions[name], prev = actions[currentAnim];
    next.reset().setEffectiveTimeScale(1).setEffectiveWeight(1).play();
    if (prev) prev.crossFadeTo(next, fade, true);
    currentAnim = name;
  }

  function stopPetting() {
    if (pettingActive && wasm) { wasm.cat_set_pointer(0.5, 0.5, 0.0, 0, 0); pettingActive = false; }
    purrTimer = 0;
  }
  function unlockAudio() { if (audio) audio.unlock(); }

  function pick360ExplorePoint(forceBehind = false) {
    const yaw = catGroup.rotation.y;
    // Pick a fresh destination in open 360° studio; when forceBehind=true, pick 130°..230° behind cat!
    const deltaAngle = forceBehind
      ? (Math.random() < 0.5 ? 1 : -1) * (Math.PI * 0.72 + Math.random() * Math.PI * 0.35)
      : (Math.random() < 0.5 ? 1 : -1) * (Math.PI * 0.45 + Math.random() * Math.PI * 0.65);
    const goAngle = yaw + deltaAngle;
    const dist = 0.58 + Math.random() * 0.55;
    let nx = catGroup.position.x + Math.sin(goAngle) * dist;
    let nz = catGroup.position.z + Math.cos(goAngle) * dist;
    // Keep neatly inside open sunlit studio circle (radius <= 1.25 m)
    const r = Math.hypot(nx, nz);
    if (r > 1.22) { nx *= 1.05 / r; nz *= 1.05 / r; }
    // Ensure meaningful travel distance (> 0.42 m) so you see the full turn + distinct breed gait!
    if (Math.hypot(nx - catGroup.position.x, nz - catGroup.position.z) < 0.42) {
      nx = -catGroup.position.x * 0.85 + (Math.random() - 0.5) * 0.55;
      nz = -catGroup.position.z * 0.85 + (Math.random() - 0.5) * 0.55;
    }
    return new THREE.Vector3(nx, 0.006, nz);
  }

  function showFloorRipple(pt) {
    clickRing.position.set(pt.x, 0.009, pt.z);
    clickRing.scale.setScalar(0.5);
    clickRing.material.opacity = 0.92;
    clickRingLife = 1.0;
  }

  function doTurnAndWalk() {
    unlockAudio(); stopPetting(); manualPoseTimer = 0; pendingArrivalMode = null; eatDrinkTimer = 0;
    bowlGroup.visible = false;
    toyActive = false; toyGroup.visible = false;
    document.getElementById("btn-toy").classList.remove("active");
    const pt = pick360ExplorePoint(true);
    targetPos.copy(pt);
    showFloorRipple(pt);
    wanderCountdown = 10.0;
    if (camMode === 1) applyCam(0); // Pull back from macro so you see the full turn-around & breed gait!
    showToast(BREEDS[currentBreedIdx].label + " turns around (" + BREEDS[currentBreedIdx].build + ")");
  }

  function placeBowlFor(mode) {
    // Place ceramic bowl 0.58 m to the side-front of current cat position so cat turns & walks over cleanly!
    const sideAng = catGroup.rotation.y + (mode === "eat" ? 1.15 : -1.15);
    let bx = catGroup.position.x + Math.sin(sideAng) * 0.62;
    let bz = catGroup.position.z + Math.cos(sideAng) * 0.62;
    const r = Math.hypot(bx, bz);
    if (r > 1.10) { bx *= 0.95 / r; bz *= 0.95 / r; }
    bowlGroup.position.set(bx, 0.006, bz);
    foodMound.visible = (mode === "eat");
    waterDisc.visible = (mode === "drink");
    bowlGroup.visible = true;
    // Standoff 0.23 m from bowl center along direction from bowl to cat!
    const toCat = new THREE.Vector3(catGroup.position.x - bx, 0, catGroup.position.z - bz);
    if (toCat.lengthSq() < 0.01) toCat.set(0, 0, 1);
    toCat.normalize();
    targetPos.set(bx + toCat.x * 0.23, 0.006, bz + toCat.z * 0.23);
    arrivalFaceTarget = bowlGroup.position.clone();
  }

  function doFeed() {
    unlockAudio(); stopPetting(); manualPoseTimer = 0; eatDrinkTimer = 0;
    toyActive = false; toyGroup.visible = false;
    document.getElementById("btn-toy").classList.remove("active");
    if (wasm) { wasm.cat_set_toy(0, 0.5, 0.5, 0.0); wasm.cat_serve_food(1); }
    placeBowlFor("eat");
    pendingArrivalMode = "eat";
    showToast("Served fresh wet salmon — turning toward food bowl");
  }

  function doWater() {
    unlockAudio(); stopPetting(); manualPoseTimer = 0; eatDrinkTimer = 0;
    toyActive = false; toyGroup.visible = false;
    document.getElementById("btn-toy").classList.remove("active");
    if (wasm) { wasm.cat_set_toy(0, 0.5, 0.5, 0.0); wasm.cat_refresh_water(); }
    placeBowlFor("drink");
    pendingArrivalMode = "drink";
    showToast("Refreshed cool water — turning toward water bowl");
  }

  function doPet(hitPt = null) {
    unlockAudio(); manualPoseTimer = 0; pendingArrivalMode = null; eatDrinkTimer = 0;
    bowlGroup.visible = false;
    targetPos.copy(catGroup.position);
    if (wasm) {
      wasm.cat_brush_stroke(); wasm.cat_slow_blink();
      wasm.cat_set_pointer(0.5, 0.5, 0.25, 1, 1);
      pettingActive = true;
    }
    purrTimer = 3.4;
    playAnim("Happy_Purr", 0.22);
    spawnPetSpark(hitPt || catGroup.position.clone().add(new THREE.Vector3(0, 0.30, 0.08)));
    showToast(BREEDS[currentBreedIdx].label + " leans into your hand and purrs");
  }

  function doToyToggle() {
    unlockAudio(); stopPetting(); manualPoseTimer = 0; pendingArrivalMode = null; eatDrinkTimer = 0;
    bowlGroup.visible = false;
    toyActive = !toyActive;
    toyGroup.visible = toyActive;
    document.getElementById("btn-toy").classList.toggle("active", toyActive);
    if (!toyActive) {
      if (wasm) wasm.cat_set_toy(0, 0.5, 0.5, 0.0);
      targetPos.copy(catGroup.position);
      showToast("Put yarn ball away");
    } else {
      showToast("Rolling yarn ball — watch your cat pivot & chase");
    }
  }

  const POSES = [
    { name: "Idle_LookAround", label: "🐾 Idle" },
    { name: "Sit_Loaf",        label: "🐾 Sit" },
    { name: "Flop_Melt",       label: "🐾 Nap" },
  ];
  let poseIdx = 0;
  function doPoseCycle() {
    stopPetting(); pendingArrivalMode = null; eatDrinkTimer = 0; bowlGroup.visible = false;
    targetPos.copy(catGroup.position);
    manualPoseTimer = 20.0;
    poseIdx = (poseIdx + 1) % POSES.length;
    playAnim(POSES[poseIdx].name, 0.32);
    document.getElementById("btn-pose").querySelector("span").textContent = POSES[poseIdx].label;
  }

  function doTimeCycle() {
    timeIdx = (timeIdx + 1) % TIMES.length;
    if (wasm) wasm.cat_set_clock_hour(TIMES[timeIdx].hour);
    applyLighting();
  }

  function applyBreedShapeImmediate() {
    const b = BREEDS[currentBreedIdx];
    for (let i = 0; i < 4; i++) { curMorphs[i] = tgtMorphs[i] = b.morphs[i]; }
    curScale.set(...b.scale); tgtScale.set(...b.scale);
    curHeadScale = tgtHeadScale = b.headScale;
    curTailScale = tgtTailScale = b.tailScale;
    curCardZones.set(...b.cards); tgtCardZones.set(...b.cards);
    catScaleRoot.scale.copy(curScale);
    for (const m of morphedMeshes) {
      if (m.morphTargetInfluences) {
        for (let i = 0; i < 4; i++) m.morphTargetInfluences[i] = curMorphs[i];
      }
    }
    if (furCardUniforms) furCardUniforms.uCardZones.value.copy(curCardZones);
  }

  async function selectBreed(idx, silent = false, instantShape = false) {
    currentBreedIdx = ((idx % BREEDS.length) + BREEDS.length) % BREEDS.length;
    const b = BREEDS[currentBreedIdx];
    document.getElementById("breed-title").textContent = b.label;
    document.getElementById("build-pill").textContent = b.build;
    document.querySelectorAll(".breed-chip").forEach((el, i) => el.classList.toggle("active", i === currentBreedIdx));
    if (wasm) wasm.cat_set_breed(b.core);

    if (!coatCache[b.id]) coatCache[b.id] = await loadImgTexture(COATS_B64[b.id], "image/jpeg", true, false, false);
    if (!irisCache[b.il]) irisCache[b.il] = await loadImgTexture(IRISES_B64[b.il], "image/jpeg", true, false, false);
    if (!irisCache[b.ir]) irisCache[b.ir] = await loadImgTexture(IRISES_B64[b.ir], "image/jpeg", true, false, false);
    if (!lidTexCache[b.id]) lidTexCache[b.id] = makeEyelidTexture(b.lid);

    const cTex = coatCache[b.id];
    if (bodyMesh) {
      bodyMesh.material.map = cTex;
      if (bodyMesh.material.sheenColor) bodyMesh.material.sheenColor.set(b.sheen);
      bodyMesh.material.needsUpdate = true;
    }
    for (const sm of shellMeshes) { sm.material.map = cTex; sm.material.needsUpdate = true; }
    for (const u of shellUniforms) { u.uFurScale.value = b.fur; }
    if (furCardUniforms) { furCardUniforms.uCoatTex.value = cTex; }
    if (irisLMesh) {
      irisLMesh.material.map = irisCache[b.il];
      irisLMesh.material.emissiveMap = irisCache[b.il];
      irisLMesh.material.needsUpdate = true;
    }
    if (irisRMesh) {
      irisRMesh.material.map = irisCache[b.ir];
      irisRMesh.material.emissiveMap = irisCache[b.ir];
      irisRMesh.material.needsUpdate = true;
    }
    for (const lm of lidMeshes) { lm.material.map = lidTexCache[b.id]; lm.material.needsUpdate = true; }

    // Set target 3D breed morphs, skeleton proportions, fur card fluff zones & walk gait!
    for (let i = 0; i < 4; i++) tgtMorphs[i] = b.morphs[i];
    tgtScale.set(...b.scale);
    tgtHeadScale = b.headScale;
    tgtTailScale = b.tailScale;
    tgtCardZones.set(...b.cards);
    if (instantShape) applyBreedShapeImmediate();

    // If currently walking, immediately crossfade into this breed's unique walk gait!
    if (currentAnim.startsWith("Walk_") && currentAnim !== b.walk) {
      playAnim(b.walk, 0.25);
    }
    if (!silent) showToast(b.label + " — " + b.sub);
  }

  const bar = document.getElementById("breed-bar");
  BREEDS.forEach((b, i) => {
    const btn = document.createElement("button");
    btn.className = "breed-chip" + (i === 0 ? " active" : "");
    btn.textContent = b.label;
    btn.addEventListener("click", () => selectBreed(i));
    bar.appendChild(btn);
  });

  // Pointer gaze tracking + Click cat to pet OR Click open floor to call cat!
  const raycaster = new THREE.Raycaster();
  const pointerNdc = new THREE.Vector2();
  let downPos = null;
  window.addEventListener("pointermove", (e) => {
    mouseNdcX = (e.clientX / Math.max(1, window.innerWidth)) * 2 - 1;
    mouseNdcY = -(e.clientY / Math.max(1, window.innerHeight)) * 2 + 1;
  });
  canvas.addEventListener("pointerdown", (e) => { if (e.button === 0) downPos = { x: e.clientX, y: e.clientY }; });
  canvas.addEventListener("pointerup", (e) => {
    if (!downPos || e.button !== 0) return;
    const travel = Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y);
    downPos = null;
    if (travel > 6) return;
    const rect = canvas.getBoundingClientRect();
    pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointerNdc, camera);
    const catHits = raycaster.intersectObject(catScaleRoot, true);
    if (catHits.length > 0) {
      doPet(catHits[0].point);
      return;
    }
    const floorHits = raycaster.intersectObjects([floorMesh, studioMat], false);
    if (floorHits.length > 0) {
      const pt = floorHits[0].point.clone();
      const r = Math.hypot(pt.x, pt.z);
      if (r > 1.55) { pt.x *= 1.55 / r; pt.z *= 1.55 / r; }
      pt.y = 0.006;
      stopPetting(); manualPoseTimer = 0; pendingArrivalMode = null; eatDrinkTimer = 0;
      bowlGroup.visible = false;
      toyActive = false; toyGroup.visible = false;
      document.getElementById("btn-toy").classList.remove("active");
      targetPos.copy(pt);
      showFloorRipple(pt);
      wanderCountdown = 11.0;
      showToast("Calling " + BREEDS[currentBreedIdx].label + " over");
    }
  });

  document.getElementById("btn-turn").addEventListener("click", doTurnAndWalk);
  document.getElementById("btn-feed").addEventListener("click", doFeed);
  document.getElementById("btn-water").addEventListener("click", doWater);
  document.getElementById("btn-pet").addEventListener("click", () => doPet());
  document.getElementById("btn-toy").addEventListener("click", doToyToggle);
  document.getElementById("btn-pose").addEventListener("click", doPoseCycle);
  document.getElementById("btn-cam").addEventListener("click", () => applyCam(camMode + 1));
  document.getElementById("btn-time").addEventListener("click", doTimeCycle);
  document.getElementById("btn-sound").addEventListener("click", () => {
    if (!audio) { showToast("Audio initializing..."); return; }
    audio.unlock();
    const m = !audio.isMuted();
    audio.setMuted(m);
    document.getElementById("btn-sound").textContent = m ? "🔇 Sound" : "🔊 Purr";
    document.getElementById("btn-sound").classList.toggle("active", !m);
  });

  window.addEventListener("keydown", (e) => {
    if (e.repeat) return;
    const k = e.key.toLowerCase();
    if (k >= "1" && k <= "9") { selectBreed(parseInt(k, 10) - 1); return; }
    if (k === "r") doTurnAndWalk();
    else if (k === "f") doFeed();
    else if (k === "w") doWater();
    else if (k === "p") doPet();
    else if (k === "y") doToyToggle();
    else if (k === "s") doPoseCycle();
    else if (k === "t") doTimeCycle();
    else if (k === "c") applyCam(camMode + 1);
  });

  async function init() {
    try {
      setProgress(24, "Unpacking 34k-head 3D cat, morphs & fur cards...");
      const [catGlbBytes, wasmBytes, normTex, furTex, furCardTex, coat0, iris0] = await Promise.all([
        gunzipB64(CAT_GLB_GZ_B64),
        gunzipB64(WASM_GZ_B64),
        loadImgTexture(NORM_B64, "image/jpeg", false, false, false),
        loadImgTexture(FUR_B64, "image/png", false, false, true),
        loadImgTexture(FUR_CARD_B64, "image/png", false, false, false),
        loadImgTexture(COATS_B64[BREEDS[0].id], "image/jpeg", true, false, false),
        loadImgTexture(IRISES_B64[BREEDS[0].il], "image/jpeg", true, false, false),
      ]);
      coatCache[BREEDS[0].id] = coat0;
      irisCache[BREEDS[0].il] = iris0;
      lidTexCache[BREEDS[0].id] = makeEyelidTexture(BREEDS[0].lid);

      setProgress(54, "Starting simulation engine...");
      try {
        const { instance } = await WebAssembly.instantiate(wasmBytes, {});
        wasm = instance.exports;
        const [lo, hi] = splitMs(Date.now());
        wasm.cat_init(BREEDS[0].core, lo, hi, -new Date().getTimezoneOffset(), 4242);
        wasm.cat_set_clock_hour(TIMES[0].hour);
        brainMode = "rust-wasm";
      } catch (_cspErr) {
        wasm = createCspSafeCatBrain();
        wasm.cat_set_clock_hour(TIMES[0].hour);
        brainMode = "csp-js";
      }
      if (window.CatAudio) { audio = new window.CatAudio(); audio.setMuted(true); }

      setProgress(74, "Building 36-bone rig, 4 breed morphs & 3D fur cards...");
      const loader = new GLTFLoader();
      const catGltf = await new Promise((res, rej) => loader.parse(catGlbBytes.buffer, "", res, rej));
      const root = catGltf.scene;
      catScaleRoot.add(root);

      root.traverse((obj) => {
        if (obj.isBone) bones[obj.name] = obj;
        if (!obj.isMesh) return;
        obj.frustumCulled = false;
        if (obj.morphTargetInfluences && obj.morphTargetInfluences.length >= 4) {
          morphedMeshes.push(obj);
        }
        const n = obj.name;
        if (n === "Cat_Body" || n.toLowerCase() === "cat") {
          bodyMesh = obj;
          obj.castShadow = true;
          obj.receiveShadow = true;
          obj.material = new THREE.MeshPhysicalMaterial({
            map: coat0,
            normalMap: normTex,
            normalScale: new THREE.Vector2(0.08, 0.08),
            roughness: 0.90,
            metalness: 0.0,
            envMapIntensity: 0.28,
            sheen: 0.54,
            sheenRoughness: 0.76,
            sheenColor: new THREE.Color(BREEDS[0].sheen),
          });
        } else if (n === "Cat_FurCards") {
          furCardsMesh = obj;
          obj.castShadow = false;
          obj.receiveShadow = true;
          obj.renderOrder = 3;
          const coatUvKey = obj.geometry.attributes.uv1 ? "uv1" : (obj.geometry.attributes.uv2 ? "uv2" : "uv");
          const zoneKey = Object.keys(obj.geometry.attributes).find((k) => k.toLowerCase().includes("cardzone")) || null;
          const uCoatTex = { value: coat0 };
          const uCardZones = { value: curCardZones.clone() };
          furCardUniforms = { uCoatTex, uCardZones };
          const fcMat = new THREE.MeshLambertMaterial({
            map: furCardTex,
            transparent: true,
            depthWrite: false,
            side: THREE.DoubleSide,
          });
          fcMat.onBeforeCompile = (shader) => {
            shader.uniforms.uCoatTex = uCoatTex;
            shader.uniforms.uCardZones = uCardZones;
            const needCoatUvDecl = coatUvKey !== "uv" && !shader.vertexShader.includes(`attribute vec2 ${coatUvKey}`);
            shader.vertexShader =
              (needCoatUvDecl ? `attribute vec2 ${coatUvKey};\n` : "")
              + (zoneKey ? `attribute vec3 ${zoneKey};\n` : "")
              + `varying vec2 vCardUv; varying vec2 vCoatUv; varying vec3 vCardZone;\n`
              + shader.vertexShader;
            shader.vertexShader = shader.vertexShader.replace(
              "#include <begin_vertex>",
              `#include <begin_vertex>
               vCardUv = uv;
               vCoatUv = ${coatUvKey};
               vCardZone = ${zoneKey ? zoneKey : "vec3(1.0, 0.0, 0.0)"};`
            );
            shader.fragmentShader =
              `uniform sampler2D uCoatTex; uniform vec3 uCardZones; varying vec2 vCardUv; varying vec2 vCoatUv; varying vec3 vCardZone;\n`
              + shader.fragmentShader;
            // Keep transferred smooth Cat_Body skin normals outward on BOTH faces (no dark back-face shading!)
            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <normal_fragment_begin>",
              `#include <normal_fragment_begin>
               normal = normalize(vNormal);`
            );
            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <map_fragment>",
              `// In glTF TEXCOORD_0 (v flipped from Blender): vCardUv.y=1 is skin ROOT, vCardUv.y=0 is wispy TIP!
               float rootToTip = clamp(1.0 - vCardUv.y, 0.0, 1.0);
               float zLen = dot(vCardZone, uCardZones);
               if (zLen < 0.08 || rootToTip > zLen) discard;
               float uTip = clamp(rootToTip / zLen, 0.0, 0.995);
               vec2 sampleUv = vec2(vCardUv.x, 1.0 - uTip);
               float cardA = texture2D(map, sampleUv).a;
               if (cardA < 0.05) discard;
               // Pure breed coat color; inner-ear furnishings stay silky pale cream (never dark lines over pale inner ear!)
               vec3 coatCol = texture2D(uCoatTex, vCoatUv).rgb;
               float earMask = clamp(vCardZone.x, 0.0, 1.0);
               coatCol = mix(coatCol, vec3(0.95, 0.92, 0.88), earMask * 0.78);
               float tipLight = mix(0.98, 1.05, uTip);
               float zoneFade = smoothstep(0.08, 0.38, zLen);
               // Smooth silhouette weighting: prevents flat translucent chest-collar bands dead-on while keeping plush silhouettes & tail plume!
               vec3 vdCard = normalize(vViewPosition);
               float silCard = clamp(1.0 - abs(dot(normalize(vNormal), vdCard)), 0.0, 1.0);
               float tailWeight = clamp(vCardZone.z, 0.0, 1.0);
               float viewWeight = mix(mix(0.22, 0.88, smoothstep(0.12, 0.72, silCard)), 0.68, tailWeight);
               diffuseColor *= vec4(coatCol * tipLight, cardA * zoneFade * viewWeight * 0.72);`
            );
            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <dithering_fragment>",
              `vec3 vd = normalize(vViewPosition);
               float rim = pow(clamp(1.0 - abs(dot(normalize(normal), vd)), 0.0, 1.0), 3.0);
               gl_FragColor.rgb += vec3(0.10, 0.08, 0.06) * rim;
               #include <dithering_fragment>`
            );
          };
          obj.material = fcMat;
        } else if (n === "CatEye_Iris_L" || n === "CatEye_Iris_R") {
          if (n === "CatEye_Iris_L") irisLMesh = obj; else irisRMesh = obj;
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.material = new THREE.MeshStandardMaterial({
            map: iris0,
            roughness: 0.16,
            metalness: 0.0,
            emissive: new THREE.Color("#ffffff"),
            emissiveMap: iris0,
            emissiveIntensity: 0.20,
            envMapIntensity: 0.35,
          });
        } else if (n.includes("Cornea")) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 6;
          obj.material = new THREE.MeshPhysicalMaterial({
            color: "#ffffff",
            transparent: true,
            opacity: 0.14,
            roughness: 0.008,
            metalness: 0.0,
            clearcoat: 1.0,
            clearcoatRoughness: 0.008,
            envMapIntensity: 3.6,
            depthWrite: false,
          });
        } else if (n.includes("EyeRim")) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 5;
          obj.material = new THREE.MeshPhysicalMaterial({
            color: "#1b120e",
            roughness: 0.24,
            metalness: 0.0,
            clearcoat: 0.65,
            clearcoatRoughness: 0.18,
            envMapIntensity: 0.75,
          });
        } else if (n.includes("Eyelid")) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 7;
          obj.material = new THREE.MeshStandardMaterial({ map: lidTexCache[BREEDS[0].id], roughness: 0.88, metalness: 0.0 });
          lidMeshes.push(obj);
        } else if (n.includes("Whisker")) {
          obj.castShadow = false;
          obj.material = new THREE.MeshStandardMaterial({ color: "#faf6f0", roughness: 0.30 });
        }
      });

      // Plush silky layered volumetric fur shells (10 shells on desktop GPU for real soft fur halo!)
      if (bodyMesh && bodyMesh.isSkinnedMesh) {
        const count = isSoftwareGl ? 4 : 10;
        const attrKey = Object.keys(bodyMesh.geometry.attributes).find((k) => k.toLowerCase().includes("furattr")) || null;
        for (let i = 1; i <= count; i++) {
          const h = i / count;
          const mat = new THREE.MeshLambertMaterial({ map: coat0, transparent: true, depthWrite: false, side: THREE.FrontSide });
          const uScale = { value: BREEDS[0].fur };
          shellUniforms.push({ uFurScale: uScale });
          mat.onBeforeCompile = (shader) => {
            shader.uniforms.uFurTex = { value: furTex };
            shader.uniforms.uShellH = { value: h };
            shader.uniforms.uFurScale = uScale;
            shader.vertexShader = (attrKey ? `attribute vec3 ${attrKey};\n` : "")
              + `uniform float uShellH; uniform float uFurScale; varying float vFurLen; varying float vEarSss; varying vec2 vFurUv;\n`
              + shader.vertexShader;
            const fExpr = attrKey ? `${attrKey}.x` : "0.68";
            const eExpr = attrKey ? `${attrKey}.y` : "0.0";
            shader.vertexShader = shader.vertexShader.replace(
              "#include <begin_vertex>",
              `#include <begin_vertex>
               vFurLen = clamp(${fExpr}, 0.0, 1.0);
               vEarSss = clamp(${eExpr}, 0.0, 1.0);
               vFurUv = uv;
               transformed += objectNormal * (uShellH * vFurLen * 0.0068 * uFurScale);
               transformed += vec3(0.0, -0.0018, -0.0007) * (uShellH * uShellH * vFurLen * uFurScale);`
            );
            shader.fragmentShader = `uniform sampler2D uFurTex; uniform float uShellH; varying float vFurLen; varying float vEarSss; varying vec2 vFurUv;\n` + shader.fragmentShader;
            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <map_fragment>",
              `#include <map_fragment>
               if (vFurLen < 0.08) discard;
               float sh = texture2D(uFurTex, vFurUv * 34.0).r;
               float cut = mix(0.14, 0.78, uShellH);
               float a = smoothstep(cut - 0.24, cut + 0.24, sh) * mix(0.56, 0.16, uShellH);
               if (a < 0.03) discard;
               diffuseColor.a *= a;
               diffuseColor.rgb *= mix(0.92, 1.08, uShellH);`
            );
            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <dithering_fragment>",
              `vec3 vDir = normalize(vViewPosition);
               float rim = pow(clamp(1.0 - abs(dot(normalize(normal), vDir)), 0.0, 1.0), 2.5);
               gl_FragColor.rgb += vec3(0.18, 0.14, 0.10) * rim * uShellH * (0.50 + 0.90 * vEarSss);
               #include <dithering_fragment>`
            );
          };
          const sm = new THREE.SkinnedMesh(bodyMesh.geometry, mat);
          sm.bind(bodyMesh.skeleton, bodyMesh.bindMatrix);
          sm.updateMorphTargets();
          sm.castShadow = false; sm.receiveShadow = false;
          sm.renderOrder = 2 + i * 0.01;
          sm.frustumCulled = false;
          bodyMesh.parent.add(sm);
          shellMeshes.push(sm);
          morphedMeshes.push(sm);
        }
      }

      applyBreedShapeImmediate();

      mixer = new THREE.AnimationMixer(root);
      for (const clip of catGltf.animations) actions[clip.name] = mixer.clipAction(clip);
      if (actions["Idle_LookAround"]) { actions["Idle_LookAround"].play(); currentAnim = "Idle_LookAround"; }
      mixer.update(0.016);
      applyCam(0, true);
      renderer.render(scene, camera);

      bootDone = true;
      clearTimeout(watchdog);
      const loadMs = Math.round(performance.now() - T0);
      setProgress(100, "Ready!");
      document.getElementById("loader").classList.add("hide");

      window.__CAT_3D_DEBUG = {
        ready: true,
        loadMs,
        breeds: BREEDS.length,
        hasWasm: !!wasm,
        brainMode,
        shells: shellMeshes.length,
        hasFurCards: !!furCardsMesh,
        morphedCount: morphedMeshes.length,
        clips: Object.keys(actions),
        pauseLoop: (flag) => { loopPaused = !!flag; },
        selectBreed: (i) => selectBreed(i, true, true),
        turnAndWalk: doTurnAndWalk,
        walkTo: (x, z) => {
          stopPetting(); manualPoseTimer = 0; pendingArrivalMode = null; eatDrinkTimer = 0; bowlGroup.visible = false;
          targetPos.set(x, 0.006, z); showFloorRipple(targetPos); wanderCountdown = 15.0;
        },
        setYaw: (rad) => { catGroup.rotation.y = rad; },
        setCamOrbit: (posArr, tgtArr) => {
          camTween = null;
          camera.position.set(posArr[0], posArr[1], posArr[2]);
          controls.target.set(tgtArr[0], tgtArr[1], tgtArr[2]);
          controls.update();
          renderer.render(scene, camera);
        },
        setPose: (name) => { eatDrinkTimer = 0; pendingArrivalMode = null; manualPoseTimer = 30.0; targetPos.copy(catGroup.position); playAnim(name, 0.04); },
        setCam: (i) => applyCam(i, true),
        setTime: (i) => { timeIdx = i % TIMES.length; applyLighting(); },
        stepFrames: (n, dt = 0.033) => { for (let k = 0; k < n; k++) stepWorld(dt); renderer.render(scene, camera); },
        getState: () => ({
          breed: BREEDS[currentBreedIdx].id,
          build: BREEDS[currentBreedIdx].build,
          walkClip: activeWalkClipName(),
          anim: currentAnim,
          speed: currentSpeed,
          pos: catGroup.position.toArray(),
          yaw: catGroup.rotation.y,
          morphs: curMorphs.slice(),
          scale: curScale.toArray(),
          headYawLocal: bones.Head ? bones.Head.rotation.z : 0,
        }),
      };

      lastT = performance.now();
      requestAnimationFrame(animate);
    } catch (err) {
      show3dUnavailable((err && err.message) || String(err));
    }
  }

  function wrapAngle(a) {
    while (a > Math.PI) a -= Math.PI * 2;
    while (a < -Math.PI) a += Math.PI * 2;
    return a;
  }

  function formatMood() {
    if (eatDrinkTimer > 0) return pendingArrivalMode === "drink" ? "Drinking" : "Eating";
    if (purrTimer > 0) return "Purring";
    if (toyActive) return "Chasing Toy";
    if (currentAnim === "Turn_Step") return "Turning Around";
    if (currentSpeed > 0.02) return "Walking (" + activeWalkClipName().replace("Walk_", "") + ")";
    if (currentAnim === "Sit_Loaf") return "Sitting";
    if (currentAnim === "Flop_Melt") return "Sunbeam Nap";
    return "Looking Around";
  }

  let hudAcc = 0;
  let appliedHeadZ = 0, appliedHeadX = 0, appliedNeckZ = 0, appliedBlink = 0;
  function stepWorld(dt) {
    // Smoothly interpolate breed 3D morphs, skeleton scales & fur card fluff zones!
    const mRate = Math.min(1.0, dt * 6.5);
    for (let i = 0; i < 4; i++) curMorphs[i] += (tgtMorphs[i] - curMorphs[i]) * mRate;
    curScale.lerp(tgtScale, mRate);
    curHeadScale += (tgtHeadScale - curHeadScale) * mRate;
    curTailScale += (tgtTailScale - curTailScale) * mRate;
    curCardZones.lerp(tgtCardZones, mRate);
    catScaleRoot.scale.copy(curScale);
    for (const m of morphedMeshes) {
      if (m.morphTargetInfluences) {
        for (let i = 0; i < 4; i++) m.morphTargetInfluences[i] = curMorphs[i];
      }
    }
    if (furCardUniforms) furCardUniforms.uCardZones.value.copy(curCardZones);

    if (wasm) {
      const [lo, hi] = splitMs(Date.now());
      wasm.cat_tick(dt, lo, hi);
      hudAcc += dt;
      if (hudAcc >= 0.2) {
        hudAcc = 0;
        snap = readSnap();
        if (snap) {
          if (audio) audio.update(snap);
          const fedPct = Math.round((1 - (snap.drives.hunger || 0)) * 100);
          const watPct = Math.round((1 - (snap.drives.thirst || 0)) * 100);
          const truPct = Math.round((snap.drives.trust || 0) * 100);
          document.getElementById("bar-fed").style.width = Math.max(4, Math.min(100, fedPct)) + "%";
          document.getElementById("bar-water").style.width = Math.max(4, Math.min(100, watPct)) + "%";
          document.getElementById("bar-trust").style.width = Math.max(4, Math.min(100, truPct)) + "%";
          document.getElementById("mood-badge").textContent = formatMood();
        }
      }
    }

    if (purrTimer > 0) {
      purrTimer = Math.max(0, purrTimer - dt);
      if (purrTimer <= 0) { stopPetting(); if (currentAnim === "Happy_Purr") playAnim("Idle_LookAround", 0.35); }
    }
    if (eatDrinkTimer > 0) {
      eatDrinkTimer = Math.max(0, eatDrinkTimer - dt);
      if (eatDrinkTimer <= 0) { pendingArrivalMode = null; bowlGroup.visible = false; playAnim("Idle_LookAround", 0.38); }
    }
    if (manualPoseTimer > 0) manualPoseTimer = Math.max(0, manualPoseTimer - dt);

    // Autonomous 360° studio exploration (cat actively turns around and walks in all directions!)
    if (toyActive) {
      toyAngle += dt * 1.15;
      const tx = Math.cos(toyAngle) * 0.72;
      const tz = Math.sin(toyAngle * 0.82) * 0.62;
      const bounce = Math.abs(Math.sin(toyAngle * 2.6)) * 0.042;
      toyGroup.position.set(tx, 0.052 + bounce, tz);
      toyGroup.rotation.x += dt * 3.8;
      toyGroup.rotation.z -= dt * 2.8;
      targetPos.set(tx * 0.78, 0.006, tz * 0.78);
    } else if (!pendingArrivalMode && eatDrinkTimer <= 0 && purrTimer <= 0 && manualPoseTimer <= 0) {
      // Pause wandering only while user is inspecting razor-close Head Macro!
      if (camMode !== 1) {
        wanderCountdown -= dt;
        if (wanderCountdown <= 0) {
          wanderCountdown = 8.5 + Math.random() * 5.0;
          const nextPt = pick360ExplorePoint(Math.random() < 0.65);
          targetPos.copy(nextPt);
        }
      }
    }

    // Grounded 360° Turn-Before-Walk Locomotion (Head leads -> Turn_Step pivot -> Breed-Specific Walk!)
    const dx = targetPos.x - catGroup.position.x;
    const dz = targetPos.z - catGroup.position.z;
    const dist = Math.hypot(dx, dz);
    let leadTurnGaze = 0;

    if (dist > 0.045) {
      const desiredYaw = Math.atan2(dx, dz);
      const angErr = wrapAngle(desiredYaw - catGroup.rotation.y);
      leadTurnGaze = THREE.MathUtils.clamp(angErr, -0.68, 0.68);
      const turnRate = toyActive ? 3.3 : 2.55;
      const turnStep = Math.sign(angErr) * Math.min(Math.abs(angErr), turnRate * dt);
      catGroup.rotation.y = wrapAngle(catGroup.rotation.y + turnStep);

      const natSpd = activeNaturalWalkSpeed();
      const wClip = activeWalkClipName();

      if (Math.abs(angErr) > 0.42) {
        // Genuine grounded 4-paw stepping pivot in place (ZERO sliding while turning 90°-180°!)
        currentSpeed += (0.0 - currentSpeed) * Math.min(1.0, dt * 10.0);
        playAnim("Turn_Step", 0.18);
        if (actions["Turn_Step"]) actions["Turn_Step"].setEffectiveTimeScale(1.15);
      } else {
        const align = Math.pow(Math.max(0.0, Math.cos(angErr)), 2.2);
        const cruise = toyActive ? (natSpd * 1.42) : (natSpd * 1.04);
        const arrive = Math.min(1.0, dist / 0.22);
        const desiredSpeed = cruise * align * Math.max(0.30, arrive);
        currentSpeed += (desiredSpeed - currentSpeed) * Math.min(1.0, dt * 6.5);

        const step = Math.min(dist, currentSpeed * dt);
        catGroup.position.x += Math.sin(catGroup.rotation.y) * step;
        catGroup.position.z += Math.cos(catGroup.rotation.y) * step;

        playAnim(wClip, 0.22);
        if (actions[wClip]) {
          const ts = THREE.MathUtils.clamp(currentSpeed / Math.max(natSpd, 0.05), 0.48, 1.75);
          actions[wClip].setEffectiveTimeScale(ts);
        }
      }
    } else {
      currentSpeed += (0.0 - currentSpeed) * Math.min(1.0, dt * 10.0);
      if (pendingArrivalMode && arrivalFaceTarget) {
        const bdx = arrivalFaceTarget.x - catGroup.position.x;
        const bdz = arrivalFaceTarget.z - catGroup.position.z;
        const bowlYaw = Math.atan2(bdx, bdz);
        const bErr = wrapAngle(bowlYaw - catGroup.rotation.y);
        if (Math.abs(bErr) > 0.08) {
          catGroup.rotation.y = wrapAngle(catGroup.rotation.y + Math.sign(bErr) * Math.min(Math.abs(bErr), 3.0 * dt));
          playAnim("Turn_Step", 0.18);
        } else {
          eatDrinkTimer = 5.0;
          playAnim("Eat_Drink", 0.34);
          arrivalFaceTarget = null;
        }
      } else if (eatDrinkTimer > 0) {
        if (currentAnim !== "Eat_Drink") playAnim("Eat_Drink", 0.30);
      } else if (purrTimer <= 0 && manualPoseTimer <= 0) {
        if (currentAnim !== "Idle_LookAround") playAnim("Idle_LookAround", 0.34);
      }
    }

    // Undo previous frame's procedural gaze & blink deltas BEFORE mixer.update(dt) so they NEVER accumulate on constant-track clips!
    if (bones.Head) { bones.Head.rotation.z -= appliedHeadZ; bones.Head.rotation.x -= appliedHeadX; }
    if (bones.Neck2) { bones.Neck2.rotation.z -= appliedNeckZ; }
    if (bones.Eyelid_L) bones.Eyelid_L.rotation.x -= appliedBlink;
    if (bones.Eyelid_R) bones.Eyelid_R.rotation.x -= appliedBlink;
    appliedHeadZ = appliedHeadX = appliedNeckZ = appliedBlink = 0;

    if (mixer) mixer.update(dt);

    // Apply per-breed Head & Tail bone proportion scaling AFTER mixer update!
    if (bones.Head) bones.Head.scale.setScalar(curHeadScale);
    if (bones.Tail1) bones.Tail1.scale.set(curTailScale, 1.0, curTailScale);

    // Live head-leads-turn + pointer curiosity + symmetrical blinks (strictly bounded, zero accumulation!)
    let targetGazeY = leadTurnGaze * 0.72, targetGazeP = 0;
    if (toyActive) {
      const toToy = toyGroup.position.clone().sub(catGroup.position);
      const toyYaw = Math.atan2(toToy.x, toToy.z);
      targetGazeY = THREE.MathUtils.clamp(wrapAngle(toyYaw - catGroup.rotation.y), -0.58, 0.58);
      targetGazeP = -0.22;
    } else if (dist <= 0.045 && (currentAnim === "Idle_LookAround" || currentAnim === "Sit_Loaf")) {
      targetGazeY = THREE.MathUtils.clamp(mouseNdcX * 0.24, -0.30, 0.30);
      targetGazeP = THREE.MathUtils.clamp(mouseNdcY * 0.14, -0.16, 0.16);
    }
    gazeYaw += (targetGazeY - gazeYaw) * Math.min(1, dt * 4.5);
    gazePitch += (targetGazeP - gazePitch) * Math.min(1, dt * 4.5);
    if (bones.Head && currentAnim !== "Eat_Drink" && currentAnim !== "Flop_Melt") {
      appliedHeadZ = THREE.MathUtils.clamp(gazeYaw * 0.44, -0.45, 0.45);
      appliedHeadX = THREE.MathUtils.clamp(gazePitch * 0.42, -0.28, 0.28);
      bones.Head.rotation.z += appliedHeadZ;
      bones.Head.rotation.x += appliedHeadX;
      if (bones.Neck2) {
        appliedNeckZ = THREE.MathUtils.clamp(gazeYaw * 0.30, -0.32, 0.32);
        bones.Neck2.rotation.z += appliedNeckZ;
      }
    }

    if (blinkPhase > 0) {
      blinkPhase += dt / slowBlinkDur;
      if (blinkPhase >= 1.0) { blinkPhase = 0; blinkCountdown = 3.2 + Math.random() * 3.5; }
    } else {
      blinkCountdown -= dt;
      if (blinkCountdown <= 0) { blinkPhase = 0.001; slowBlinkDur = 0.20; }
    }
    if (blinkPhase > 0 && bones.Eyelid_L && bones.Eyelid_R) {
      appliedBlink = -Math.sin(blinkPhase * Math.PI) * 1.18;
      bones.Eyelid_L.rotation.x += appliedBlink;
      bones.Eyelid_R.rotation.x += appliedBlink;
    }

    // Animate golden floor-click ripple
    if (clickRingLife > 0) {
      clickRingLife = Math.max(0, clickRingLife - dt * 0.9);
      const s = 0.5 + (1.0 - clickRingLife) * 1.6;
      clickRing.scale.setScalar(s);
      clickRing.material.opacity = clickRingLife * 0.85;
    }

    // Animate golden pet sparkles
    for (let i = sparks.length - 1; i >= 0; i--) {
      const sp = sparks[i];
      sp.position.y += sp.userData.vy * dt;
      sp.userData.life -= dt;
      sp.material.opacity = Math.max(0, sp.userData.life);
      if (sp.userData.life <= 0) { scene.remove(sp); sp.material.dispose(); sparks.splice(i, 1); }
    }

    // Smoothly track cat in Free 360° or Side Profile without fighting manual orbit!
    if ((camMode === 0 || camMode === 2) && !camTween) {
      const goalTgt = new THREE.Vector3(catGroup.position.x, catGroup.position.y + 0.22, catGroup.position.z);
      const deltaTgt = goalTgt.clone().sub(controls.target).multiplyScalar(Math.min(1, dt * 3.6));
      controls.target.add(deltaTgt);
      camera.position.add(deltaTgt);
    }
    if (camTween) {
      camTween.t += dt / camTween.dur;
      const u = Math.min(1, camTween.t);
      const e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
      camera.position.lerpVectors(camTween.p0, camTween.p1, e);
      controls.target.lerpVectors(camTween.t0, camTween.t1, e);
      if (u >= 1) camTween = null;
    }
    controls.update();
  }

  let loopPaused = false;
  let lastT = performance.now();
  function animate(now) {
    if (isSoftwareGl) setTimeout(() => requestAnimationFrame(animate), 110);
    else requestAnimationFrame(animate);
    if (loopPaused) return;
    const dt = Math.min(0.05, Math.max(0.001, (now - lastT) / 1000));
    lastT = now;
    stepWorld(dt);
    renderer.render(scene, camera);
  }

  window.addEventListener("resize", () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  init();
})();
</script>
</body>
</html>
"""

html = (
    HTML_TEMPLATE
    .replace("__THREE_KIT_JS__", three_code)
    .replace("__AUDIO_JS__", audio_min)
    .replace("__BREEDS_JSON__", json.dumps(BREED_DEFS, ensure_ascii=False))
    .replace("__CAT_META_JSON__", json.dumps(CAT_META))
    .replace("__COATS_JSON__", json.dumps(coats_b64))
    .replace("__IRISES_JSON__", json.dumps(irises_b64))
    .replace("__NORM_B64__", norm_b64)
    .replace("__FUR_B64__", fur_b64)
    .replace("__FUR_CARD_B64__", fur_card_b64)
    .replace("__CAT_GLB_GZ_B64__", cat_glb_gz_b64)
    .replace("__WASM_GZ_B64__", wasm_gz_b64)
)

with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(html)

tot_kb = os.path.getsize(OUT_HTML) / 1024
print(f"Wrote {OUT_HTML}: {tot_kb:.1f} KB ({tot_kb/1024:.2f} MB)")
print(f"  Cat v3 GLB gz b64 : {len(cat_glb_gz_b64)/1024:.1f} KB (raw {cat_raw_b/1024:.1f} KB -> gz {cat_gz_b/1024:.1f} KB)")
print(f"  9 coats 896 b64   : {sum(len(v) for v in coats_b64.values())/1024:.1f} KB")
print(f"  5 irises + furcard: {(sum(len(v) for v in irises_b64.values()) + len(fur_card_b64))/1024:.1f} KB")
