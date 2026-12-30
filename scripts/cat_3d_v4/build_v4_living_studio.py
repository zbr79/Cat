import base64
import gzip
import io
import json
import os
import subprocess
import time
from PIL import Image

ART_DIR = os.environ.get("CAT_ARTIFACT_DIR", os.path.abspath("artifacts"))
V4_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v4_living_cat")
TEX_DIR = os.path.join(V4_DIR, "textures")
THREE_BUNDLE_DIR = os.path.join(ART_DIR, "scratch/three_bundle")
THREE_KIT_JS = os.path.join(THREE_BUNDLE_DIR, "three_kit.min.js")
ESBUILD_BIN = os.path.join(THREE_BUNDLE_DIR, "node_modules/.bin/esbuild")

CAT_GLB_PATH = os.path.join(V4_DIR, "cat_v4_web.glb")
META_PATH = os.path.join(V4_DIR, "v4_cat_meta.json")
WASM2JS_PATH = os.path.join(V4_DIR, "cat_core_wasm2js.js")
AUDIO_V4_PATH = os.path.join(V4_DIR, "audio_v4.js")
POSE_V4_PATH = os.path.join(V4_DIR, "pose_graph_v4.js")
SHADERS_V4_PATH = os.path.join(V4_DIR, "shaders_v4.js")
OUT_HTML = os.path.join(ART_DIR, "sunbeam_cats_3d_live.html")


def img_to_jpg_b64(src_path, size, quality=89):
    im = Image.open(src_path).convert("RGB")
    if size is not None and im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    raw = buf.getvalue()
    return base64.b64encode(raw).decode("ascii"), len(raw)


def img_to_png_b64(src_path, size=None, mode="RGBA"):
    im = Image.open(src_path).convert(mode)
    if size is not None and im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    raw = buf.getvalue()
    return base64.b64encode(raw).decode("ascii"), len(raw)


def file_to_gz_b64(path):
    raw = open(path, "rb").read()
    gz = gzip.compress(raw, compresslevel=9)
    return base64.b64encode(gz).decode("ascii"), len(raw), len(gz)


def minify_js(path):
    if os.path.exists(ESBUILD_BIN):
        return subprocess.check_output([ESBUILD_BIN, path, "--minify"], text=True)
    return open(path, "r", encoding="utf-8").read()


t0 = time.time()
print("[build_v4] Packing v4 Living 3D Cat Studio...")

with open(META_PATH, "r", encoding="utf-8") as f:
    CAT_META = json.load(f)

# 9 Canonical Breeds (0..=8) matching Rust cat-core BreedArchetypeId 1:1
# Morph order in cat_v4_web.glb: [Morph_CobbyBSH, Morph_DollPersian, Morph_RegalRagdoll, Morph_SleekTabby]
# Strictly UNIFORM breed scale (NEVER non-uniform head squish!)
BREED_DEFS = [
    {
        "id": "01_ragdoll", "core": 0, "label": "布偶 Ragdoll",
        "sub": "Large Plush Longhair · Sapphire Eyes · Gliding Stride",
        "build": "Large Plush · Soft Glide",
        "il": "iris_blue", "ir": "iris_blue",
        "fur": 1.38, "lid": "#3b271c", "sheen": "#f2e4d4",
        "earMelanin": 0.55, "noseWet": 0.86,
        "morphs": [0.0, 0.0, 1.0, 0.0],
        "scale": [1.05, 1.05, 1.05],
        "cards": [0.95, 0.96, 1.12], "walk": "Walk_Plush",
    },
    {
        "id": "02_bsh_blue_white", "core": 1, "label": "蓝白英短 BSH",
        "sub": "Plush British Shorthair · Copper Eyes · Cobby Stride",
        "build": "Sturdy Plush · Cobby Walk",
        "il": "iris_copper", "ir": "iris_copper",
        "fur": 0.86, "lid": "#424c5c", "sheen": "#dce3ee",
        "earMelanin": 0.65, "noseWet": 0.84,
        "morphs": [1.0, 0.0, 0.0, 0.0],
        "scale": [0.98, 0.98, 0.98],
        "cards": [0.38, 0.30, 0.0], "walk": "Walk_Cobby",
    },
    {
        "id": "03_blh_cream_white", "core": 2, "label": "乳白英长 BLH",
        "sub": "Fluffy British Longhair · Copper Eyes · Soft Glide",
        "build": "Fluffy Round · Soft Glide",
        "il": "iris_copper", "ir": "iris_copper",
        "fur": 1.32, "lid": "#cfa46d", "sheen": "#fae8cc",
        "earMelanin": 0.92, "noseWet": 0.85,
        "morphs": [0.68, 0.35, 0.0, 0.0],
        "scale": [1.00, 1.00, 1.00],
        "cards": [0.90, 0.95, 1.08], "walk": "Walk_Plush",
    },
    {
        "id": "04_ginger_tabby", "core": 3, "label": "橘猫 Ginger Tabby",
        "sub": "Sleek Athletic Hunter · Gold Eyes · Brisk Stalk",
        "build": "Lean Athletic · Brisk Walk",
        "il": "iris_gold", "ir": "iris_gold",
        "fur": 0.72, "lid": "#b8642d", "sheen": "#f0c292",
        "earMelanin": 0.85, "noseWet": 0.88,
        "morphs": [0.0, 0.0, 0.0, 1.0],
        "scale": [1.02, 1.02, 1.02],
        "cards": [0.28, 0.0, 0.0], "walk": "Walk_Brisk",
    },
    {
        "id": "05_persian_oddeye", "core": 4, "label": "球球 Odd-Eye",
        "sub": "Doll-Face White Persian · Blue & Gold Eyes · Cloud Ruff",
        "build": "Compact Cloud · Plush Glide",
        "il": "iris_blue", "ir": "iris_gold",
        "fur": 1.44, "lid": "#ebe6df", "sheen": "#ffffff",
        "earMelanin": 1.00, "noseWet": 0.86,
        "morphs": [0.0, 1.0, 0.0, 0.0],
        "scale": [0.95, 0.95, 0.95],
        "cards": [1.00, 1.06, 1.18], "walk": "Walk_Plush",
    },
    {
        "id": "06_golden_tabby", "core": 5, "label": "花花 Golden",
        "sub": "Golden Chinchilla Tabby · Emerald Eyes · Gentle Stride",
        "build": "Fluffy Doll · Plush Glide",
        "il": "iris_emerald", "ir": "iris_emerald",
        "fur": 1.30, "lid": "#967448", "sheen": "#f2d8ac",
        "earMelanin": 0.88, "noseWet": 0.85,
        "morphs": [0.25, 0.80, 0.0, 0.0],
        "scale": [0.97, 0.97, 0.97],
        "cards": [0.92, 0.96, 1.08], "walk": "Walk_Plush",
    },
    {
        "id": "07_tuxedo_longhair", "core": 6, "label": "妃妃 Tuxedo",
        "sub": "Lithe Aristocratic Longhair · Gold Eyes · Brisk Walk",
        "build": "Lithe Longhair · Brisk Walk",
        "il": "iris_gold", "ir": "iris_gold",
        "fur": 1.18, "lid": "#1c1c22", "sheen": "#a4aab8",
        "earMelanin": 0.25, "noseWet": 0.88,
        "morphs": [0.0, 0.0, 0.42, 0.65],
        "scale": [1.03, 1.03, 1.03],
        "cards": [0.85, 0.82, 1.00], "walk": "Walk_Brisk",
    },
    {
        "id": "08_silver_chinchilla", "core": 7, "label": "糖糖 Chinchilla",
        "sub": "Dainty Silver Cloud · Emerald Eyes · Soft Glide",
        "build": "Dainty Cloud · Plush Glide",
        "il": "iris_emerald", "ir": "iris_emerald",
        "fur": 1.38, "lid": "#d2d5de", "sheen": "#f2f5ff",
        "earMelanin": 0.95, "noseWet": 0.84,
        "morphs": [0.0, 0.92, 0.0, 0.0],
        "scale": [0.94, 0.94, 0.94],
        "cards": [0.98, 1.04, 1.14], "walk": "Walk_Plush",
    },
    {
        "id": "09_seal_himalayan", "core": 8, "label": "桃桃 Himalayan",
        "sub": "Compact Colorpoint Cloud · Sapphire Eyes · Plush Glide",
        "build": "Compact Plush · Soft Glide",
        "il": "iris_blue", "ir": "iris_blue",
        "fur": 1.38, "lid": "#24160f", "sheen": "#e6d2bc",
        "earMelanin": 0.35, "noseWet": 0.86,
        "morphs": [0.0, 0.88, 0.25, 0.0],
        "scale": [0.96, 0.96, 0.96],
        "cards": [0.96, 1.04, 1.14], "walk": "Walk_Plush",
    },
]

coats_b64 = {}
coat_bytes_total = 0
for b in BREED_DEFS:
    bid = b["id"]
    b64, sz = img_to_jpg_b64(os.path.join(TEX_DIR, f"{bid}.png"), 896, quality=89)
    coats_b64[bid] = b64
    coat_bytes_total += sz

irises_b64 = {}
iris_bytes_total = 0
for ik in ("iris_blue", "iris_copper", "iris_gold", "iris_emerald"):
    b64, sz = img_to_jpg_b64(os.path.join(TEX_DIR, f"{ik}.png"), 384, quality=92)
    irises_b64[ik] = b64
    iris_bytes_total += sz

# Lossless PNG for tangent flow map (512px) and Cycles feathered fur card atlas (1024px)
flow_b64, flow_sz = img_to_png_b64(os.path.join(TEX_DIR, "cat_flow_len_1k.png"), size=512, mode="RGBA")
card_b64, card_sz = img_to_png_b64(os.path.join(TEX_DIR, "fur_card_atlas.png"), size=1024, mode="RGBA")
root_ao_b64, ao_sz = img_to_jpg_b64(os.path.join(TEX_DIR, "cat_root_ao_1k.png"), 512, quality=88)
clump_nrm_b64, nrm_sz = img_to_jpg_b64(os.path.join(TEX_DIR, "cat_clump_nrm_1k.png"), 512, quality=86)

three_code = open(THREE_KIT_JS, "r", encoding="utf-8").read()
wasm2js_code = open(WASM2JS_PATH, "r", encoding="utf-8").read()
audio_v4_code = minify_js(AUDIO_V4_PATH)
pose_v4_code = minify_js(POSE_V4_PATH)
shaders_v4_code = minify_js(SHADERS_V4_PATH)
cat_glb_gz_b64, cat_raw_b, cat_gz_b = file_to_gz_b64(CAT_GLB_PATH)

print(
    f"  Assets: GLB={cat_raw_b/1e6:.2f}MB(gz={cat_gz_b/1e6:.2f}MB) | "
    f"coats={coat_bytes_total/1e3:.0f}KB | irises={iris_bytes_total/1e3:.0f}KB | "
    f"flowPNG={flow_sz/1e3:.0f}KB | cardPNG={card_sz/1e3:.0f}KB | ao={ao_sz/1e3:.0f}KB | nrm={nrm_sz/1e3:.0f}KB"
)
print(
    f"  JS: three={len(three_code)/1e3:.0f}KB | wasm2js={len(wasm2js_code)/1e3:.0f}KB | "
    f"audio={len(audio_v4_code)/1e3:.0f}KB | pose={len(pose_v4_code)/1e3:.0f}KB | shaders={len(shaders_v4_code)/1e3:.0f}KB"
)

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
<title>Sunbeam Cats v4 — Living 3D Cat Studio</title>
<style>
  :root {
    --bg: #1c1814;
    --panel: rgba(20, 16, 13, 0.76);
    --border: rgba(255, 226, 190, 0.22);
    --accent: #f2a452;
    --accent-soft: rgba(242, 164, 82, 0.24);
    --text: #f8f0e7;
    --muted: #cbbba8;
    --ok: #7cd992;
    --water: #6ec8f2;
    --trust: #f49bb4;
    --warn: #f58c6c;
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
  #stage.petting { cursor: pointer; }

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
  .dot.warn { background: var(--warn); box-shadow: 0 0 8px var(--warn); }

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

  #pet-zone-pill {
    position: fixed;
    top: calc(max(12px, env(safe-area-inset-top)) + 82px);
    left: 12px;
    padding: 5px 11px; border-radius: 999px;
    background: rgba(24, 18, 14, 0.86); border: 1px solid rgba(244, 155, 180, 0.45);
    color: #ffdce7; font-size: 11px; font-weight: 600;
    opacity: 0; pointer-events: none; transition: opacity 0.16s ease;
    z-index: 22;
  }
  #pet-zone-pill.show { opacity: 1; }
  #pet-zone-pill.warn { border-color: rgba(245, 140, 108, 0.72); color: #ffd4c4; }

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
    bottom: calc(max(12px, env(safe-area-inset-bottom)) + 108px);
    left: 50%; transform: translateX(-50%);
    padding: 4px 12px; border-radius: 999px;
    background: rgba(18, 15, 12, 0.52); border: 1px solid rgba(255, 226, 190, 0.14);
    font-size: 10.5px; color: #d8c8b6; pointer-events: none; z-index: 16;
    white-space: nowrap;
  }

  .dock-wrap {
    position: fixed;
    bottom: max(12px, env(safe-area-inset-bottom));
    left: 12px; right: 12px;
    display: flex; flex-direction: column; align-items: center; gap: 6px;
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
    white-space: nowrap; transition: background 0.08s ease, border-color 0.08s ease, color 0.08s ease;
  }
  .breed-chip:hover { color: var(--text); background: rgba(255,255,255,0.08); }
  .breed-chip.active { background: var(--accent-soft); border-color: var(--accent); color: #ffe7c7; }

  .dock {
    pointer-events: auto;
    display: grid; grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 5px; width: min(600px, 100%);
    padding: 6px; border-radius: 18px;
    background: var(--panel); border: 1px solid var(--border);
    backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    box-shadow: 0 10px 28px rgba(0,0,0,0.40);
  }
  .act-btn {
    display: flex; align-items: center; justify-content: center;
    gap: 4px; min-height: 40px; padding: 5px 4px; border-radius: 12px;
    border: 1px solid transparent; background: rgba(255,255,255,0.05);
    color: var(--text); font-size: 11.5px; font-weight: 600; cursor: pointer;
    transition: all 0.14s ease; white-space: nowrap;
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

  @media (max-width: 860px) {
    .top-bar { top: 8px; left: 8px; right: 8px; }
    .pill { padding: 4px 8px; font-size: 10px; gap: 5px; }
    .stats-card { padding: 4px 8px; font-size: 9.5px; gap: 6px; }
    .meter { width: 26px; height: 4px; }
    .hint-pill { display: none; }
    .dock-wrap { bottom: 6px; gap: 4px; }
    .breed-bar { padding: 2px 4px; }
    .breed-chip { padding: 3px 6px; font-size: 9.5px; }
    .dock { padding: 4px; gap: 4px; width: min(460px, 100%); border-radius: 14px; }
    .act-btn { min-height: 30px; font-size: 10px; border-radius: 9px; }
  }
</style>
</head>
<body>
<canvas id="stage"></canvas>

<div class="top-bar">
  <div class="hud-left">
    <div class="pill-row">
      <div class="pill"><span class="dot" id="state-dot"></span><span id="breed-title">布偶 Ragdoll</span></div>
      <div class="pill" id="build-pill" style="font-size:11px;color:#ffdcb4;">Large Plush · Soft Glide</div>
    </div>
    <div class="stats-card">
      <div class="stat">Fed <span class="meter m-fed"><i id="bar-fed" style="width:74%"></i></span></div>
      <div class="stat">Water <span class="meter m-water"><i id="bar-water" style="width:86%"></i></span></div>
      <div class="stat">Trust <span class="meter m-trust"><i id="bar-trust" style="width:48%"></i></span></div>
      <span id="mood-badge">Relaxed</span>
    </div>
  </div>
  <div class="pill-row">
    <button class="pill" id="btn-cam">🎥 Free 360°</button>
    <button class="pill" id="btn-time">☀️ Afternoon</button>
    <button class="pill" id="btn-sound">🔇 Sound</button>
  </div>
</div>

<div id="pet-zone-pill">Chin · Leaning in</div>
<div id="toast"></div>
<div class="hint-pill">Drag empty space to spin 360° · Drag cat to stroke 10 zones · Click floor to call</div>

<div class="dock-wrap">
  <div class="breed-bar" id="breed-bar"></div>
  <div class="dock">
    <button class="act-btn" id="btn-feed"><span>🐟 Salmon</span></button>
    <button class="act-btn" id="btn-water"><span>💧 Water</span></button>
    <button class="act-btn" id="btn-pet"><span>❤️ Pet</span></button>
    <button class="act-btn" id="btn-toy"><span>🧶 Toy</span></button>
    <button class="act-btn" id="btn-groom"><span>✨ Groom</span></button>
    <button class="act-btn" id="btn-pose"><span>🐾 Stand</span></button>
  </div>
</div>

<div id="loader">
  <div style="font-size:16px;font-weight:700;color:#ffe6c7;">Sunbeam Cats v4 — Living 3D Studio</div>
  <div class="bar-track"><div class="bar-fill" id="bar-fill"></div></div>
  <div id="load-msg">Initializing WebGL2 & Rust simulation...</div>
</div>

<div id="no-webgl" class="hide">
  <div class="err-card">
    <h2>3D Graphics Required</h2>
    <div>WebGL2 3D rendering is required for Sunbeam Cats v4.</div>
    <div class="err-detail" id="err-detail"></div>
  </div>
</div>

<script>__THREE_KIT_JS__</script>
<script>__WASM2JS_CODE__</script>
<script>__AUDIO_V4_CODE__</script>
<script>__POSE_V4_CODE__</script>
<script>__SHADERS_V4_CODE__</script>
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
  const watchdog = setTimeout(() => { if (!bootDone) show3dUnavailable("Timed out at: " + loadMsg.textContent); }, 20000);

  if (!window.THREE_KIT) { show3dUnavailable("Offline Three.js bundle missing"); return; }
  if (!window.CatCoreWasm2Js) { show3dUnavailable("Rust cat-core wasm2js module missing"); return; }
  if (!window.createCatAudioV4 || !window.createCatPoseGraphV4 || !window.createCatShadersV4) {
    show3dUnavailable("v4 audio/pose/shader modules missing");
    return;
  }

  const { THREE, GLTFLoader, OrbitControls } = window.THREE_KIT;
  const shaders = window.createCatShadersV4(THREE);

  const BREEDS = __BREEDS_JSON__;
  const CAT_META = __CAT_META_JSON__;
  const COATS_B64 = __COATS_JSON__;
  const IRISES_B64 = __IRISES_JSON__;
  const FLOW_LEN_B64 = "__FLOW_LEN_B64__";
  const ROOT_AO_B64 = "__ROOT_AO_B64__";
  const CLUMP_NRM_B64 = "__CLUMP_NRM_B64__";
  const FUR_CARD_B64 = "__FUR_CARD_B64__";
  const CAT_GLB_GZ_B64 = "__CAT_GLB_GZ_B64__";

  // Exact glTF eye morph deltas (from v4_cat_meta.json) for concentric (I - R_theta) pivot compensation
  // Order: [Morph_CobbyBSH, Morph_DollPersian, Morph_RegalRagdoll, Morph_SleekTabby]
  const MORPH_EYE_DELTAS_GLTF_L = [
    [ 0.0008,  0.0004, -0.0010],
    [ 0.0012,  0.0002, -0.0022],
    [ 0.0004,  0.0020,  0.0045],
    [-0.0006,  0.0005,  0.0012],
  ];

  function b64ToBytes(b64) {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i);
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
        if (repeat) {
          tex.wrapS = THREE.RepeatWrapping;
          tex.wrapT = THREE.RepeatWrapping;
        } else {
          tex.wrapS = THREE.ClampToEdgeWrapping;
          tex.wrapT = THREE.ClampToEdgeWrapping;
        }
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

  // Pure DataTexture sisal weave for scratching post (full 3D pipeline)
  function makeSisalDataTexture() {
    const w = 128, h = 128;
    const data = new Uint8Array(w * h * 4);
    for (let y = 0; y < h; y += 1) {
      const rowWave = Math.sin(y * 1.15) * 14;
      for (let x = 0; x < w; x += 1) {
        const diag = Math.sin((x + y * 2) * 0.45) * 10;
        const grain = ((Math.sin(x * 12.9898 + y * 78.233) * 43758.5453) % 1) * 14;
        const idx = (y * w + x) * 4;
        data[idx]     = Math.max(0, Math.min(255, Math.round(196 + rowWave + diag + grain)));
        data[idx + 1] = Math.max(0, Math.min(255, Math.round(166 + rowWave * 0.9 + diag * 0.8 + grain * 0.8)));
        data[idx + 2] = Math.max(0, Math.min(255, Math.round(118 + rowWave * 0.7 + diag * 0.6 + grain * 0.6)));
        data[idx + 3] = 255;
      }
    }
    const tex = new THREE.DataTexture(data, w, h, THREE.RGBAFormat);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(3, 6);
    tex.needsUpdate = true;
    return tex;
  }

  let toastTimer = 0;
  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2400);
  }

  // ── WebGL2 Renderer with AgX Mild Punchy ──
  let renderer, isSoftwareGl = false;
  const canvas = document.getElementById("stage");
  try {
    setProgress(10, "Starting WebGL2 AgX renderer...");
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance", preserveDrawingBuffer: false });
    const gl = renderer.getContext();
    const dbgExt = gl && gl.getExtension("WEBGL_debug_renderer_info");
    const gpuName = dbgExt ? String(gl.getParameter(dbgExt.UNMASKED_RENDERER_WEBGL) || "") : "";
    isSoftwareGl = /swiftshader|llvmpipe|software/i.test(gpuName);
    renderer.setPixelRatio(isSoftwareGl ? 1 : Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.AgXToneMapping !== undefined ? THREE.AgXToneMapping : THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.04;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); show3dUnavailable("WebGL context lost"); });
  } catch (err) {
    show3dUnavailable("WebGL unavailable: " + (err && err.message ? err.message : err));
    return;
  }

  // ── Unobstructed Cozy Sunbeam Studio Stage ──
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#b6aa9c");
  scene.fog = new THREE.Fog("#b6aa9c", 3.8, 9.2);

  const envCache = {};
  function getStudioEnv(presetKey) {
    if (!envCache[presetKey]) {
      envCache[presetKey] = shaders.createStudioWindowEnvironment(renderer, presetKey);
    }
    return envCache[presetKey];
  }

  const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.03, 24);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 0.24;
  controls.maxDistance = 3.2;
  controls.maxPolarAngle = Math.PI * 0.492;
  controls.minPolarAngle = 0.10;
  controls.enablePan = false;

  // Lights
  const hemi = new THREE.HemisphereLight("#bdd4f2", "#6f5339", 0.28);
  scene.add(hemi);

  const sunLight = new THREE.DirectionalLight("#fff4e2", 2.85);
  sunLight.position.set(2.15, 2.05, 1.15);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(isSoftwareGl ? 512 : 2048, isSoftwareGl ? 512 : 2048);
  sunLight.shadow.camera.near = 0.4;
  sunLight.shadow.camera.far = 7.5;
  sunLight.shadow.camera.left = -1.6;
  sunLight.shadow.camera.right = 1.6;
  sunLight.shadow.camera.top = 1.6;
  sunLight.shadow.camera.bottom = -1.6;
  sunLight.shadow.bias = -0.0008;
  sunLight.shadow.normalBias = 0.015;
  scene.add(sunLight);

  const rimLight = new THREE.DirectionalLight("#dceaff", 0.55);
  rimLight.position.set(-1.85, 1.35, -1.35);
  scene.add(rimLight);

  const faceFill = new THREE.DirectionalLight("#fff8f0", 0.08);
  faceFill.position.set(0.35, 0.65, 1.85);
  scene.add(faceFill);

  // Satin Oak Floor + Woven Studio Rug with 5-Point Bone-Driven Contact AO (pure DataTexture!)
  const floorMats = shaders.createFloorContactAOMaterials();
  const floorMesh = new THREE.Mesh(new THREE.CircleGeometry(7.2, 72), floorMats.oakMat);
  floorMesh.rotation.x = -Math.PI / 2;
  floorMesh.position.y = 0.0;
  floorMesh.receiveShadow = true;
  scene.add(floorMesh);

  const RUG_HEIGHT = 0.006;
  const studioMat = new THREE.Mesh(new THREE.CylinderGeometry(0.92, 0.94, RUG_HEIGHT, 64), floorMats.rugMat);
  studioMat.position.set(0, RUG_HEIGHT * 0.5, 0);
  studioMat.receiveShadow = true;
  scene.add(studioMat);

  // Live moving sunbeam patch synced to cat-core's solar clock
  const sunbeamTex = shaders.makeSunbeamTexture();
  const sunbeamMat = new THREE.MeshBasicMaterial({
    map: sunbeamTex,
    transparent: true,
    opacity: 0.30,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const sunbeamMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.65, 1.35), sunbeamMat);
  sunbeamMesh.rotation.x = -Math.PI / 2;
  sunbeamMesh.position.set(0.10, RUG_HEIGHT + 0.0012, 0.06);
  scene.add(sunbeamMesh);

  // Subtle floor call ripple
  const clickRing = new THREE.Mesh(
    new THREE.RingGeometry(0.042, 0.064, 36),
    new THREE.MeshBasicMaterial({ color: "#f6ba68", transparent: true, opacity: 0.0, side: THREE.DoubleSide, depthWrite: false })
  );
  clickRing.rotation.x = -Math.PI / 2;
  clickRing.position.y = RUG_HEIGHT + 0.0025;
  scene.add(clickRing);
  let clickRingLife = 0;

  // Hollow Glazed Ceramic Food Bowl (x = -0.52) & Water Bowl (x = +0.52) — always cleanly off to the sides!
  function buildHollowCeramicBowl(rimHex, innerHex) {
    const grp = new THREE.Group();
    const outerMat = new THREE.MeshPhysicalMaterial({
      color: rimHex, roughness: 0.16, metalness: 0.0, clearcoat: 0.92, clearcoatRoughness: 0.08, envMapIntensity: 0.92,
    });
    const innerMat = new THREE.MeshPhysicalMaterial({
      color: innerHex, roughness: 0.18, metalness: 0.0, clearcoat: 0.88, clearcoatRoughness: 0.10, envMapIntensity: 0.78, side: THREE.BackSide,
    });
    const outerWall = new THREE.Mesh(new THREE.CylinderGeometry(0.086, 0.070, 0.042, 32, 1, true), outerMat);
    outerWall.position.y = 0.021; outerWall.castShadow = true; outerWall.receiveShadow = true;
    grp.add(outerWall);
    const innerWall = new THREE.Mesh(new THREE.CylinderGeometry(0.079, 0.064, 0.036, 32, 1, true), innerMat);
    innerWall.position.y = 0.023;
    grp.add(innerWall);
    const bottom = new THREE.Mesh(new THREE.CylinderGeometry(0.070, 0.070, 0.007, 28), outerMat);
    bottom.position.y = 0.0035; bottom.receiveShadow = true;
    grp.add(bottom);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.0825, 0.0045, 12, 36), outerMat);
    rim.rotation.x = Math.PI / 2; rim.position.y = 0.042;
    grp.add(rim);
    return grp;
  }

  const FOOD_BOWL_POS = new THREE.Vector3(-0.52, RUG_HEIGHT, 0.22);
  const foodBowlGroup = buildHollowCeramicBowl("#f3ebe0", "#e6dacb");
  foodBowlGroup.position.copy(FOOD_BOWL_POS);
  const foodMoundMat = new THREE.MeshStandardMaterial({ color: "#c46c44", roughness: 0.62, metalness: 0.0 });
  const foodMound = new THREE.Mesh(
    new THREE.SphereGeometry(0.064, 22, 12, 0, Math.PI * 2, 0, Math.PI * 0.50),
    foodMoundMat
  );
  foodMound.position.y = 0.009;
  foodMound.scale.set(1.0, 0.36, 1.0);
  foodBowlGroup.add(foodMound);
  scene.add(foodBowlGroup);

  const WATER_BOWL_POS = new THREE.Vector3(0.52, RUG_HEIGHT, 0.22);
  const waterBowlGroup = buildHollowCeramicBowl("#e7eef2", "#d4e3ec");
  waterBowlGroup.position.copy(WATER_BOWL_POS);
  const waterDiscMat = new THREE.MeshPhysicalMaterial({
    color: "#72c4ec", roughness: 0.04, metalness: 0.0, transparent: true, opacity: 0.84, clearcoat: 1.0, clearcoatRoughness: 0.03, envMapIntensity: 1.85,
  });
  const waterDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.072, 0.004, 28), waterDiscMat);
  waterDisc.position.y = 0.034;
  waterBowlGroup.add(waterDisc);
  scene.add(waterBowlGroup);

  // Subtle Sisal Scratching Post (r = 1.15 back-left — cleanly frames room, NEVER overlaps cat head!)
  const scratchGroup = new THREE.Group();
  scratchGroup.position.set(-0.98, 0.0, -0.60);
  const postBase = new THREE.Mesh(
    new THREE.CylinderGeometry(0.18, 0.19, 0.026, 28),
    new THREE.MeshStandardMaterial({ map: floorMats.oakTex, roughness: 0.55, metalness: 0.0 })
  );
  postBase.position.y = 0.013; postBase.castShadow = true; postBase.receiveShadow = true;
  scratchGroup.add(postBase);
  const postColumn = new THREE.Mesh(
    new THREE.CylinderGeometry(0.048, 0.050, 0.44, 24),
    new THREE.MeshStandardMaterial({ map: makeSisalDataTexture(), roughness: 0.94, metalness: 0.0 })
  );
  postColumn.position.y = 0.24; postColumn.castShadow = true; postColumn.receiveShadow = true;
  scratchGroup.add(postColumn);
  const postCap = new THREE.Mesh(
    new THREE.CylinderGeometry(0.056, 0.056, 0.022, 24),
    new THREE.MeshStandardMaterial({ color: "#cbbba6", roughness: 0.88 })
  );
  postCap.position.y = 0.47; postCap.castShadow = true;
  scratchGroup.add(postCap);
  scene.add(scratchGroup);

  // Interactive Rolling Yarn Ball Toy
  const toyGroup = new THREE.Group();
  const yarnBall = new THREE.Mesh(
    new THREE.SphereGeometry(0.044, 22, 16),
    new THREE.MeshStandardMaterial({ map: floorMats.rugTex, color: "#df6448", roughness: 0.92 })
  );
  yarnBall.castShadow = true; yarnBall.receiveShadow = true;
  toyGroup.add(yarnBall);
  const toyBell = new THREE.Mesh(
    new THREE.SphereGeometry(0.013, 12, 10),
    new THREE.MeshStandardMaterial({ color: "#f2c45a", roughness: 0.22, metalness: 0.84 })
  );
  toyBell.position.set(0.038, 0.016, 0);
  toyGroup.add(toyBell);
  toyGroup.visible = false;
  scene.add(toyGroup);

  // Subtle warm petting sparkles
  const sparks = [];
  const sparkGeo = new THREE.SphereGeometry(0.0045, 8, 8);
  const sparkMatBase = new THREE.MeshBasicMaterial({ color: "#ffd896", transparent: true, opacity: 0.9 });
  function spawnPetSpark(pt, count = 4) {
    for (let i = 0; i < count; i += 1) {
      const m = new THREE.Mesh(sparkGeo, sparkMatBase.clone());
      m.position.copy(pt).add(new THREE.Vector3((Math.random() - 0.5) * 0.05, 0.015 + Math.random() * 0.035, (Math.random() - 0.5) * 0.05));
      m.userData = { vy: 0.08 + Math.random() * 0.06, life: 0.78 };
      scene.add(m);
      sparks.push(m);
    }
  }

  // ── 4 Time-of-Day Presets synced to cat-core clock ──
  const TIMES = [
    { key: "morning",   preset: "daylight", label: "🌅 Morning",     hour: 8.5,  sunPos: [2.45, 1.55, 1.25], sunMul: 0.94, beamOff: [ 0.22,  0.14] },
    { key: "afternoon", preset: "daylight", label: "☀️ Afternoon",   hour: 13.5, sunPos: [2.05, 2.20, 1.15], sunMul: 1.00, beamOff: [ 0.06,  0.04] },
    { key: "golden",    preset: "golden",   label: "🌇 Golden Hour", hour: 17.5, sunPos: [2.85, 1.10, 0.85], sunMul: 1.00, beamOff: [-0.18,  0.08] },
    { key: "evening",   preset: "evening",  label: "🌙 Cozy Night",  hour: 21.5, sunPos: [1.55, 1.65, 1.25], sunMul: 1.00, beamOff: [ 0.00,  0.00] },
  ];
  let timeIdx = 1; // Start in crisp Afternoon daylight window

  let bodyMat = null, furShellSys = null, furCardMat = null;
  let irisLMat = null, irisRMat = null, corneaLMat = null, corneaRMat = null;
  let activeLightingPreset = shaders.LIGHTING_PRESETS.daylight;

  function applyTimeOfDay(idx, syncWasm = true) {
    timeIdx = ((idx % TIMES.length) + TIMES.length) % TIMES.length;
    const t = TIMES[timeIdx];
    const env = getStudioEnv(t.preset);
    scene.environment = env.envMap;
    activeLightingPreset = shaders.applyLightingPreset(
      scene,
      { sunLight, hemi, rimLight, faceFill, sunbeamMat },
      renderer,
      t.preset
    );
    sunLight.position.set(t.sunPos[0], t.sunPos[1], t.sunPos[2]);
    sunLight.intensity *= t.sunMul;
    document.getElementById("btn-time").textContent = t.label;
    if (corneaLMat) {
      const hadEnv = Boolean(corneaLMat.envMap);
      corneaLMat.envMap = env.eyeEnvMap;
      if (!hadEnv) corneaLMat.needsUpdate = true;
    }
    if (corneaRMat) {
      const hadEnv = Boolean(corneaRMat.envMap);
      corneaRMat.envMap = env.eyeEnvMap;
      if (!hadEnv) corneaRMat.needsUpdate = true;
    }
    if (syncWasm && wasm) wasm.cat_set_clock_hour(t.hour);
    syncShaderLightingUniforms();
  }

  function syncShaderLightingUniforms() {
    const sunDir = sunLight.position.clone().normalize();
    const rimDir = rimLight.position.clone().normalize();
    const bodySunCol = sunLight.color.clone().multiplyScalar(sunLight.intensity * 0.50);
    const furSunCol = sunLight.color.clone().multiplyScalar(sunLight.intensity * 0.92);
    const rimCol = rimLight.color.clone().multiplyScalar(rimLight.intensity * 0.85);
    const skyCol = hemi.color.clone().multiplyScalar(hemi.intensity * 2.15);
    const gndCol = hemi.groundColor.clone().multiplyScalar(hemi.intensity * 1.85);
    const irisKeyCol = sunLight.color.clone().multiplyScalar(sunLight.intensity * 0.44);
    const irisAmbCol = hemi.color.clone().lerp(hemi.groundColor, 0.40).multiplyScalar(hemi.intensity * 1.15);
    const lux = activeLightingPreset ? activeLightingPreset.lux : 0.88;

    if (bodyMat && bodyMat.userData.uniforms) {
      const u = bodyMat.userData.uniforms;
      u.uSunDir.value.copy(sunDir);
      u.uSunColor.value.copy(bodySunCol);
      u.uRimDir.value.copy(rimDir);
      u.uRimColor.value.copy(rimCol);
    }
    if (furShellSys) {
      const u = furShellSys.uniforms;
      u.uSunDir.value.copy(sunDir);
      u.uSunColor.value.copy(furSunCol);
      u.uSkyColor.value.copy(skyCol);
      u.uGroundColor.value.copy(gndCol);
    }
    if (furCardMat && furCardMat.userData.uniforms) {
      const u = furCardMat.userData.uniforms;
      u.uSunDir.value.copy(sunDir);
      u.uSunColor.value.copy(bodySunCol);
    }
    for (const im of [irisLMat, irisRMat]) {
      if (im && im.userData.uniforms) {
        const u = im.userData.uniforms;
        u.uKeyDirWorld.value.copy(sunDir);
        u.uKeyColor.value.copy(irisKeyCol);
        u.uAmbientColor.value.copy(irisAmbCol);
        u.uAmbientLux.value = lux;
      }
    }
  }

  // Cat root hierarchy: catGroup (position + pelvis yaw) -> catScaleRoot (uniform breed scale) -> glTF root
  const catGroup = new THREE.Group();
  catGroup.position.set(0.0, RUG_HEIGHT, 0.0);
  scene.add(catGroup);

  const catScaleRoot = new THREE.Group();
  catGroup.add(catScaleRoot);

  const CAM_MODES = ["🎥 Free 360°", "🎥 Head Macro", "🎥 Side Profile"];
  let camMode = 0;
  let camTween = null;
  let bones = {};

  function computeCamGoal(mode) {
    const p = catGroup.position;
    const yaw = catGroup.rotation.y;
    const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
    const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    if (mode === 0) {
      const tgt = new THREE.Vector3(p.x, p.y + 0.22, p.z);
      const pos = tgt.clone().addScaledVector(fwd, 0.94).addScaledVector(right, 0.62).add(new THREE.Vector3(0, 0.24, 0));
      return { pos, tgt };
    }
    if (mode === 1) {
      const headWorld = bones.Head ? bones.Head.getWorldPosition(new THREE.Vector3()) : p.clone().add(new THREE.Vector3(0, 0.35, 0.21));
      const tgt = headWorld.clone().addScaledVector(fwd, 0.030).add(new THREE.Vector3(0, -0.004, 0));
      const pos = tgt.clone().addScaledVector(fwd, 0.35).addScaledVector(right, 0.055).add(new THREE.Vector3(0, 0.015, 0));
      return { pos, tgt };
    }
    const tgt = new THREE.Vector3(p.x, p.y + 0.21, p.z);
    const pos = tgt.clone().addScaledVector(right, 1.02).addScaledVector(fwd, 0.14).add(new THREE.Vector3(0, 0.10, 0));
    return { pos, tgt };
  }

  function applyCam(mode, instant = false) {
    camMode = ((mode % CAM_MODES.length) + CAM_MODES.length) % CAM_MODES.length;
    document.getElementById("btn-cam").textContent = CAM_MODES[camMode];
    const g = computeCamGoal(camMode);
    if (instant) {
      camera.position.copy(g.pos);
      controls.target.copy(g.tgt);
      controls.update();
      camTween = null;
    } else {
      camTween = { t: 0, dur: 0.42, p0: camera.position.clone(), t0: controls.target.clone(), p1: g.pos, t1: g.tgt };
    }
  }
  applyCam(0, true);

  // ── Real Rust cat-core via wasm2js (100% CSP-native, ZERO fake JS mock!) ──
  const wasm = window.CatCoreWasm2Js;
  const brainMode = "rust-wasm2js";
  const dec = new TextDecoder("utf-8");
  function splitMs(ms) { return [ms >>> 0, Math.floor(ms / 4294967296) >>> 0]; }
  function readSnap() {
    const p = wasm.cat_snapshot_ptr();
    const l = wasm.cat_snapshot_len();
    if (!p || !l) return null;
    try {
      return JSON.parse(dec.decode(new Uint8Array(wasm.memory.buffer, p, l)));
    } catch (_e) {
      return null;
    }
  }

  let snap = null;
  let audio = null;
  let poseGraph = null;
  let bodyMesh = null, furCardsMesh = null, irisLMesh = null, irisRMesh = null;
  let lidMeshes = [], morphedMeshes = [];
  let actions = {};
  const coatCache = {}, irisCache = {}, lidMatCache = {};
  let currentBreedIdx = 0;

  // Live smooth breed morph + uniform scale + fur card zones interpolation
  const curMorphs = [0, 0, 1, 0], tgtMorphs = [0, 0, 1, 0];
  let curScale = 1.05, tgtScale = 1.05;
  const curCardZones = new THREE.Vector3(0.95, 0.96, 1.12), tgtCardZones = new THREE.Vector3(0.95, 0.96, 1.12);
  let curFurScale = 1.38, tgtFurScale = 1.38;

  // Interactive world state
  let feedModeWet = true; // alternates Wet Salmon <-> Crunchy Kibble
  let toyActive = false;
  let toyAngle = 0;
  let bowlFocusActive = false;
  let bowlFocusPos = new THREE.Vector3();
  let bowlActionTimer = 0;
  let manualLockTimer = 0;
  let pointerWorld = new THREE.Vector3(0, 0.28, 0.85);
  let prevPointerWorld = new THREE.Vector3(0, 0.28, 0.85);
  let pointerSpeed = 0;
  let pointerValid = false;
  let isPetDragging = false;
  let lastPetMoveMs = 0;
  let lastCoreTargetX = 0.5, lastCoreTargetY = 0.68;

  // Foot slip telemetry tracking
  const prevPawWorld = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  let hasPrevPaws = false;
  let lastFootSlipMm = 0;
  let totalAudioEventsSeen = 0;

  // Eye pivot compensation scratch vectors
  const _eyeDeltaL = new THREE.Vector3();
  const _eyeDeltaR = new THREE.Vector3();
  const _eyeRotDelta = new THREE.Vector3();
  const _eyeQDelta = new THREE.Quaternion();
  const _eyeRestQ = new THREE.Quaternion();

  function applyConcentricEyePivotCompensation() {
    if (!poseGraph) return;
    // Exact glTF -> Head-local delta: (-dx_g, +dz_g, +dy_g) for L; (+dx_g, +dz_g, +dy_g) for R
    let gx = 0, gy = 0, gz = 0;
    for (let m = 0; m < 4; m += 1) {
      const w = curMorphs[m] || 0;
      if (Math.abs(w) < 1e-5) continue;
      gx += w * MORPH_EYE_DELTAS_GLTF_L[m][0];
      gy += w * MORPH_EYE_DELTAS_GLTF_L[m][1];
      gz += w * MORPH_EYE_DELTAS_GLTF_L[m][2];
    }
    if (Math.abs(gx) + Math.abs(gy) + Math.abs(gz) < 1e-6) return;
    _eyeDeltaL.set(-gx, gz, gy);
    _eyeDeltaR.set(gx, gz, gy);

    const pairs = [
      ["Eye_L", _eyeDeltaL], ["Eye_R", _eyeDeltaR],
      ["Eyelid_Up_L", _eyeDeltaL], ["Eyelid_Up_R", _eyeDeltaR],
      ["Eyelid_Lo_L", _eyeDeltaL], ["Eyelid_Lo_R", _eyeDeltaR],
    ];
    for (let i = 0; i < pairs.length; i += 1) {
      const bName = pairs[i][0];
      const delta = pairs[i][1];
      const b = bones[bName];
      const bIdx = poseGraph.boneIndex[bName];
      if (!b || bIdx === undefined) continue;
      const q4 = bIdx * 4;
      _eyeRestQ.set(poseGraph._restQuat[q4], poseGraph._restQuat[q4 + 1], poseGraph._restQuat[q4 + 2], poseGraph._restQuat[q4 + 3]);
      // R_delta = q_current * inv(q_rest)
      _eyeQDelta.copy(b.quaternion).multiply(_eyeRestQ.conjugate());
      // Exact concentric pivot shift: bone_pos += (I - R_delta) * delta
      _eyeRotDelta.copy(delta).applyQuaternion(_eyeQDelta);
      b.position.x += delta.x - _eyeRotDelta.x;
      b.position.y += delta.y - _eyeRotDelta.y;
      b.position.z += delta.z - _eyeRotDelta.z;
    }
  }

  function unlockAudio() { if (audio) audio.unlock(); }

  function mapWorldToCoreNorm(wx, wz) {
    return [
      THREE.MathUtils.clamp(0.5 + wx / 1.8, 0.06, 0.94),
      THREE.MathUtils.clamp(0.65 + wz / 1.6, 0.14, 0.92),
    ];
  }

  function mapCoreNormToWorld(nx, ny) {
    const x = THREE.MathUtils.clamp((nx - 0.5) * 1.6, -1.10, 1.10);
    const z = THREE.MathUtils.clamp((ny - 0.65) * 1.4, -0.95, 0.95);
    return [x, z];
  }

  function showFloorRipple(pt) {
    clickRing.position.set(pt.x, (poseGraph ? poseGraph.sampleGroundY(pt.x, pt.z).y : RUG_HEIGHT) + 0.0025, pt.z);
    clickRing.scale.setScalar(0.5);
    clickRing.material.opacity = 0.92;
    clickRingLife = 1.0;
  }

  function clearToy() {
    toyActive = false;
    toyGroup.visible = false;
    document.getElementById("btn-toy").classList.remove("active");
    wasm.cat_set_toy(0, 0.5, 0.5, 0.0);
  }

  function doFeed(explicitKind = null) {
    unlockAudio();
    clearToy();
    manualLockTimer = 12.0;
    const isWet = explicitKind !== null ? (explicitKind === "wet") : feedModeWet;
    if (explicitKind === null) feedModeWet = !feedModeWet;
    wasm.cat_serve_food(isWet ? 0 : 1);
    foodMoundMat.color.set(isWet ? "#c46c44" : "#8b5e36");
    document.getElementById("btn-feed").querySelector("span").textContent = feedModeWet ? "🐟 Salmon" : "🥣 Kibble";

    const bx = FOOD_BOWL_POS.x, bz = FOOD_BOWL_POS.z;
    const toCat = new THREE.Vector3(catGroup.position.x - bx, 0, catGroup.position.z - bz);
    if (toCat.lengthSq() < 0.01) toCat.set(1, 0, 0.2);
    toCat.normalize();
    const sx = bx + toCat.x * 0.22;
    const sz = bz + toCat.z * 0.22;
    const faceYaw = Math.atan2(bx - sx, bz - sz);
    bowlFocusActive = true;
    bowlFocusPos.set(bx, 0.05, bz);
    bowlActionTimer = 6.5;
    if (poseGraph) {
      poseGraph.walkTo(sx, sz, { arrivalYaw: faceYaw, arrivalPosture: "Eat_Kibble", gazeSlot: "FoodWaterBowl" });
    }
    showToast(isWet ? "Served fresh wet salmon — heading to food bowl" : "Poured crunchy kibble — heading to food bowl");
  }

  function doWater() {
    unlockAudio();
    clearToy();
    manualLockTimer = 12.0;
    wasm.cat_refill_water();
    const bx = WATER_BOWL_POS.x, bz = WATER_BOWL_POS.z;
    const toCat = new THREE.Vector3(catGroup.position.x - bx, 0, catGroup.position.z - bz);
    if (toCat.lengthSq() < 0.01) toCat.set(-1, 0, 0.2);
    toCat.normalize();
    const sx = bx + toCat.x * 0.22;
    const sz = bz + toCat.z * 0.22;
    const faceYaw = Math.atan2(bx - sx, bz - sz);
    bowlFocusActive = true;
    bowlFocusPos.set(bx, 0.05, bz);
    bowlActionTimer = 6.5;
    if (poseGraph) {
      poseGraph.walkTo(sx, sz, { arrivalYaw: faceYaw, arrivalPosture: "Drink_Lap", gazeSlot: "FoodWaterBowl" });
    }
    showToast("Refreshed cool water — heading to water bowl");
  }

  function doPetButton() {
    unlockAudio();
    clearToy();
    bowlFocusActive = false;
    manualLockTimer = 6.0;
    wasm.cat_brush_stroke();
    wasm.cat_slow_blink();
    wasm.cat_set_pet_zone(1, 0.18, 0.9, 1);
    if (poseGraph) {
      poseGraph.triggerSlowBlink();
      if (poseGraph._posture === "Idle_Stand") poseGraph.requestPosture("Happy_Purr");
    }
    if (audio) audio.playVocal("TrillGreet", { intensity: 0.78 });
    const headPt = bones.Head ? bones.Head.getWorldPosition(new THREE.Vector3()) : catGroup.position.clone().add(new THREE.Vector3(0, 0.34, 0.18));
    spawnPetSpark(headPt, 6);
    showToast(BREEDS[currentBreedIdx].label + " slow-blinks and purrs warmly");
    setTimeout(() => { if (!isPetDragging) wasm.cat_set_pet_zone(0, 0, 0, 0); }, 1800);
  }

  function doToyToggle(forceState = null) {
    unlockAudio();
    bowlFocusActive = false;
    manualLockTimer = 0;
    const next = forceState !== null ? Boolean(forceState) : !toyActive;
    toyActive = next;
    toyGroup.visible = toyActive;
    document.getElementById("btn-toy").classList.toggle("active", toyActive);
    if (!toyActive) {
      wasm.cat_set_toy(0, 0.5, 0.5, 0.0);
      if (poseGraph) poseGraph.stopLocomotion();
      showToast("Put rolling yarn ball away");
    } else {
      if (poseGraph && poseGraph._posture !== "Idle_Stand") poseGraph.requestPosture("Idle_Stand");
      showToast("Rolling yarn ball — stalking & pouncing!");
    }
  }

  function doGroom() {
    unlockAudio();
    clearToy();
    bowlFocusActive = false;
    manualLockTimer = 14.0;
    wasm.cat_trigger_action(3);
    if (poseGraph) {
      poseGraph.stopLocomotion();
      poseGraph.requestPosture("Groom_Face");
    }
    if (audio) audio.playFoley("GroomLick", { intensity: 0.72 });
    showToast(BREEDS[currentBreedIdx].label + " pauses to groom its face");
  }

  const POSE_CYCLE = [
    { key: "Idle_Stand",   label: "🐾 Stand" },
    { key: "Sit_Alert",    label: "🐾 Sit" },
    { key: "Loaf_Rest",    label: "🐾 Loaf" },
    { key: "Sleep_Curl",   label: "🐾 Sleep" },
    { key: "Wake_Stretch", label: "🐾 Stretch" },
  ];
  let poseIdx = 0;

  function setPoseByIndex(idx) {
    unlockAudio();
    clearToy();
    bowlFocusActive = false;
    poseIdx = ((idx % POSE_CYCLE.length) + POSE_CYCLE.length) % POSE_CYCLE.length;
    const p = POSE_CYCLE[poseIdx];
    document.getElementById("btn-pose").querySelector("span").textContent = p.label;
    manualLockTimer = 24.0;
    if (p.key === "Wake_Stretch") wasm.cat_trigger_action(4);
    else if (p.key === "Sleep_Curl") wasm.cat_trigger_action(5);
    if (poseGraph) {
      poseGraph.stopLocomotion();
      poseGraph.requestPosture(p.key);
    }
    showToast("Posture: " + p.key.replace("_", " "));
  }

  function applyBreedShapeImmediate() {
    const b = BREEDS[currentBreedIdx];
    for (let i = 0; i < 4; i += 1) curMorphs[i] = tgtMorphs[i] = b.morphs[i];
    curScale = tgtScale = b.scale[0];
    curFurScale = tgtFurScale = b.fur;
    curCardZones.set(b.cards[0], b.cards[1], b.cards[2]);
    tgtCardZones.copy(curCardZones);
    catScaleRoot.scale.setScalar(curScale);
    for (let m = 0; m < morphedMeshes.length; m += 1) {
      const inf = morphedMeshes[m].morphTargetInfluences;
      if (inf) {
        for (let i = 0; i < 4; i += 1) inf[i] = curMorphs[i];
      }
    }
    if (furShellSys) furShellSys.uniforms.uFurScale.value = curFurScale;
    if (furCardMat && furCardMat.userData.uniforms) furCardMat.userData.uniforms.uCardZones.value.copy(curCardZones);
    if (poseGraph) poseGraph.setBreed(currentBreedIdx, [0, 0, 0, 0], curScale);
  }

  async function selectBreed(idx, silent = false, instantShape = false) {
    currentBreedIdx = ((idx % BREEDS.length) + BREEDS.length) % BREEDS.length;
    const b = BREEDS[currentBreedIdx];
    document.getElementById("breed-title").textContent = b.label;
    document.getElementById("build-pill").textContent = b.build;
    document.querySelectorAll(".breed-chip").forEach((el, i) => el.classList.toggle("active", i === currentBreedIdx));

    wasm.cat_set_breed(b.core);
    if (audio) audio.setBreed(b.core);

    if (!coatCache[b.id]) coatCache[b.id] = await loadImgTexture(COATS_B64[b.id], "image/jpeg", true, false, false);
    if (!irisCache[b.il]) irisCache[b.il] = await loadImgTexture(IRISES_B64[b.il], "image/jpeg", true, false, false);
    if (!irisCache[b.ir]) irisCache[b.ir] = await loadImgTexture(IRISES_B64[b.ir], "image/jpeg", true, false, false);
    if (!lidMatCache[b.id]) lidMatCache[b.id] = shaders.createEyelidMaterial(b.lid);

    const cTex = coatCache[b.id];
    if (bodyMesh && bodyMat) {
      bodyMat.map = cTex;
      if (bodyMat.sheenColor) bodyMat.sheenColor.set(b.sheen);
      if (bodyMat.userData.uniforms) {
        bodyMat.userData.uniforms.uEarMelanin.value = b.earMelanin;
        bodyMat.userData.uniforms.uNoseWetness.value = b.noseWet;
      }
    }
    if (furShellSys) furShellSys.setCoatTexture(cTex);
    if (furCardMat && furCardMat.userData.uniforms) {
      furCardMat.userData.uniforms.uCoatTex.value = cTex;
    }
    if (irisLMat) { irisLMat.map = irisCache[b.il]; }
    if (irisRMat) { irisRMat.map = irisCache[b.ir]; }
    for (let i = 0; i < lidMeshes.length; i += 1) {
      lidMeshes[i].material = lidMatCache[b.id];
    }

    for (let i = 0; i < 4; i += 1) tgtMorphs[i] = b.morphs[i];
    tgtScale = b.scale[0];
    tgtFurScale = b.fur;
    tgtCardZones.set(b.cards[0], b.cards[1], b.cards[2]);
    if (poseGraph) poseGraph.setBreed(currentBreedIdx, [0, 0, 0, 0], tgtScale);
    if (instantShape) applyBreedShapeImmediate();
    if (!silent) showToast(b.label + " — " + b.sub);
  }

  // Build 9 breed pills
  const breedBar = document.getElementById("breed-bar");
  BREEDS.forEach((b, i) => {
    const btn = document.createElement("button");
    btn.className = "breed-chip" + (i === 0 ? " active" : "");
    btn.textContent = b.label;
    btn.addEventListener("click", () => selectBreed(i));
    breedBar.appendChild(btn);
  });

  // ── 10-Zone Orbit-Locking Drag-Petting + Floor Call Raycasting ──
  const raycaster = new THREE.Raycaster();
  const pointerNdc = new THREE.Vector2();
  const gazePlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.25);
  let downPos = null;
  const petZonePill = document.getElementById("pet-zone-pill");

  function setPointerNdcFromEvent(e) {
    const rect = canvas.getBoundingClientRect();
    pointerNdc.x = ((e.clientX - rect.left) / Math.max(1, rect.width)) * 2 - 1;
    pointerNdc.y = -((e.clientY - rect.top) / Math.max(1, rect.height)) * 2 + 1;
  }

  function extractBoneFromSkinnedHit(hit) {
    if (!hit || !hit.object || !hit.object.isSkinnedMesh || !hit.face || !hit.object.skeleton) return "";
    const geom = hit.object.geometry;
    const si = geom.attributes.skinIndex;
    const sw = geom.attributes.skinWeight;
    if (!si || !sw) return "";
    const vIdx = hit.face.a;
    let bestW = -1, bestBoneIdx = 0;
    for (let k = 0; k < 4; k += 1) {
      const w = k === 0 ? sw.getX(vIdx) : k === 1 ? sw.getY(vIdx) : k === 2 ? sw.getZ(vIdx) : sw.getW(vIdx);
      if (w > bestW) {
        bestW = w;
        bestBoneIdx = k === 0 ? si.getX(vIdx) : k === 1 ? si.getY(vIdx) : k === 2 ? si.getZ(vIdx) : si.getW(vIdx);
      }
    }
    const skBone = hit.object.skeleton.bones[Math.round(bestBoneIdx)];
    return skBone ? skBone.name : "";
  }

  function buildPetHitInfo(hit) {
    const worldNormal = new THREE.Vector3(0, 1, 0);
    if (hit.face && hit.face.normal) {
      worldNormal.copy(hit.face.normal).transformDirection(hit.object.matrixWorld).normalize();
    }
    return {
      boneName: extractBoneFromSkinnedHit(hit),
      worldPoint: hit.point,
      worldNormal,
    };
  }

  function updatePetZoneBadge(zoneName, overstimStage, active) {
    if (!active) {
      petZonePill.classList.remove("show");
      return;
    }
    const cueMap = {
      Chin: "Chin · Blissful lean-in",
      Cheek: "Cheek · Scent rubbing",
      Forehead: "Forehead · Soft squint",
      NeckChest: "Chest ruff · Purring",
      Back: "Back · Smooth stroke",
      TailBase: "Tail base · Elevator butt!",
      Belly: "Belly · Careful trap!",
      Paws: "Paws · Sensitive!",
      Ears: "Ears · Flicking!",
      TailShaft: "Tail · Ticklish!",
    };
    const warnTxt = overstimStage >= 4 ? " · Overstimulated!" : overstimStage >= 2 ? " · Tail flicking" : "";
    petZonePill.textContent = (cueMap[zoneName] || zoneName) + warnTxt;
    petZonePill.classList.toggle("warn", overstimStage >= 3 || zoneName === "Belly" || zoneName === "Paws");
    petZonePill.classList.add("show");
  }

  canvas.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || !poseGraph) return;
    unlockAudio();
    downPos = { x: e.clientX, y: e.clientY };
    setPointerNdcFromEvent(e);
    raycaster.setFromCamera(pointerNdc, camera);
    if (bodyMesh) {
      const catHits = raycaster.intersectObject(bodyMesh, false);
      if (catHits.length > 0) {
        const hitInfo = buildPetHitInfo(catHits[0]);
        const res = poseGraph.beginCatDrag(hitInfo);
        if (res.lockOrbit) {
          isPetDragging = true;
          controls.enabled = false;
          canvas.classList.add("petting");
          lastPetMoveMs = performance.now();
          wasm.cat_set_pet_zone(res.zone.code, 0.16, 0.85, 1);
          wasm.cat_set_pointer_3d(catHits[0].point.x, catHits[0].point.y, catHits[0].point.z, 1);
          updatePetZoneBadge(res.zone.name, poseGraph._overstimStage, true);
          spawnPetSpark(catHits[0].point, 4);
        }
      }
    }
  });

  window.addEventListener("pointermove", (e) => {
    setPointerNdcFromEvent(e);
    raycaster.setFromCamera(pointerNdc, camera);

    const hitPt = new THREE.Vector3();
    if (raycaster.ray.intersectPlane(gazePlane, hitPt)) {
      const d = hitPt.distanceTo(prevPointerWorld);
      pointerSpeed = THREE.MathUtils.lerp(pointerSpeed, Math.min(d * 25.0, 2.5), 0.35);
      prevPointerWorld.copy(pointerWorld);
      pointerWorld.copy(hitPt);
      pointerValid = true;
      wasm.cat_set_pointer_3d(hitPt.x, hitPt.y, hitPt.z, 1);
    }

    if (isPetDragging && poseGraph && bodyMesh) {
      const now = performance.now();
      const dt = Math.max(0.006, Math.min(0.06, (now - lastPetMoveMs) / 1000));
      lastPetMoveMs = now;
      const catHits = raycaster.intersectObject(bodyMesh, false);
      if (catHits.length > 0) {
        const hitInfo = buildPetHitInfo(catHits[0]);
        const mv = poseGraph.moveCatDrag(hitInfo, dt);
        if (mv) {
          wasm.cat_set_pet_zone(mv.zone, mv.strokeSpeed, mv.grainAlign, 1);
          updatePetZoneBadge(mv.zoneName, mv.overstimStage, true);
          if (Math.random() < 0.25) spawnPetSpark(catHits[0].point, 2);
        }
      }
    }
  });

  function finishPetDrag() {
    if (!isPetDragging) return;
    isPetDragging = false;
    controls.enabled = true;
    canvas.classList.remove("petting");
    if (poseGraph) poseGraph.endCatDrag();
    wasm.cat_set_pet_zone(0, 0, 0, 0);
    updatePetZoneBadge("", 0, false);
  }

  window.addEventListener("pointercancel", finishPetDrag);
  canvas.addEventListener("pointerup", (e) => {
    if (e.button !== 0) return;
    const wasPetting = isPetDragging;
    finishPetDrag();
    if (!downPos) return;
    const travel = Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y);
    downPos = null;
    if (wasPetting || travel > 6 || !poseGraph) return;

    setPointerNdcFromEvent(e);
    raycaster.setFromCamera(pointerNdc, camera);
    const floorHits = raycaster.intersectObjects([floorMesh, studioMat], false);
    if (floorHits.length > 0) {
      const pt = floorHits[0].point.clone();
      const r = Math.hypot(pt.x, pt.z);
      if (r > 1.35) { pt.x *= 1.35 / r; pt.z *= 1.35 / r; }
      clearToy();
      bowlFocusActive = false;
      manualLockTimer = 14.0;
      const [nx, ny] = mapWorldToCoreNorm(pt.x, pt.z);
      wasm.cat_call_to(nx, ny);
      poseGraph.walkTo(pt.x, pt.z, { gazeSlot: "MotionTransient" });
      showFloorRipple(pt);
      showToast("Calling " + BREEDS[currentBreedIdx].label + " over");
    }
  });

  // UI Buttons & Keyboard shortcuts
  document.getElementById("btn-feed").addEventListener("click", () => doFeed());
  document.getElementById("btn-water").addEventListener("click", doWater);
  document.getElementById("btn-pet").addEventListener("click", doPetButton);
  document.getElementById("btn-toy").addEventListener("click", () => doToyToggle());
  document.getElementById("btn-groom").addEventListener("click", doGroom);
  document.getElementById("btn-pose").addEventListener("click", () => setPoseByIndex(poseIdx + 1));
  document.getElementById("btn-cam").addEventListener("click", () => applyCam(camMode + 1));
  document.getElementById("btn-time").addEventListener("click", () => applyTimeOfDay(timeIdx + 1, true));
  document.getElementById("btn-sound").addEventListener("click", () => {
    if (!audio) return;
    audio.unlock();
    const nextMuted = !audio.isMuted();
    audio.setMuted(nextMuted);
    document.getElementById("btn-sound").textContent = nextMuted ? "🔇 Sound" : "🔊 Purr";
    document.getElementById("btn-sound").classList.toggle("active", !nextMuted);
  });

  window.addEventListener("keydown", (e) => {
    if (e.repeat) return;
    const k = e.key.toLowerCase();
    if (k >= "1" && k <= "9") { selectBreed(parseInt(k, 10) - 1); return; }
    if (k === "f") doFeed();
    else if (k === "w") doWater();
    else if (k === "p") doPetButton();
    else if (k === "y") doToyToggle();
    else if (k === "g") doGroom();
    else if (k === "s") setPoseByIndex(poseIdx + 1);
    else if (k === "t") applyTimeOfDay(timeIdx + 1, true);
    else if (k === "c") applyCam(camMode + 1);
  });

  // ── Main Per-Frame Simulation & 7-Stage Layered Pose Evaluation ──
  let loopPaused = false;
  let hudAcc = 0;

  function formatMoodLabel(pgState, snapObj) {
    if (pgState.overstimStage >= 5) return "Hissing / Space!";
    if (pgState.overstimStage >= 3) return "Tail Lashing";
    if (pgState.petZone !== "None" && isPetDragging) return "Purring (" + pgState.petZone + ")";
    if (toyActive) return "Stalking Toy";
    if (pgState.posture === "Eat_Kibble") return "Eating";
    if (pgState.posture === "Drink_Lap") return "Drinking";
    if (pgState.posture === "Groom_Face") return "Grooming";
    if (pgState.posture === "Sleep_Curl") return "Sunbeam Nap";
    if (pgState.posture === "Loaf_Rest") return "Loafing";
    if (pgState.posture === "Sit_Alert") return "Sitting Alert";
    if (pgState.posture === "Wake_Stretch") return "Stretching";
    if (pgState.locoState === "TURN_CASCADE") return "C-Spine Turn";
    if (pgState.speed > 0.03) return "Walking (" + BREEDS[currentBreedIdx].walk.replace("Walk_", "") + ")";
    if (snapObj && snapObj.cat && snapObj.cat.sulk_timer_s > 0.2) return "Cooling Off";
    return "Alert & Curious";
  }

  function stepWorld(dtRaw) {
    const dt = THREE.MathUtils.clamp(Number(dtRaw) || 0.016, 0.001, 0.05);

    // 1. Smoothly interpolate 4 breed morphs, uniform scale, fur length & card zones
    const mRate = Math.min(1.0, dt * 7.0);
    for (let i = 0; i < 4; i += 1) curMorphs[i] += (tgtMorphs[i] - curMorphs[i]) * mRate;
    curScale += (tgtScale - curScale) * mRate;
    curFurScale += (tgtFurScale - curFurScale) * mRate;
    curCardZones.lerp(tgtCardZones, mRate);
    catScaleRoot.scale.setScalar(curScale);
    for (let m = 0; m < morphedMeshes.length; m += 1) {
      const inf = morphedMeshes[m].morphTargetInfluences;
      if (inf) {
        for (let i = 0; i < 4; i += 1) inf[i] = curMorphs[i];
      }
    }
    if (furShellSys) furShellSys.uniforms.uFurScale.value = curFurScale;
    if (furCardMat && furCardMat.userData.uniforms) furCardMat.userData.uniforms.uCardZones.value.copy(curCardZones);

    // 2. Step 100% real Rust cat-core at 60 Hz & drain audio_v4 ring buffer!
    wasm.cat_step(dt);
    snap = readSnap();
    if (snap && audio) {
      const drained = audio.update(snap, dt);
      totalAudioEventsSeen += drained;
      // Spatialize audio relative to camera
      const pan = THREE.MathUtils.clamp((catGroup.position.x - camera.position.x) * 0.45, -0.75, 0.75);
      audio.setSpatial(pan, camera.position.distanceTo(catGroup.position));
    }
    const audioSync = audio ? audio.getVisualSync() : null;

    // 3. Sync live environment props from cat-core snapshot (bowls, sunbeam, slow-blink cue)
    if (snap) {
      if (snap.room) {
        const ff = THREE.MathUtils.clamp(snap.room.food_fill || 0, 0, 1);
        foodMound.visible = ff > 0.02;
        foodMound.scale.set(0.88 + 0.14 * ff, 0.12 + 0.28 * ff, 0.88 + 0.14 * ff);
        const wf = THREE.MathUtils.clamp(snap.room.water_fill || 0, 0, 1);
        waterDisc.visible = wf > 0.02;
        waterDisc.position.y = 0.012 + 0.024 * wf;
      }
      if (snap.time) {
        const tInfo = TIMES[timeIdx];
        const sx = (snap.time.sunbeam_x - 0.5) * 1.35 + tInfo.beamOff[0];
        const sz = (snap.time.sunbeam_y - 0.68) * 1.25 + tInfo.beamOff[1];
        sunbeamMesh.position.set(sx, RUG_HEIGHT + 0.0014, sz);
        const warmth = THREE.MathUtils.clamp(snap.time.sunbeam_warmth || 0, 0, 1);
        sunbeamMat.opacity = tInfo.preset === "evening" ? 0.0 : Math.max(0.14, warmth * 0.46);
      }
      if (snap.cat && poseGraph) {
        if (snap.cat.blink_mode === "SlowBlink" && poseGraph._blinkPhase <= 0 && poseGraph._posture !== "Sleep_Curl") {
          poseGraph.triggerSlowBlink();
        }
        // Mirror autonomous cat-core destination shifts when user isn't locking pose/macro
        if (manualLockTimer <= 0 && !toyActive && !isPetDragging && camMode !== 1) {
          const tx = snap.cat.target_x, ty = snap.cat.target_y;
          if (Math.hypot(tx - lastCoreTargetX, ty - lastCoreTargetY) > 0.06) {
            lastCoreTargetX = tx;
            lastCoreTargetY = ty;
            const [wx, wz] = mapCoreNormToWorld(tx, ty);
            poseGraph.walkTo(wx, wz, { caution: 0.22 });
          }
        }
      }
    }

    if (manualLockTimer > 0) manualLockTimer = Math.max(0, manualLockTimer - dt);
    if (bowlActionTimer > 0) {
      bowlActionTimer = Math.max(0, bowlActionTimer - dt);
      if (bowlActionTimer <= 0 && bowlFocusActive) {
        bowlFocusActive = false;
        if (poseGraph && (poseGraph._posture === "Eat_Kibble" || poseGraph._posture === "Drink_Lap")) {
          poseGraph.requestPosture("Idle_Stand");
        }
      }
    }

    // 4. Interactive rolling yarn ball physics & cat chase/pounce
    if (toyActive && poseGraph) {
      toyAngle += dt * 1.25;
      const tx = Math.cos(toyAngle) * 0.68;
      const tz = Math.sin(toyAngle * 0.84) * 0.56;
      const bounce = Math.abs(Math.sin(toyAngle * 2.8)) * 0.036;
      toyGroup.position.set(tx, RUG_HEIGHT + 0.044 + bounce, tz);
      toyGroup.rotation.x += dt * 4.2;
      toyGroup.rotation.z -= dt * 3.1;
      const [tnx, tny] = mapWorldToCoreNorm(tx, tz);
      wasm.cat_set_toy(1, tnx, tny, 0.72);
      const dToy = Math.hypot(tx - catGroup.position.x, tz - catGroup.position.z);
      if (dToy > 0.26) {
        if (poseGraph._posture === "Play_Pounce") poseGraph.requestPosture("Idle_Stand");
        poseGraph.walkTo(tx * 0.86, tz * 0.86, { gazeSlot: "ActiveToy", caution: 0.05 });
      } else if (poseGraph._posture === "Idle_Stand" && poseGraph._speedSpring.pos < 0.14) {
        poseGraph.requestPosture("Play_Pounce");
      }
    }

    // 5. Evaluate 7-Stage Layered Pose Graph (45 bones, 19 clips, causal Eye->Head->Chest->Pelvis!)
    pointerSpeed *= Math.exp(-dt * 8.0);
    if (poseGraph) {
      const baseLux = activeLightingPreset ? activeLightingPreset.lux : 0.88;
      // Indoor window ambient lux maps daylight to crisp feline almond (~0.36) and evening to wide round (~0.84)
      const indoorLux = baseLux > 0.70 ? 0.62 : (baseLux > 0.35 ? 0.44 : 0.12);
      const lux = snap && snap.time && Number.isFinite(snap.time.ambient_lux)
        ? Math.max(0.10, Math.min(0.85, indoorLux * 0.80 + snap.time.ambient_lux * 0.20))
        : indoorLux;

      poseGraph.update(dt, {
        snapshot: snap,
        audioSync,
        ambientLux: lux,
        cameraPos: camera.position,
        pointerValid,
        pointerWorld,
        pointerSpeed,
        toyActive,
        toyPos: toyActive ? toyGroup.position : null,
        bowlActive: bowlFocusActive,
        bowlPos: bowlFocusActive ? bowlFocusPos : null,
      });

      const rt = poseGraph.getRootTransform();
      catGroup.position.copy(rt.position);
      catGroup.rotation.y = rt.yaw;

      // Exact concentric morph eye/eyelid pivot compensation (0.000 mm pop-out!)
      applyConcentricEyePivotCompensation();

      // Update world matrices once so bone world positions & contact AO are 100% current!
      catGroup.updateMatrixWorld(true);

      // Exact paw-floor anti-clipping guard (guarantees 0.000 mm floor clipping on EVERY walk, turn, sit, loaf & sleep!)
      const pawBones = [bones.ForeDigits_L, bones.ForeDigits_R, bones.HindDigits_L, bones.HindDigits_R, bones.Belly_Pouch];
      const _tmpPaw = new THREE.Vector3();
      let minPawWorldY = Infinity;
      for (let i = 0; i < 4; i += 1) {
        if (pawBones[i]) {
          pawBones[i].getWorldPosition(_tmpPaw);
          if (_tmpPaw.y < minPawWorldY) minPawWorldY = _tmpPaw.y;
        }
      }
      const floorClampTarget = rt.position.y + 0.0015;
      if (Number.isFinite(minPawWorldY) && minPawWorldY < floorClampTarget) {
        catGroup.position.y += (floorClampTarget - minPawWorldY);
        catGroup.updateMatrixWorld(true);
      }

      // Refresh live 5-point floor contact AO directly from posed paw/belly bone world positions
      const liveContacts = poseGraph.getContactPoints();
      let maxSlipMm = 0;
      for (let i = 0; i < 5; i += 1) {
        const pb = pawBones[i];
        if (pb) {
          const wp = pb.getWorldPosition(new THREE.Vector3());
          liveContacts[i].set(wp.x, wp.y, wp.z, (i < 4 ? 0.025 : 0.095) * curScale);
          if (i < 4) {
            if (hasPrevPaws && wp.y < (rt.position.y + 0.028)) {
              const slip = Math.hypot(wp.x - prevPawWorld[i].x, wp.z - prevPawWorld[i].z) * 1000.0;
              if (slip > maxSlipMm) maxSlipMm = slip;
            }
            prevPawWorld[i].copy(wp);
          }
        }
      }
      hasPrevPaws = true;
      lastFootSlipMm = maxSlipMm;
      floorMats.updateContactPoints(liveContacts);

      // Sync ALL shader uniforms from pose graph + cat-core snapshot!
      const uState = poseGraph.getShaderUniformState();
      const coreRipple = snap && snap.cat ? Math.max(snap.cat.skin_ripple || 0, snap.cat.back_skin_ripple || 0) : 0;
      const rippleAmp = Math.max(uState.skinRippleAmp, coreRipple);

      if (bodyMat && bodyMat.userData.uniforms) {
        bodyMat.userData.uniforms.uSkinRipple.value.set(rippleAmp, uState.skinRipplePhase);
      }
      if (furShellSys) {
        furShellSys.syncFromPoseState(uState);
        // Capcom RE:2023 tip-first LOD by camera distance
        const camD = camera.position.distanceTo(catGroup.position);
        const lodFrac = THREE.MathUtils.clamp(1.25 - (camD - 0.65) * 0.25, 0.50, 1.0);
        furShellSys.setShellLod(lodFrac);
      }
      if (furCardMat && furCardMat.userData.uniforms) {
        furCardMat.userData.uniforms.uTurnInertia.value.copy(uState.turnInertiaWorld);
        furCardMat.userData.uniforms.uFloorY.value = uState.floorY;
        furCardMat.userData.uniforms.uTailPuff.value = uState.tailPuff;
      }
      for (const im of [irisLMat, irisRMat]) {
        if (im && im.userData.uniforms) {
          im.userData.uniforms.uPupilDilation.value = uState.pupilDilation;
          im.userData.uniforms.uLidUpper.value = uState.lidUpper;
          im.userData.uniforms.uLidLower.value = uState.lidLower;
          im.userData.uniforms.uAmbientLux.value = lux;
        }
      }
      for (const cm of [corneaLMat, corneaRMat]) {
        if (cm && cm.userData.uniforms) {
          cm.userData.uniforms.uLidUpper.value = uState.lidUpper;
          cm.userData.uniforms.uLidLower.value = uState.lidLower;
        }
      }

      // Throttled HUD updates
      hudAcc += dt;
      if (hudAcc >= 0.16 && snap) {
        hudAcc = 0;
        const fedPct = Math.round((1 - (snap.drives.hunger || 0)) * 100);
        const watPct = Math.round((1 - (snap.drives.thirst || 0)) * 100);
        const truPct = Math.round((snap.drives.trust || 0) * 100);
        document.getElementById("bar-fed").style.width = Math.max(4, Math.min(100, fedPct)) + "%";
        document.getElementById("bar-water").style.width = Math.max(4, Math.min(100, watPct)) + "%";
        document.getElementById("bar-trust").style.width = Math.max(4, Math.min(100, truPct)) + "%";
        const pgD = poseGraph.getDebugState();
        document.getElementById("mood-badge").textContent = formatMoodLabel(pgD, snap);
        document.getElementById("state-dot").classList.toggle("warn", pgD.overstimStage >= 3);
      }
    }

    // 6. Animate click ripple & warm pet sparkles
    if (clickRingLife > 0) {
      clickRingLife = Math.max(0, clickRingLife - dt * 1.45);
      clickRing.scale.setScalar(0.55 + (1.0 - clickRingLife) * 1.65);
      clickRing.material.opacity = clickRingLife * 0.85;
    }
    for (let i = sparks.length - 1; i >= 0; i -= 1) {
      const s = sparks[i];
      s.userData.life -= dt;
      s.position.y += s.userData.vy * dt;
      s.material.opacity = Math.max(0, s.userData.life);
      if (s.userData.life <= 0) {
        scene.remove(s);
        s.material.dispose();
        sparks.splice(i, 1);
      }
    }

    // 7. Camera tween & OrbitControls damping
    if (camTween) {
      camTween.t += dt / camTween.dur;
      const u = THREE.MathUtils.clamp(camTween.t, 0, 1);
      const s = u * u * (3 - 2 * u);
      camera.position.lerpVectors(camTween.p0, camTween.p1, s);
      controls.target.lerpVectors(camTween.t0, camTween.t1, s);
      if (u >= 1) camTween = null;
    }
    controls.update();
  }

  let lastT = performance.now();
  let rafId = 0;
  function animate() {
    if (loopPaused) { rafId = 0; return; }
    rafId = requestAnimationFrame(animate);
    const now = performance.now();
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

  function collectDebugState() {
    const pg = poseGraph ? poseGraph.getDebugState() : {};
    const pawNames = [["FL", "ForeDigits_L"], ["FR", "ForeDigits_R"], ["BL", "HindDigits_L"], ["BR", "HindDigits_R"]];
    const pawWorldY = {};
    let minPawY = Infinity, maxPawY = -Infinity;
    const tmpV = new THREE.Vector3();
    for (let i = 0; i < pawNames.length; i += 1) {
      const b = bones[pawNames[i][1]];
      if (b) {
        b.getWorldPosition(tmpV);
        pawWorldY[pawNames[i][0]] = Number(tmpV.y.toFixed(5));
        if (tmpV.y < minPawY) minPawY = tmpV.y;
        if (tmpV.y > maxPawY) maxPawY = tmpV.y;
      }
    }
    let bellyY = 0;
    if (bones.Belly_Pouch) {
      bones.Belly_Pouch.getWorldPosition(tmpV);
      bellyY = Number(tmpV.y.toFixed(5));
    }
    const earDiffDeg = pg.earL && pg.earR
      ? Math.hypot(pg.earL.swivel - pg.earR.swivel, pg.earL.pitch - pg.earR.pitch, pg.earL.splay - pg.earR.splay)
      : 0;
    const audioStats = audio ? audio.getStats() : null;
    return {
      breed: BREEDS[currentBreedIdx].id,
      breedIdx: currentBreedIdx,
      brainMode,
      boneCount: Object.keys(bones).length,
      clipCount: Object.keys(actions).length,
      morphedCount: morphedMeshes.length,
      activeClip: pg.activeClip || "",
      posture: pg.posture || "",
      locoState: pg.locoState || "",
      steerRegime: pg.steerRegime || "",
      pos: pg.pos || catGroup.position.toArray(),
      yaw: pg.yaw || 0,
      speed: pg.speed || 0,
      gaitPhase: pg.gaitPhase || 0,
      pawWorldY: Object.assign(pawWorldY, {
        minPawY: Number.isFinite(minPawY) ? Number(minPawY.toFixed(5)) : 0,
        maxPawY: Number.isFinite(maxPawY) ? Number(maxPawY.toFixed(5)) : 0,
        bellyY,
      }),
      footSlipMmPerFrame: Number(lastFootSlipMm.toFixed(3)),
      eyeYawWorld: pg.eyeYawWorld || 0,
      headYawWorld: pg.headYawWorld || 0,
      chestYawWorld: pg.chestYawWorld || 0,
      pelvisYawWorld: pg.pelvisYawWorld || 0,
      spineYawRad: pg.spineYawRad || 0,
      bankAngleRad: pg.bankAngleRad || 0,
      eyeLocalYawL: pg.eyeLocalYawL || 0,
      eyeLocalYawR: pg.eyeLocalYawR || 0,
      eyeLocalPitch: pg.eyeLocalPitch || 0,
      lidUpperDeg: Number(((pg.lidUpperRad || 0) * 180 / Math.PI).toFixed(2)),
      lidLowerDeg: Number(((pg.lidLowerRad || 0) * 180 / Math.PI).toFixed(2)),
      lidOpenNorm: pg.lidOpenNorm !== undefined ? pg.lidOpenNorm : 1,
      pupilDilation: pg.pupilDilation || 0,
      earL: pg.earL || null,
      earR: pg.earR || null,
      earDiffDeg: Number(earDiffDeg.toFixed(2)),
      tailMinWorldY: pg.tailMinWorldY || 0,
      tailPuff: pg.tailPuff || 0,
      jawOpen: pg.jawOpen || 0,
      overstimStage: pg.overstimStage || 0,
      stimLoad: Number((pg.stimLoad || 0).toFixed(3)),
      coreOverstimStage: snap && snap.cat ? snap.cat.overstim_stage : 0,
      sulkTimerS: snap && snap.cat ? snap.cat.sulk_timer_s : 0,
      petZone: pg.petZone || "None",
      warningCue: pg.warningCue || "",
      audioEventCount: totalAudioEventsSeen,
      audioDrainedCount: audioStats ? audioStats.drainedCount : 0,
      foodFill: snap && snap.room ? snap.room.food_fill : 0,
      waterFill: snap && snap.room ? snap.room.water_fill : 0,
      sunbeamPos: sunbeamMesh.position.toArray(),
      timeIdx,
      localHour: snap && snap.time ? snap.time.local_hour : 0,
    };
  }

  async function init() {
    try {
      setProgress(22, "Decompressing 45-bone v4 rig, combed fur maps & textures...");
      const [catGlbBytes, flowLenTex, rootAoTex, clumpNrmTex, furCardTex, coat0, iris0] = await Promise.all([
        gunzipB64(CAT_GLB_GZ_B64),
        loadImgTexture(FLOW_LEN_B64, "image/png", false, false, false),
        loadImgTexture(ROOT_AO_B64, "image/jpeg", false, false, false),
        loadImgTexture(CLUMP_NRM_B64, "image/jpeg", false, false, false),
        loadImgTexture(FUR_CARD_B64, "image/png", false, false, false),
        loadImgTexture(COATS_B64[BREEDS[0].id], "image/jpeg", true, false, false),
        loadImgTexture(IRISES_B64[BREEDS[0].il], "image/jpeg", true, false, false),
      ]);
      coatCache[BREEDS[0].id] = coat0;
      irisCache[BREEDS[0].il] = iris0;
      lidMatCache[BREEDS[0].id] = shaders.createEyelidMaterial(BREEDS[0].lid);

      setProgress(52, "Booting real Rust cat-core (wasm2js) & audio_v4...");
      const [lo, hi] = splitMs(Date.now());
      const initRc = wasm.cat_init(BREEDS[0].core, lo, hi, -new Date().getTimezoneOffset(), 4242);
      if (initRc !== 0) throw new Error("cat_init failed with status " + initRc);
      wasm.cat_set_clock_hour(TIMES[timeIdx].hour);
      snap = readSnap();

      audio = window.createCatAudioV4({ breed: BREEDS[0].core, muted: true, recordLog: true });

      setProgress(68, "Building 45-bone rig, Jimenez eyes & dual-lobe combed fur...");
      const loader = new GLTFLoader();
      const catGltf = await new Promise((res, rej) => loader.parse(catGlbBytes.buffer, "", res, rej));
      const root = catGltf.scene;
      catScaleRoot.add(root);

      const env0 = getStudioEnv("daylight");
      const eyeRimMat = shaders.createEyeRimMaterial({ color: "#1c130f" });
      const whiskerMat = shaders.createWhiskerMaterial({ color: "#fbf7f0" });

      root.traverse((obj) => {
        if (obj.isBone) bones[obj.name] = obj;
        if (!obj.isMesh) return;
        obj.frustumCulled = false;
        if (obj.morphTargetInfluences && obj.morphTargetInfluences.length >= 4) {
          morphedMeshes.push(obj);
        }
        const n = obj.name;
        if (n === "Cat_Body") {
          bodyMesh = obj;
          obj.castShadow = true;
          // Baked Cycles root AO handles smooth fur self-shadowing (avoids shadow-map acne speckles on muzzle/shins!)
          obj.receiveShadow = false;
          const attrKey = Object.keys(obj.geometry.attributes).find((k) => k.toLowerCase().includes("furattr")) || "_FURATTR";
          const hasFurAttr = Boolean(obj.geometry.attributes[attrKey]);
          bodyMat = shaders.createBodyMaterial({
            coatTex: coat0,
            rootAoTex,
            clumpNrmTex,
            sheenColor: BREEDS[0].sheen,
            earMelanin: BREEDS[0].earMelanin,
            noseWetness: BREEDS[0].noseWet,
            attrKey,
            hasFurAttr,
          });
          obj.material = bodyMat;
        } else if (n === "Cat_FurCards") {
          furCardsMesh = obj;
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 3;
          const coatUvKey = obj.geometry.attributes.uv1 ? "uv1" : (obj.geometry.attributes.uv2 ? "uv2" : "uv");
          const zoneKey = Object.keys(obj.geometry.attributes).find((k) => k.toLowerCase().includes("cardzone")) || null;
          furCardMat = shaders.createFurCardMaterial({
            furCardAtlasTex: furCardTex,
            coatTex: coat0,
            rootAoTex,
            cardZones: curCardZones,
            coatUvKey,
            zoneKey,
            useCutoutPass: false,
            isSoftwareGl,
          });
          obj.material = furCardMat;
        } else if (n === "CatEye_Iris_L" || n === "CatEye_Iris_R") {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 4;
          const im = shaders.createIrisMaterial(iris0, { flipIrisY: -1.0 });
          obj.material = im;
          if (n === "CatEye_Iris_L") { irisLMesh = obj; irisLMat = im; }
          else { irisRMesh = obj; irisRMat = im; }
        } else if (n === "CatEye_Cornea_L" || n === "CatEye_Cornea_R") {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 6;
          const cm = shaders.createCorneaMaterial({ eyeEnvMap: env0.eyeEnvMap, flipIrisY: -1.0 });
          obj.material = cm;
          if (n === "CatEye_Cornea_L") corneaLMat = cm;
          else corneaRMat = cm;
        } else if (n.includes("EyeRim")) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 5;
          obj.material = eyeRimMat;
        } else if (n.includes("Eyelid")) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 7;
          obj.material = lidMatCache[BREEDS[0].id];
          lidMeshes.push(obj);
        } else if (n.includes("Whisker")) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 8;
          obj.material = whiskerMat;
        }
      });

      // Combed dual-lobe volumetric fur shells (3 shells software GL, 12 shells GPU)
      if (bodyMesh && bodyMesh.isSkinnedMesh) {
        furShellSys = shaders.createFurShellSystem(bodyMesh, {
          coatTex: coat0,
          flowLenTex,
          rootAoTex,
          furScale: BREEDS[0].fur,
          shellCount: isSoftwareGl ? 3 : 12,
          isSoftwareGl,
        });
        for (let i = 0; i < furShellSys.meshes.length; i += 1) {
          morphedMeshes.push(furShellSys.meshes[i]);
        }
      }

      // Build compiled clip table for pose_graph_v4
      for (let i = 0; i < catGltf.animations.length; i += 1) {
        const clip = catGltf.animations[i];
        actions[clip.name] = clip;
      }

      poseGraph = window.createCatPoseGraphV4(THREE, bones, actions, BREEDS, {
        rugCenterX: 0.0,
        rugCenterZ: 0.0,
        rugTopR: 0.92,
        rugBotR: 0.94,
        rugHeight: RUG_HEIGHT,
        onPawStep: (ev) => {
          if (audio) audio.triggerPawStep(ev.surface, ev.paw, ev.intensity, 1.0);
        },
        onFoley: (kind, opts) => {
          if (audio) audio.playFoley(kind, opts);
        },
        onVocal: (kind, opts) => {
          if (audio) audio.playVocal(kind, opts);
        },
      });

      applyBreedShapeImmediate();
      applyTimeOfDay(timeIdx, true);

      // Step 2 warm-up frames so pose, contacts & shaders are crisp on first paint
      stepWorld(1 / 60);
      stepWorld(1 / 60);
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
        brainMode,
        breeds: BREEDS.length,
        boneCount: Object.keys(bones).length,
        clipCount: Object.keys(actions).length,
        clips: Object.keys(actions),
        morphedCount: morphedMeshes.length,
        shells: furShellSys ? furShellSys.meshes.length : 0,
        hasFurCards: Boolean(furCardsMesh),
        pauseLoop: (flag) => {
          loopPaused = Boolean(flag);
          if (loopPaused && rafId) { cancelAnimationFrame(rafId); rafId = 0; }
          else if (!loopPaused && !rafId) { lastT = performance.now(); rafId = requestAnimationFrame(animate); }
        },
        selectBreed: async (i) => {
          hasPrevPaws = false;
          lastFootSlipMm = 0;
          await selectBreed(i, true, true);
          stepWorld(1 / 60);
          renderer.render(scene, camera);
        },
        setCam: (i) => { applyCam(i, true); renderer.render(scene, camera); },
        setCamOrbit: (posArr, tgtArr, doRender = true) => {
          camTween = null;
          camera.position.set(posArr[0], posArr[1], posArr[2]);
          controls.target.set(tgtArr[0], tgtArr[1], tgtArr[2]);
          controls.update();
          if (doRender) renderer.render(scene, camera);
        },
        setTime: (i) => { applyTimeOfDay(i, true); stepWorld(1 / 60); renderer.render(scene, camera); },
        setPositionAndYaw: (x, z, yawRad) => {
          hasPrevPaws = false;
          lastFootSlipMm = 0;
          pointerSpeed = 0;
          pointerValid = false;
          if (poseGraph) poseGraph.setPositionAndYaw(x, z, yawRad);
          stepWorld(1 / 60);
          renderer.render(scene, camera);
        },
        resetCalm: async (breedIdx = currentBreedIdx) => {
          clearToy();
          bowlFocusActive = false;
          hasPrevPaws = false;
          lastFootSlipMm = 0;
          pointerSpeed = 0;
          pointerValid = false;
          const bIdx = ((breedIdx % BREEDS.length) + BREEDS.length) % BREEDS.length;
          const [lo, hi] = splitMs(Date.now());
          wasm.cat_init(BREEDS[bIdx].core, lo, hi, -new Date().getTimezoneOffset(), 4242);
          wasm.cat_set_clock_hour(TIMES[timeIdx].hour);
          wasm.cat_set_pet_zone(0, 0, 0, 0);
          snap = readSnap();
          if (poseGraph) {
            poseGraph.resetMood();
            poseGraph.setPositionAndYaw(0, 0, 0);
            poseGraph.requestPosture("Idle_Stand");
          }
          await selectBreed(bIdx, true, true);
          stepWorld(1 / 60);
          renderer.render(scene, camera);
        },
        lookAtWorld: (x, y, z) => {
          pointerWorld.set(x, y, z);
          prevPointerWorld.set(x, y, z);
          pointerSpeed = 1.2;
          pointerValid = true;
          wasm.cat_set_pointer_3d(x, y, z, 1);
          if (poseGraph) poseGraph.notifyAcousticEvent(x, y, z);
        },
        resizeViewport: (w, h) => {
          camera.aspect = w / Math.max(1, h);
          camera.updateProjectionMatrix();
          renderer.setSize(w, h, false);
          renderer.render(scene, camera);
        },
        captureJpegDataUrl: (q = 0.92) => {
          renderer.render(scene, camera);
          return canvas.toDataURL("image/jpeg", q);
        },
        callTo: (x, z) => {
          clearToy();
          bowlFocusActive = false;
          manualLockTimer = 20.0;
          const [nx, ny] = mapWorldToCoreNorm(x, z);
          wasm.cat_call_to(nx, ny);
          if (poseGraph) poseGraph.walkTo(x, z, { gazeSlot: "MotionTransient" });
        },
        triggerAction: (name) => {
          const low = String(name || "").toLowerCase();
          if (low === "stand" || low === "idle" || low === "idle_stand") { setPoseByIndex(0); }
          else if (low === "sit" || low === "sit_alert") { setPoseByIndex(1); }
          else if (low === "loaf" || low === "loaf_rest") { setPoseByIndex(2); }
          else if (low === "sleep" || low === "sleep_curl") { setPoseByIndex(3); }
          else if (low === "stretch" || low === "wake_stretch") { setPoseByIndex(4); }
          else if (low === "eat" || low === "eat_kibble" || low === "feed" || low === "feed_wet") { doFeed("wet"); }
          else if (low === "feed_kibble") { doFeed("kibble"); }
          else if (low === "drink" || low === "drink_lap" || low === "water") { doWater(); }
          else if (low === "groom" || low === "groom_face") { doGroom(); }
          else if (low === "pet" || low === "purr" || low === "happy_purr") { doPetButton(); }
          else if (low === "toy") { doToyToggle(true); }
          else if (low === "toy_off") { doToyToggle(false); }
          else if (low === "pounce" || low === "play_pounce") {
            manualLockTimer = 10.0;
            if (poseGraph) poseGraph.requestPosture("Play_Pounce");
          } else if (low === "slow_blink") {
            wasm.cat_slow_blink();
            if (poseGraph) poseGraph.triggerSlowBlink();
          } else if (low === "eat_now") {
            manualLockTimer = 14.0;
            wasm.cat_serve_food(1);
            if (poseGraph) poseGraph.requestPosture("Eat_Kibble");
          } else if (low === "drink_now") {
            manualLockTimer = 14.0;
            wasm.cat_refill_water();
            if (poseGraph) poseGraph.requestPosture("Drink_Lap");
          }
          stepWorld(1 / 60);
        },
        simulatePetDrag: (zoneName, strokes = 12, dt = 1 / 30, doRender = true) => {
          if (!poseGraph) return collectDebugState();
          const zKey = String(zoneName || "Chin");
          const zoneSpec = {
            Chin:      { bone: "Jaw",         loc: [0.00, 0.29,  0.22], nrm: [0, -0.7, 0.7],  dir: 0.9,  spd: 0.16, code: 1 },
            Cheek:     { bone: "Head",        loc: [0.04, 0.34,  0.21], nrm: [0.8, 0.0, 0.4], dir: 0.9,  spd: 0.16, code: 2 },
            Forehead:  { bone: "Head",        loc: [0.00, 0.38,  0.20], nrm: [0, 0.9, 0.3],   dir: 0.9,  spd: 0.15, code: 3 },
            Back:      { bone: "Spine2",      loc: [0.00, 0.28,  0.00], nrm: [0, 1.0, 0.0],   dir: 0.9,  spd: 0.24, code: 4 },
            TailBase:  { bone: "Pelvis",      loc: [0.00, 0.27, -0.15], nrm: [0, 0.9, -0.2],  dir: 0.9,  spd: 0.24, code: 5 },
            Belly:     { bone: "Belly_Pouch", loc: [0.00, 0.13,  0.00], nrm: [0, -1.0, 0.0],  dir: -0.6, spd: 0.55, code: 6 },
            Paws:      { bone: "ForeDigits_L",loc: [0.04, 0.04,  0.10], nrm: [0, 0.5, 0.8],   dir: -0.4, spd: 0.42, code: 7 },
            Ears:      { bone: "Ear_L",       loc: [0.04, 0.39,  0.20], nrm: [0.6, 0.6, 0.2], dir: 0.5,  spd: 0.22, code: 8 },
            NeckChest: { bone: "Neck1",       loc: [0.00, 0.25,  0.14], nrm: [0, -0.2, 0.9],  dir: 0.8,  spd: 0.16, code: 9 },
            TailShaft: { bone: "Tail4",       loc: [0.00, 0.26, -0.28], nrm: [0, 0.8, -0.4],  dir: -0.5, spd: 0.45, code: 10 },
          };
          const spec = zoneSpec[zKey] || zoneSpec.Chin;
          const yaw = catGroup.rotation.y;
          const cy = Math.cos(yaw), sy = Math.sin(yaw);
          const toWorld = (lx, ly, lz) => new THREE.Vector3(
            catGroup.position.x + (lx * cy + lz * sy) * curScale,
            catGroup.position.y + ly * curScale,
            catGroup.position.z + (-lx * sy + lz * cy) * curScale
          );
          const p0 = toWorld(spec.loc[0], spec.loc[1], spec.loc[2]);
          const nW = new THREE.Vector3(spec.nrm[0] * cy + spec.nrm[2] * sy, spec.nrm[1], -spec.nrm[0] * sy + spec.nrm[2] * cy).normalize();
          isPetDragging = true;
          poseGraph.beginCatDrag({ boneName: spec.bone, worldPoint: p0.clone(), worldNormal: nW });
          wasm.cat_set_pet_zone(spec.code, spec.spd, spec.dir, 1);
          const framesPerStroke = 6;
          for (let s = 0; s < strokes; s += 1) {
            for (let f = 0; f < framesPerStroke; f += 1) {
              const phase = (f / framesPerStroke) * 2.0 - 1.0;
              const dzStroke = (spec.dir >= 0 ? -0.055 : 0.065) * phase;
              const pt = toWorld(spec.loc[0], spec.loc[1], spec.loc[2] + dzStroke);
              poseGraph.moveCatDrag({ boneName: spec.bone, worldPoint: pt, worldNormal: nW }, dt);
              wasm.cat_set_pet_zone(spec.code, spec.spd, spec.dir, 1);
              stepWorld(dt);
              if (f === 0) spawnPetSpark(pt, 2);
            }
          }
          isPetDragging = false;
          poseGraph.endCatDrag();
          wasm.cat_set_pet_zone(0, 0, 0, 0);
          if (doRender) renderer.render(scene, camera);
          return collectDebugState();
        },
        stepFrames: (n, dt = 1 / 60, doRender = true) => {
          const steps = Math.max(1, Math.trunc(n || 1));
          for (let k = 0; k < steps; k += 1) stepWorld(dt);
          if (doRender) renderer.render(scene, camera);
        },
        getState: collectDebugState,
      };

      lastT = performance.now();
      rafId = requestAnimationFrame(animate);
    } catch (err) {
      show3dUnavailable((err && err.stack) || (err && err.message) || String(err));
    }
  }

  init();
})();
</script>
</body>
</html>
"""

html = HTML_TEMPLATE
html = html.replace("__THREE_KIT_JS__", three_code)
html = html.replace("__WASM2JS_CODE__", wasm2js_code)
html = html.replace("__AUDIO_V4_CODE__", audio_v4_code)
html = html.replace("__POSE_V4_CODE__", pose_v4_code)
html = html.replace("__SHADERS_V4_CODE__", shaders_v4_code)
html = html.replace("__BREEDS_JSON__", json.dumps(BREED_DEFS, ensure_ascii=False))
html = html.replace("__CAT_META_JSON__", json.dumps(CAT_META, ensure_ascii=False))
html = html.replace("__COATS_JSON__", json.dumps(coats_b64))
html = html.replace("__IRISES_JSON__", json.dumps(irises_b64))
html = html.replace("__FLOW_LEN_B64__", flow_b64)
html = html.replace("__ROOT_AO_B64__", root_ao_b64)
html = html.replace("__CLUMP_NRM_B64__", clump_nrm_b64)
html = html.replace("__FUR_CARD_B64__", card_b64)
html = html.replace("__CAT_GLB_GZ_B64__", cat_glb_gz_b64)

with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(html)

out_mb = os.path.getsize(OUT_HTML) / (1024 * 1024)
print(f"[build_v4] Wrote {OUT_HTML} ({out_mb:.2f} MB) in {time.time() - t0:.2f}s!")
