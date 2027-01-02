import argparse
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
V5_DIR = os.path.join(ART_DIR, "scratch/cat_3d_build/v5_4k_hero")
THREE_BUNDLE_DIR = os.path.join(ART_DIR, "scratch/three_bundle")
THREE_KIT_JS = os.path.join(THREE_BUNDLE_DIR, "three_kit.min.js")
ESBUILD_BIN = os.path.join(THREE_BUNDLE_DIR, "node_modules/.bin/esbuild")

DEFAULT_GLB = os.path.join(V5_DIR, "cat_v4_web.glb")
DEFAULT_TEX_DIR = os.path.join(V5_DIR, "textures")
DEFAULT_META = os.path.join(V5_DIR, "v4_cat_meta.json")
DEFAULT_OUT = os.path.join(ART_DIR, "sunbeam_cats_3d_live.html")

WASM2JS_PATH = os.path.join(V4_DIR, "cat_core_wasm2js.js")
AUDIO_V4_PATH = os.path.join(V4_DIR, "audio_v4.js")
POSE_V5_PATH = os.path.join(V5_DIR, "pose_graph_v5.js")
POSE_V4_FALLBACK = os.path.join(V4_DIR, "pose_graph_v4.js")
SHADERS_V5_PATH = os.path.join(V5_DIR, "shaders_v5.js")


def img_to_jpg_b64(src_path, size, quality=92):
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
    with open(path, "rb") as f:
        raw = f.read()
    gz = gzip.compress(raw, compresslevel=9)
    return base64.b64encode(gz).decode("ascii"), len(raw), len(gz)


def minify_js(path):
    if os.path.exists(ESBUILD_BIN):
        return subprocess.check_output([ESBUILD_BIN, path, "--minify"], text=True)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
<title>Sunbeam Cats — Live 3D Ragdoll Studio</title>
<style>
  :root {
    --bg: #1f1b18;
    --panel: rgba(24, 20, 17, 0.72);
    --border: rgba(255, 236, 212, 0.22);
    --accent: #f0a85b;
    --accent-soft: rgba(240, 168, 91, 0.24);
    --laser: #ff4f5e;
    --laser-soft: rgba(255, 79, 94, 0.26);
    --text: #faf4ec;
    --muted: #d4c6b6;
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
  #stage.laser-on { cursor: crosshair; }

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
    box-shadow: 0 4px 16px rgba(0,0,0,0.22);
  }
  button.pill { cursor: pointer; transition: background 0.15s ease, border-color 0.15s ease; }
  button.pill:hover { background: rgba(42, 35, 29, 0.90); border-color: rgba(255, 236, 212, 0.42); }
  button.pill.active { background: var(--accent-soft); border-color: var(--accent); color: #ffe8ca; }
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
  .meter { width: 38px; height: 5px; border-radius: 999px; background: rgba(255,255,255,0.14); overflow: hidden; }
  .meter > i { display: block; height: 100%; border-radius: 999px; transition: width 0.25s ease; }
  .m-fed > i { background: var(--accent); }
  .m-water > i { background: var(--water); }
  .m-trust > i { background: var(--trust); }
  #mood-badge { color: #ffe8ca; font-weight: 600; padding-left: 6px; border-left: 1px solid rgba(255,236,212,0.18); }

  #pet-zone-pill {
    position: fixed;
    top: calc(max(12px, env(safe-area-inset-top)) + 78px);
    left: 12px;
    padding: 5px 11px; border-radius: 999px;
    background: rgba(26, 20, 16, 0.86); border: 1px solid rgba(244, 155, 180, 0.45);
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
    background: rgba(20, 16, 13, 0.88); border: 1px solid var(--border);
    backdrop-filter: blur(10px);
    font-size: 12px; font-weight: 500; color: #ffeed8;
    opacity: 0; pointer-events: none; transition: opacity 0.2s ease, transform 0.2s ease;
    z-index: 26; white-space: nowrap; max-width: 86vw; overflow: hidden; text-overflow: ellipsis;
  }
  #toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

  .hint-pill {
    position: fixed;
    bottom: calc(max(12px, env(safe-area-inset-bottom)) + 68px);
    left: 50%; transform: translateX(-50%);
    padding: 4px 12px; border-radius: 999px;
    background: rgba(20, 17, 14, 0.48); border: 1px solid rgba(255, 236, 212, 0.14);
    font-size: 10.5px; color: #e2d4c4; pointer-events: none; z-index: 16;
    white-space: nowrap;
  }

  .dock-wrap {
    position: fixed;
    bottom: max(12px, env(safe-area-inset-bottom));
    left: 12px; right: 12px;
    display: flex; flex-direction: column; align-items: center; gap: 6px;
    pointer-events: none; z-index: 20;
  }
  .dock {
    pointer-events: auto;
    display: grid; grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 5px; width: min(520px, 100%);
    padding: 6px; border-radius: 18px;
    background: var(--panel); border: 1px solid var(--border);
    backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    box-shadow: 0 10px 28px rgba(0,0,0,0.34);
  }
  .act-btn {
    display: flex; align-items: center; justify-content: center;
    gap: 5px; min-height: 40px; padding: 6px 6px; border-radius: 12px;
    border: 1px solid transparent; background: rgba(255,255,255,0.06);
    color: var(--text); font-size: 12px; font-weight: 600; cursor: pointer;
    transition: all 0.14s ease; white-space: nowrap;
  }
  .act-btn:hover { background: rgba(255,255,255,0.13); }
  .act-btn.active { background: var(--accent-soft); border-color: var(--accent); color: #ffe5c2; }
  .act-btn.laser-active { background: var(--laser-soft); border-color: var(--laser); color: #ffd4d8; }

  #loader, #no-webgl {
    position: fixed; inset: 0; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 12px; padding: 24px;
    background: #1f1b18; z-index: 50; transition: opacity 0.25s ease; text-align: center;
  }
  #loader.hide, #no-webgl.hide { opacity: 0; pointer-events: none; display: none; }
  .bar-track { width: 220px; height: 6px; border-radius: 999px; background: rgba(255,255,255,0.12); overflow: hidden; }
  .bar-fill { width: 12%; height: 100%; border-radius: 999px; background: var(--accent); transition: width 0.18s ease; }
  #load-msg { font-size: 13px; color: #e6dacb; }
  .err-card {
    max-width: 420px; padding: 20px 22px; border-radius: 18px;
    background: rgba(34, 28, 24, 0.96); border: 1px solid var(--border);
    line-height: 1.5; font-size: 13px; color: #ebe0d2;
  }
  .err-card h2 { margin: 0 0 8px 0; font-size: 16px; color: #ffd29d; }
  .err-detail { margin-top: 8px; font-size: 11px; color: #bfa890; word-break: break-word; }

  @media (max-width: 860px) {
    .top-bar { top: 8px; left: 8px; right: 8px; }
    .pill { padding: 5px 9px; font-size: 10.5px; gap: 5px; }
    .stats-card { padding: 4px 8px; font-size: 9.5px; gap: 6px; }
    .meter { width: 26px; height: 4px; }
    .hint-pill { display: none; }
    .dock-wrap { bottom: 8px; }
    .dock { padding: 5px; gap: 4px; width: min(440px, 100%); border-radius: 14px; }
    .act-btn { min-height: 34px; font-size: 10.5px; border-radius: 10px; }
  }
</style>
</head>
<body>
<canvas id="stage"></canvas>

<div class="top-bar">
  <div class="hud-left">
    <div class="pill-row">
      <div class="pill"><span class="dot" id="state-dot"></span><span id="breed-title">Seal Bicolor Ragdoll</span></div>
    </div>
    <div class="stats-card">
      <div class="stat">Fed <span class="meter m-fed"><i id="bar-fed" style="width:76%"></i></span></div>
      <div class="stat">Water <span class="meter m-water"><i id="bar-water" style="width:88%"></i></span></div>
      <div class="stat">Trust <span class="meter m-trust"><i id="bar-trust" style="width:52%"></i></span></div>
      <span id="mood-badge">Calm &amp; Cozy</span>
    </div>
  </div>
  <div class="pill-row">
    <button class="pill" id="btn-scene">🏠 Living Room</button>
    <button class="pill" id="btn-cam">🎥 Hero 3/4</button>
    <button class="pill" id="btn-time">☀️ Daylight</button>
    <button class="pill" id="btn-sound">🔇 Sound</button>
  </div>
</div>

<div id="pet-zone-pill">Chin · Leaning in</div>
<div id="toast"></div>
<div class="hint-pill">Drag empty space to orbit · Pinch/scroll to zoom · Drag cat to pet · Tap floor to walk · B switches Living Room / Studio</div>

<div class="dock-wrap">
  <div class="dock">
    <button class="act-btn" id="btn-feed"><span>🐟 Feed</span></button>
    <button class="act-btn" id="btn-water"><span>💧 Water</span></button>
    <button class="act-btn" id="btn-toy"><span>🔴 Laser</span></button>
    <button class="act-btn" id="btn-call"><span>📣 Call</span></button>
    <button class="act-btn" id="btn-pose"><span>🐾 Pose</span></button>
  </div>
</div>

<div id="loader">
  <div style="font-size:16px;font-weight:700;color:#ffead0;">Sunbeam Cats — Live 3D Ragdoll Studio</div>
  <div class="bar-track"><div class="bar-fill" id="bar-fill"></div></div>
  <div id="load-msg">Initializing WebGL2 &amp; high-res fur maps...</div>
</div>

<div id="no-webgl" class="hide">
  <div class="err-card">
    <h2>3D Graphics Required</h2>
    <div>WebGL2 3D rendering is required for Sunbeam Cats Live 3D.</div>
    <div class="err-detail" id="err-detail"></div>
  </div>
</div>

<script>__THREE_KIT_JS__</script>
<script>__WASM2JS_CODE__</script>
<script>__AUDIO_V4_CODE__</script>
<script>__POSE_V5_CODE__</script>
<script>__SHADERS_V5_CODE__</script>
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
  const watchdog = setTimeout(() => { if (!bootDone) show3dUnavailable("Timed out at: " + loadMsg.textContent); }, 25000);

  if (!window.THREE_KIT) { show3dUnavailable("Offline Three.js bundle missing"); return; }
  if (!window.CatCoreWasm2Js) { show3dUnavailable("Rust cat-core wasm2js module missing"); return; }
  const createShaders = window.createCatShadersV5 || window.createCatShadersV4;
  if (!window.createCatAudioV4 || !window.createCatPoseGraphV4 || !createShaders) {
    show3dUnavailable("Audio, pose graph, or shader module missing");
    return;
  }

  const { THREE, GLTFLoader, OrbitControls } = window.THREE_KIT;
  const shaders = createShaders(THREE);

  const BREEDS = __BREEDS_JSON__;
  const CAT_META = __CAT_META_JSON__;
  const COAT_RAGDOLL_B64 = "__COAT_RAGDOLL_B64__";
  const IRIS_BLUE_B64 = "__IRIS_BLUE_B64__";
  const FLOW_LEN_B64 = "__FLOW_LEN_B64__";
  const ROOT_AO_B64 = "__ROOT_AO_B64__";
  const CLUMP_NRM_B64 = "__CLUMP_NRM_B64__";
  const FUR_CARD_B64 = "__FUR_CARD_B64__";
  const CAT_GLB_GZ_B64 = "__CAT_GLB_GZ_B64__";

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
        tex.anisotropy = Math.min(8, renderer ? renderer.capabilities.getMaxAnisotropy() : 4);
        tex.needsUpdate = true;
        resolve(tex);
      };
      if (typeof createImageBitmap === "function") {
        const blob = new Blob([b64ToBytes(b64)], { type: mime });
        createImageBitmap(blob, { premultiplyAlpha: "none" }).then(done).catch(() => {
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

  // ── WebGL2 Renderer with AgX Filmic ──
  let renderer, isSoftwareGl = false;
  const canvas = document.getElementById("stage");
  try {
    setProgress(10, "Starting WebGL2 AgX studio renderer...");
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance", preserveDrawingBuffer: false });
    const gl = renderer.getContext();
    const dbgExt = gl && gl.getExtension("WEBGL_debug_renderer_info");
    const gpuName = dbgExt ? String(gl.getParameter(dbgExt.UNMASKED_RENDERER_WEBGL) || "") : "";
    isSoftwareGl = /swiftshader|llvmpipe|software/i.test(gpuName);
    renderer.setPixelRatio(isSoftwareGl ? 1 : Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.AgXToneMapping !== undefined ? THREE.AgXToneMapping : THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.00;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); show3dUnavailable("WebGL context lost"); });
  } catch (err) {
    show3dUnavailable("WebGL unavailable: " + (err && err.message ? err.message : err));
    return;
  }

  // ── Unobstructed Cozy Studio-Lit Living Room Stage ──
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#c8bfb4");
  scene.fog = new THREE.Fog("#c8bfb4", 4.5, 11.5);

  const envCache = {};
  function getStudioEnv(presetKey) {
    if (!envCache[presetKey]) {
      envCache[presetKey] = shaders.createStudioWindowEnvironment(renderer, presetKey);
    }
    return envCache[presetKey];
  }

  const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.03, 28);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 0.22;
  controls.maxDistance = 2.65;
  controls.maxPolarAngle = Math.PI * 0.492;
  controls.minPolarAngle = 0.10;
  controls.enablePan = false;

  // Soft Studio Lights (warm ivory ground bounce + front-low chest fill!)
  const hemi = new THREE.HemisphereLight("#d8e6f8", "#e4d8c6", 0.46);
  scene.add(hemi);

  const sunLight = new THREE.DirectionalLight("#fff7ec", 2.38);
  sunLight.position.set(2.15, 2.05, 1.15);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(isSoftwareGl ? 512 : 2048, isSoftwareGl ? 512 : 2048);
  sunLight.shadow.camera.near = 0.4;
  sunLight.shadow.camera.far = 7.5;
  sunLight.shadow.camera.left = -1.6;
  sunLight.shadow.camera.right = 1.6;
  sunLight.shadow.camera.top = 1.6;
  sunLight.shadow.camera.bottom = -1.6;
  sunLight.shadow.bias = -0.0006;
  sunLight.shadow.normalBias = 0.014;
  scene.add(sunLight);

  const rimLight = new THREE.DirectionalLight("#e4f0ff", 0.62);
  rimLight.position.set(-1.85, 1.35, -1.35);
  scene.add(rimLight);

  // Front-low warm ivory bounce fill so snowy white chest mane & chin glow naturally
  const faceFill = new THREE.DirectionalLight("#fff7ec", 0.34);
  faceFill.position.set(0.25, 0.36, 1.95);
  scene.add(faceFill);

  // ── TWO TOGGLEABLE SCENES: 0 = Cozy Sunlit Living Room, 1 = Clean Neutral Photo Studio ──
  const livingRoomGroup = new THREE.Group();
  scene.add(livingRoomGroup);

  const studioGroup = new THREE.Group();
  studioGroup.visible = false;
  scene.add(studioGroup);

  // Seamless Photo Studio Floor (matching ragdoll_front_orthographic_4k & side_orthographic_4k neutral gray!)
  const studioFloorMat = new THREE.MeshStandardMaterial({
    color: "#b4b0ab",
    roughness: 0.96,
    metalness: 0.0,
    envMapIntensity: 0.14,
  });
  const studioFloorMesh = new THREE.Mesh(new THREE.CircleGeometry(9.0, 72), studioFloorMat);
  studioFloorMesh.rotation.x = -Math.PI / 2;
  studioFloorMesh.position.y = 0.0;
  studioFloorMesh.receiveShadow = true;
  studioGroup.add(studioFloorMesh);

  // Satin Oak Floor + Warm Woven Rug with Soft 5-Point Contact AO (Living Room Scene)
  const floorMats = shaders.createFloorContactAOMaterials();
  const floorMesh = new THREE.Mesh(new THREE.CircleGeometry(8.2, 72), floorMats.oakMat);
  floorMesh.rotation.x = -Math.PI / 2;
  floorMesh.position.y = 0.0;
  floorMesh.receiveShadow = true;
  livingRoomGroup.add(floorMesh);

  const RUG_HEIGHT = 0.006;
  const studioMat = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.97, RUG_HEIGHT, 64), floorMats.rugMat);
  studioMat.position.set(0, RUG_HEIGHT * 0.5, 0);
  studioMat.receiveShadow = true;
  livingRoomGroup.add(studioMat);

  // Cozy Sunlit Living Room Walls, Baseboards, Sunlit Window, Back-Corner Armchair & Lamp (all >= 2.1m away -> ZERO orbit blocking!)
  const wallMat = new THREE.MeshStandardMaterial({ color: "#e9e0d3", roughness: 0.92, metalness: 0.0, envMapIntensity: 0.22 });
  const sideWallMat = new THREE.MeshStandardMaterial({ color: "#e2d7c7", roughness: 0.92, metalness: 0.0, envMapIntensity: 0.20 });
  const trimMat = new THREE.MeshStandardMaterial({ color: "#f6f0e6", roughness: 0.62, metalness: 0.0, envMapIntensity: 0.30 });
  const warmWoodMat = new THREE.MeshStandardMaterial({ color: "#b68b60", roughness: 0.52, metalness: 0.0, envMapIntensity: 0.35 });

  const backWall = new THREE.Mesh(new THREE.PlaneGeometry(7.2, 3.4), wallMat);
  backWall.position.set(0, 1.7, -2.85);
  backWall.receiveShadow = true;
  livingRoomGroup.add(backWall);

  const leftWall = new THREE.Mesh(new THREE.PlaneGeometry(7.0, 3.4), sideWallMat);
  leftWall.rotation.y = Math.PI / 2;
  leftWall.position.set(-3.15, 1.7, 0.5);
  leftWall.receiveShadow = true;
  livingRoomGroup.add(leftWall);

  const rightWall = new THREE.Mesh(new THREE.PlaneGeometry(7.0, 3.4), sideWallMat);
  rightWall.rotation.y = -Math.PI / 2;
  rightWall.position.set(3.15, 1.7, 0.5);
  rightWall.receiveShadow = true;
  livingRoomGroup.add(rightWall);

  const backBaseboard = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.12, 0.03), trimMat);
  backBaseboard.position.set(0, 0.06, -2.835);
  livingRoomGroup.add(backBaseboard);
  const leftBaseboard = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.12, 7.0), trimMat);
  leftBaseboard.position.set(-3.135, 0.06, 0.5);
  livingRoomGroup.add(leftBaseboard);
  const rightBaseboard = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.12, 7.0), trimMat);
  rightBaseboard.position.set(3.135, 0.06, 0.5);
  livingRoomGroup.add(rightBaseboard);

  // Tall Sunlit Multi-Pane Living Room Window on Back-Right Wall
  const winGroup = new THREE.Group();
  winGroup.position.set(0.98, 1.52, -2.83);
  const winGlassMat = new THREE.MeshBasicMaterial({ color: "#fdf8ee" });
  const winGlass = new THREE.Mesh(new THREE.PlaneGeometry(1.52, 1.72), winGlassMat);
  winGroup.add(winGlass);
  const winFrameTop = new THREE.Mesh(new THREE.BoxGeometry(1.66, 0.07, 0.06), trimMat);
  winFrameTop.position.set(0, 0.88, 0.02); winGroup.add(winFrameTop);
  const winSill = new THREE.Mesh(new THREE.BoxGeometry(1.74, 0.06, 0.12), trimMat);
  winSill.position.set(0, -0.88, 0.04); winGroup.add(winSill);
  for (const fx of [-0.79, 0.0, 0.79]) {
    const mull = new THREE.Mesh(new THREE.BoxGeometry(fx === 0 ? 0.04 : 0.07, 1.76, 0.05), trimMat);
    mull.position.set(fx, 0, 0.02); winGroup.add(mull);
  }
  const midBar = new THREE.Mesh(new THREE.BoxGeometry(1.56, 0.04, 0.05), trimMat);
  midBar.position.set(0, 0.12, 0.02); winGroup.add(midBar);
  livingRoomGroup.add(winGroup);

  // Cozy Linen Armchair + Warm Floor Lamp tucked neatly into Back-Left Corner (r > 2.6m -> ZERO orbit obstruction!)
  const chairGroup = new THREE.Group();
  chairGroup.position.set(-2.02, 0, -2.14);
  chairGroup.rotation.y = 0.56;
  const fabricMat = new THREE.MeshStandardMaterial({ color: "#c8bca9", roughness: 0.90, metalness: 0.0 });
  const cushionMat = new THREE.MeshStandardMaterial({ color: "#d7ccb9", roughness: 0.92, metalness: 0.0 });
  const seat = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.18, 0.70), cushionMat);
  seat.position.set(0, 0.36, 0); seat.castShadow = true; seat.receiveShadow = true; chairGroup.add(seat);
  const backrest = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.56, 0.16), fabricMat);
  backrest.position.set(0, 0.66, -0.28); backrest.rotation.x = -0.14; backrest.castShadow = true; chairGroup.add(backrest);
  for (const sx of [-0.34, 0.34]) {
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.24, 0.68), fabricMat);
    arm.position.set(sx, 0.48, -0.02); arm.castShadow = true; chairGroup.add(arm);
  }
  for (const [lx, lz] of [[-0.31, -0.27], [0.31, -0.27], [-0.31, 0.27], [0.31, 0.27]]) {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.015, 0.27, 10), warmWoodMat);
    leg.position.set(lx, 0.135, lz); chairGroup.add(leg);
  }
  livingRoomGroup.add(chairGroup);

  const lampGroup = new THREE.Group();
  lampGroup.position.set(-2.68, 0, -2.30);
  const brassMat = new THREE.MeshStandardMaterial({ color: "#b99a62", roughness: 0.36, metalness: 0.65 });
  const lampBase = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.16, 0.025, 24), brassMat);
  lampBase.position.y = 0.0125; lampGroup.add(lampBase);
  const lampPole = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.016, 1.48, 12), brassMat);
  lampPole.position.y = 0.75; lampGroup.add(lampPole);
  const lampShadeMat = new THREE.MeshStandardMaterial({
    color: "#f6efe1",
    emissive: "#ffe4b5",
    emissiveIntensity: 0.24,
    roughness: 0.85,
    side: THREE.DoubleSide,
  });
  const lampShade = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.22, 0.28, 24, 1, true), lampShadeMat);
  lampShade.position.y = 1.48; lampGroup.add(lampShade);
  livingRoomGroup.add(lampGroup);

  // Live moving sunbeam patch synced to cat-core solar clock
  const sunbeamTex = shaders.makeSunbeamTexture();
  const sunbeamMat = new THREE.MeshBasicMaterial({
    map: sunbeamTex,
    transparent: true,
    opacity: 0.26,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const sunbeamMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.70, 1.38), sunbeamMat);
  sunbeamMesh.rotation.x = -Math.PI / 2;
  sunbeamMesh.position.set(0.10, RUG_HEIGHT + 0.0012, 0.06);
  livingRoomGroup.add(sunbeamMesh);

  // Subtle golden floor walk ripple
  const clickRing = new THREE.Mesh(
    new THREE.RingGeometry(0.042, 0.064, 36),
    new THREE.MeshBasicMaterial({ color: "#f6ba68", transparent: true, opacity: 0.0, side: THREE.DoubleSide, depthWrite: false })
  );
  clickRing.rotation.x = -Math.PI / 2;
  clickRing.position.y = RUG_HEIGHT + 0.0025;
  scene.add(clickRing);
  let clickRingLife = 0;

  // Low Ceramic Bowls well clear of cat silhouette (Living Room Scene)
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

  const FOOD_BOWL_POS = new THREE.Vector3(-0.62, RUG_HEIGHT, 0.30);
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
  livingRoomGroup.add(foodBowlGroup);

  const WATER_BOWL_POS = new THREE.Vector3(0.62, RUG_HEIGHT, 0.30);
  const waterBowlGroup = buildHollowCeramicBowl("#e7eef2", "#d4e3ec");
  waterBowlGroup.position.copy(WATER_BOWL_POS);
  const waterDiscMat = new THREE.MeshPhysicalMaterial({
    color: "#72c4ec", roughness: 0.04, metalness: 0.0, transparent: true, opacity: 0.84, clearcoat: 1.0, clearcoatRoughness: 0.03, envMapIntensity: 1.85,
  });
  const waterDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.072, 0.004, 28), waterDiscMat);
  waterDisc.position.y = 0.034;
  waterBowlGroup.add(waterDisc);
  livingRoomGroup.add(waterBowlGroup);

  // Distant Cat Tree / Sisal Post pushed cleanly far back (|x| >= 1.75 & z <= -1.95 -> ZERO overlap!)
  const scratchGroup = new THREE.Group();
  scratchGroup.position.set(1.96, 0.0, -2.06);
  const postBase = new THREE.Mesh(
    new THREE.CylinderGeometry(0.22, 0.24, 0.028, 28),
    new THREE.MeshStandardMaterial({ map: floorMats.oakTex, roughness: 0.55, metalness: 0.0 })
  );
  postBase.position.y = 0.014; postBase.castShadow = true; postBase.receiveShadow = true;
  scratchGroup.add(postBase);
  const postColumn = new THREE.Mesh(
    new THREE.CylinderGeometry(0.052, 0.054, 0.52, 24),
    new THREE.MeshStandardMaterial({ map: makeSisalDataTexture(), roughness: 0.94, metalness: 0.0 })
  );
  postColumn.position.y = 0.28; postColumn.castShadow = true; postColumn.receiveShadow = true;
  scratchGroup.add(postColumn);
  const postCap = new THREE.Mesh(
    new THREE.CylinderGeometry(0.16, 0.16, 0.026, 24),
    new THREE.MeshStandardMaterial({ color: "#d4c5b2", roughness: 0.88 })
  );
  postCap.position.y = 0.55; postCap.castShadow = true;
  scratchGroup.add(postCap);
  livingRoomGroup.add(scratchGroup);

  // Interactive Laser-Toy Dot (glowing crimson pinpoint + soft halo on the rug/floor!)
  const toyGroup = new THREE.Group();
  const laserCore = new THREE.Mesh(
    new THREE.CircleGeometry(0.014, 24),
    new THREE.MeshBasicMaterial({ color: "#ff3344", side: THREE.DoubleSide, depthWrite: false })
  );
  laserCore.rotation.x = -Math.PI / 2;
  laserCore.position.y = 0.004;
  toyGroup.add(laserCore);
  const laserHalo = new THREE.Mesh(
    new THREE.RingGeometry(0.014, 0.044, 28),
    new THREE.MeshBasicMaterial({
      color: "#ff5566",
      transparent: true,
      opacity: 0.45,
      side: THREE.DoubleSide,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    })
  );
  laserHalo.rotation.x = -Math.PI / 2;
  laserHalo.position.y = 0.0035;
  toyGroup.add(laserHalo);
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

  // ── 4 Time-of-Day Studio Presets + 2 Toggleable Scenes (Living Room & Photo Studio) ──
  const SCENES = [
    { key: "living", label: "🏠 Living Room" },
    { key: "studio", label: "📷 Photo Studio" },
  ];
  let sceneIdx = 0; // Default: Cozy Sunlit Living Room (toggleable to Studio via button or B key!)

  const TIMES = [
    { key: "morning",   preset: "daylight", label: "🌅 Morning",     hour: 9.0,  sunPos: [2.40, 1.70, 1.25], sunMul: 0.96, beamOff: [ 0.20,  0.12], winHex: "#fff4e0", lampGlow: 0.14 },
    { key: "daylight",  preset: "daylight", label: "☀️ Daylight",    hour: 11.5, sunPos: [2.15, 2.05, 1.15], sunMul: 1.00, beamOff: [ 0.06,  0.04], winHex: "#fdf8ee", lampGlow: 0.16 },
    { key: "golden",    preset: "golden",   label: "🌇 Golden Hour", hour: 17.5, sunPos: [2.85, 1.10, 0.85], sunMul: 1.00, beamOff: [-0.16,  0.08], winHex: "#ffcf94", lampGlow: 0.45 },
    { key: "evening",   preset: "evening",  label: "🌙 Cozy Night",  hour: 21.5, sunPos: [1.55, 1.65, 1.25], sunMul: 1.00, beamOff: [ 0.00,  0.00], winHex: "#24304a", lampGlow: 1.05 },
  ];
  let timeIdx = 1; // Soft crisp Daylight Studio

  let bodyMat = null, furShellSys = null, furCardMat = null;
  let irisLMat = null, irisRMat = null, corneaLMat = null, corneaRMat = null;
  let activeLightingPreset = shaders.LIGHTING_PRESETS.daylight;

  function applySceneMode(idx) {
    sceneIdx = ((idx % SCENES.length) + SCENES.length) % SCENES.length;
    const isStudio = sceneIdx === 1;
    livingRoomGroup.visible = !isStudio;
    studioGroup.visible = isStudio;
    const btn = document.getElementById("btn-scene");
    if (btn) btn.textContent = SCENES[sceneIdx].label;
    if (isStudio) {
      // Seamless matte warm-gray studio cyclorama matching ragdoll_front_orthographic_4k & side photo!
      scene.background = new THREE.Color("#b4b0ab");
      scene.fog = new THREE.Fog("#b4b0ab", 5.2, 13.0);
    } else {
      applyTimeOfDay(timeIdx, false);
    }
  }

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
    winGlassMat.color.set(t.winHex);
    lampShadeMat.emissiveIntensity = t.lampGlow;
    if (sceneIdx === 1) {
      scene.background = new THREE.Color("#b4b0ab");
      scene.fog = new THREE.Fog("#b4b0ab", 5.2, 13.0);
    }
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
    const bodySunCol = sunLight.color.clone().multiplyScalar(sunLight.intensity * 0.48);
    const furSunCol = sunLight.color.clone().multiplyScalar(sunLight.intensity * 0.88);
    const rimCol = rimLight.color.clone().multiplyScalar(rimLight.intensity * 0.82);
    const skyCol = hemi.color.clone().multiplyScalar(hemi.intensity * 1.65);
    const gndCol = hemi.groundColor.clone().multiplyScalar(hemi.intensity * 1.55);
    const groundFill = hemi.groundColor.clone().multiplyScalar(Math.max(0.32, hemi.intensity * 1.65));
    // Luminous sky-sapphire iris lighting matching studio front photo
    const irisKeyCol = sunLight.color.clone().multiplyScalar(sunLight.intensity * 0.48);
    const irisAmbCol = hemi.color.clone().lerp(hemi.groundColor, 0.40).multiplyScalar(hemi.intensity * 1.08);
    const lux = activeLightingPreset ? activeLightingPreset.lux : 0.55;

    if (bodyMat && bodyMat.userData.uniforms) {
      const u = bodyMat.userData.uniforms;
      u.uSunDir.value.copy(sunDir);
      u.uSunColor.value.copy(bodySunCol);
      u.uRimDir.value.copy(rimDir);
      u.uRimColor.value.copy(rimCol);
      if (u.uGroundFill) u.uGroundFill.value.copy(groundFill);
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
      if (u.uSkyColor) u.uSkyColor.value.copy(skyCol);
      if (u.uGroundFill) u.uGroundFill.value.copy(groundFill);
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

  const catGroup = new THREE.Group();
  catGroup.position.set(0.0, RUG_HEIGHT, 0.0);
  scene.add(catGroup);

  const catScaleRoot = new THREE.Group();
  catGroup.add(catScaleRoot);

  const CAM_MODES = ["🎥 Hero 3/4", "🎥 Face 1-on-1", "🎥 Side Profile"];
  let camMode = 0;
  let camTween = null;
  let bones = {};

  // Exact Fit-to-Screen Aspect-Aware Distance Calculator (NEVER clips cat on desktop, square pane, OR portrait phone!)
  function fitDistanceForBounds(widthM, heightM, padFactor = 1.18) {
    const aspect = Math.max(0.35, camera.aspect || (window.innerWidth / Math.max(1, window.innerHeight)));
    const vHalf = Math.tan(THREE.MathUtils.degToRad(camera.fov * 0.5));
    const hHalf = vHalf * aspect;
    const distV = (heightM * 0.5 * padFactor) / vHalf;
    const distH = (widthM * 0.5 * padFactor) / hHalf;
    return Math.max(distV, distH);
  }

  function computeCamGoal(mode) {
    const p = catGroup.position;
    const yaw = catGroup.rotation.y;
    const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
    const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    if (mode === 0) {
      // Hero 3/4 Portrait: fits full cat (ears to paws to sweeping tail) on 16:9, 1:1, AND 9:16 mobile!
      const tgt = new THREE.Vector3(p.x, p.y + 0.225, p.z - 0.01);
      const dist = fitDistanceForBounds(0.68, 0.52, 1.24);
      const dir = fwd.clone().multiplyScalar(0.81).addScaledVector(right, 0.53).add(new THREE.Vector3(0, 0.21, 0)).normalize();
      const pos = tgt.clone().addScaledVector(dir, dist);
      return { pos, tgt };
    }
    if (mode === 1) {
      // Dead-on Level 1-on-1 Face Portrait matching ragdoll_front_orthographic_4k!
      const headWorld = bones.Head ? bones.Head.getWorldPosition(new THREE.Vector3()) : p.clone().add(new THREE.Vector3(0, 0.35, 0.21));
      const tgt = headWorld.clone().addScaledVector(fwd, 0.028).add(new THREE.Vector3(0, 0.002, 0));
      const dist = fitDistanceForBounds(0.255, 0.245, 1.18);
      const pos = tgt.clone().addScaledVector(fwd, dist).add(new THREE.Vector3(0, 0.004, 0));
      return { pos, tgt };
    }
    // Dead-on Level 1-on-1 Full-Body Side Profile matching ragdoll_side_orthographic_4k!
    const tgt = new THREE.Vector3(p.x, p.y + 0.22, p.z - 0.04);
    const dist = fitDistanceForBounds(0.84, 0.50, 1.22);
    const pos = tgt.clone().addScaledVector(right, dist).add(new THREE.Vector3(0, 0.03, 0));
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

  // ── Real Rust cat-core via wasm2js ──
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
  let currentBreedIdx = 0;

  const HERO = BREEDS[0];
  const curMorphs = HERO.morphs.slice(), tgtMorphs = HERO.morphs.slice();
  let curScale = HERO.scale[0], tgtScale = HERO.scale[0];
  const curCardZones = new THREE.Vector3(HERO.cards[0], HERO.cards[1], HERO.cards[2]);
  const tgtCardZones = curCardZones.clone();
  let curFurScale = HERO.fur, tgtFurScale = HERO.fur;

  let feedModeWet = true;
  let toyActive = false;
  let toyAngle = 0;
  let laserFollowPointer = false;
  let laserTargetWorld = new THREE.Vector3(0.38, RUG_HEIGHT, 0.25);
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

  const prevPawWorld = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  let hasPrevPaws = false;
  let lastFootSlipMm = 0;
  let totalAudioEventsSeen = 0;

  const _eyeDeltaL = new THREE.Vector3();
  const _eyeDeltaR = new THREE.Vector3();
  const _eyeRotDelta = new THREE.Vector3();
  const _eyeQDelta = new THREE.Quaternion();
  const _eyeRestQ = new THREE.Quaternion();

  function applyConcentricEyePivotCompensation() {
    if (!poseGraph) return;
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
      _eyeQDelta.copy(b.quaternion).multiply(_eyeRestQ.conjugate());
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
    laserFollowPointer = false;
    toyGroup.visible = false;
    canvas.classList.remove("laser-on");
    document.getElementById("btn-toy").classList.remove("laser-active");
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
    document.getElementById("btn-feed").querySelector("span").textContent = feedModeWet ? "🐟 Feed" : "🥣 Kibble";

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
    showToast(isWet ? "Served fresh salmon — heading to bowl" : "Poured crunchy kibble — heading to bowl");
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

  function doCallButton() {
    unlockAudio();
    clearToy();
    bowlFocusActive = false;
    manualLockTimer = 10.0;
    const camDir = new THREE.Vector3(camera.position.x, 0, camera.position.z);
    if (camDir.lengthSq() < 0.01) camDir.set(0.3, 0, 1.0);
    camDir.normalize();
    const tx = THREE.MathUtils.clamp(camDir.x * 0.28, -0.75, 0.75);
    const tz = THREE.MathUtils.clamp(camDir.z * 0.28, -0.75, 0.75);
    const faceYaw = Math.atan2(camera.position.x - tx, camera.position.z - tz);
    const [nx, ny] = mapWorldToCoreNorm(tx, tz);
    wasm.cat_call_to(nx, ny);
    wasm.cat_slow_blink();
    if (audio) audio.playVocal("TrillGreet", { intensity: 0.78 });
    const dist = Math.hypot(tx - catGroup.position.x, tz - catGroup.position.z);
    if (poseGraph) {
      poseGraph.triggerSlowBlink();
      if (dist > 0.14) {
        poseGraph.walkTo(tx, tz, { arrivalYaw: faceYaw, arrivalPosture: "Idle_Stand", gazeSlot: "MotionTransient" });
        showFloorRipple(new THREE.Vector3(tx, RUG_HEIGHT, tz));
        showToast("Calling Ragdoll over — trotting with a happy trill!");
      } else {
        poseGraph.requestPosture("Happy_Purr");
        const headPt = bones.Head ? bones.Head.getWorldPosition(new THREE.Vector3()) : catGroup.position.clone().add(new THREE.Vector3(0, 0.34, 0.18));
        spawnPetSpark(headPt, 6);
        showToast("Ragdoll slow-blinks and purrs softly");
      }
    }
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
    showToast("Ragdoll leans in and purrs warmly");
    setTimeout(() => { if (!isPetDragging) wasm.cat_set_pet_zone(0, 0, 0, 0); }, 1800);
  }

  function doToyToggle(forceState = null) {
    unlockAudio();
    bowlFocusActive = false;
    manualLockTimer = 0;
    const next = forceState !== null ? Boolean(forceState) : !toyActive;
    toyActive = next;
    laserFollowPointer = false;
    toyGroup.visible = toyActive;
    canvas.classList.toggle("laser-on", toyActive);
    document.getElementById("btn-toy").classList.toggle("laser-active", toyActive);
    if (!toyActive) {
      wasm.cat_set_toy(0, 0.5, 0.5, 0.0);
      if (poseGraph) poseGraph.stopLocomotion();
      showToast("Laser pointer off");
    } else {
      if (poseGraph && poseGraph._posture !== "Idle_Stand") poseGraph.requestPosture("Idle_Stand");
      showToast("Laser dot active — move pointer over floor to play!");
    }
  }

  const POSE_CYCLE = [
    { key: "Idle_Stand",   label: "🐾 Stand" },
    { key: "Sit_Alert",    label: "🐾 Sit" },
    { key: "Loaf_Rest",    label: "🐾 Loaf" },
    { key: "Sleep_Curl",   label: "🐾 Nap" },
    { key: "Wake_Stretch", label: "🐾 Stretch" },
    { key: "Groom_Face",   label: "🐾 Groom" },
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
    else if (p.key === "Groom_Face") wasm.cat_trigger_action(3);
    if (poseGraph) {
      poseGraph.stopLocomotion();
      poseGraph.requestPosture(p.key);
    }
    showToast("Posture: " + p.key.replace("_", " "));
  }

  function applyHeroShapeImmediate() {
    for (let i = 0; i < 4; i += 1) curMorphs[i] = tgtMorphs[i] = HERO.morphs[i];
    curScale = tgtScale = HERO.scale[0];
    curFurScale = tgtFurScale = HERO.fur;
    curCardZones.set(HERO.cards[0], HERO.cards[1], HERO.cards[2]);
    tgtCardZones.copy(curCardZones);
    catScaleRoot.scale.setScalar(curScale);
    for (let m = 0; m < morphedMeshes.length; m += 1) {
      const inf = morphedMeshes[m].morphTargetInfluences;
      if (inf) {
        for (let i = 0; i < 4; i += 1) inf[i] = curMorphs[i];
      }
    }
    if (furShellSys) furShellSys.uniforms.uFurScale.value = curFurScale;
    if (furCardMat && furCardMat.userData.uniforms) {
      furCardMat.userData.uniforms.uCardZones.value.copy(curCardZones);
      if (furCardMat.userData.uniforms.uFurScale) {
        furCardMat.userData.uniforms.uFurScale.value = curFurScale;
      }
    }
    if (poseGraph) poseGraph.setBreed(0, [0, 0, 0, 0], curScale);
  }

  // ── 10-Zone Orbit-Locking Drag-Petting + Tap Floor Walk + Laser Pointer ──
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
      NeckChest: "Snowy Chest · Purring",
      Back: "Back · Smooth stroke",
      TailBase: "Tail base · Happy lift",
      Belly: "Belly · Soft fluff trap!",
      Paws: "Paws · Sensitive!",
      Ears: "Ears · Twitching!",
      TailShaft: "Plume Tail · Ticklish!",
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

    if (toyActive && !isPetDragging) {
      const floorHits = raycaster.intersectObjects(sceneIdx === 1 ? [studioFloorMesh] : [floorMesh, studioMat], false);
      if (floorHits.length > 0) {
        const pt = floorHits[0].point.clone();
        const r = Math.hypot(pt.x, pt.z);
        if (r > 1.25) { pt.x *= 1.25 / r; pt.z *= 1.25 / r; }
        laserTargetWorld.set(pt.x, (poseGraph ? poseGraph.sampleGroundY(pt.x, pt.z).y : RUG_HEIGHT), pt.z);
        laserFollowPointer = true;
      }
    }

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
    const floorHits = raycaster.intersectObjects(sceneIdx === 1 ? [studioFloorMesh] : [floorMesh, studioMat], false);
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
      showToast("Walking over to spot");
    }
  });

  // UI Buttons & Keyboard shortcuts
  document.getElementById("btn-feed").addEventListener("click", () => doFeed());
  document.getElementById("btn-water").addEventListener("click", doWater);
  document.getElementById("btn-toy").addEventListener("click", () => doToyToggle());
  document.getElementById("btn-call").addEventListener("click", doCallButton);
  document.getElementById("btn-pose").addEventListener("click", () => setPoseByIndex(poseIdx + 1));
  document.getElementById("btn-scene").addEventListener("click", () => {
    applySceneMode(sceneIdx + 1);
    showToast(sceneIdx === 1 ? "Photo Studio backdrop" : "Cozy Sunlit Living Room");
  });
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
    if (k === "f") doFeed();
    else if (k === "w") doWater();
    else if (k === "p") doPetButton();
    else if (k === "y" || k === "l") doToyToggle();
    else if (k === "k") doCallButton();
    else if (k === "s") setPoseByIndex(poseIdx + 1);
    else if (k === "b") {
      applySceneMode(sceneIdx + 1);
      showToast(sceneIdx === 1 ? "Photo Studio backdrop" : "Cozy Sunlit Living Room");
    }
    else if (k === "t") applyTimeOfDay(timeIdx + 1, true);
    else if (k === "c") applyCam(camMode + 1);
  });

  let loopPaused = false;
  let hudAcc = 0;

  function formatMoodLabel(pgState, snapObj) {
    if (pgState.overstimStage >= 5) return "Needs Space";
    if (pgState.overstimStage >= 3) return "Tail Flicking";
    if (pgState.petZone !== "None" && isPetDragging) return "Purring (" + pgState.petZone + ")";
    if (toyActive) return "Chasing Laser";
    if (pgState.posture === "Eat_Kibble") return "Eating";
    if (pgState.posture === "Drink_Lap") return "Drinking";
    if (pgState.posture === "Groom_Face") return "Grooming";
    if (pgState.posture === "Sleep_Curl") return "Sunbeam Nap";
    if (pgState.posture === "Loaf_Rest") return "Loafing";
    if (pgState.posture === "Sit_Alert") return "Sitting Calm";
    if (pgState.posture === "Wake_Stretch") return "Stretching";
    if (pgState.locoState === "TURN_CASCADE") return "Turning";
    if (pgState.speed > 0.03) return "Gliding Walk";
    if (snapObj && snapObj.cat && snapObj.cat.sulk_timer_s > 0.2) return "Cooling Off";
    return "Calm & Cozy";
  }

  function stepWorld(dtRaw) {
    const dt = THREE.MathUtils.clamp(Number(dtRaw) || 0.016, 0.001, 0.05);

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
    if (furCardMat && furCardMat.userData.uniforms) {
      furCardMat.userData.uniforms.uCardZones.value.copy(curCardZones);
      if (furCardMat.userData.uniforms.uFurScale) {
        furCardMat.userData.uniforms.uFurScale.value = curFurScale;
      }
    }

    wasm.cat_step(dt);
    snap = readSnap();
    if (snap && audio) {
      const drained = audio.update(snap, dt);
      totalAudioEventsSeen += drained;
      const pan = THREE.MathUtils.clamp((catGroup.position.x - camera.position.x) * 0.45, -0.75, 0.75);
      audio.setSpatial(pan, camera.position.distanceTo(catGroup.position));
    }
    const audioSync = audio ? audio.getVisualSync() : null;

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
        sunbeamMat.opacity = tInfo.preset === "evening" ? 0.0 : Math.max(0.14, warmth * 0.36);
      }
      if (snap.cat && poseGraph) {
        if (snap.cat.blink_mode === "SlowBlink" && poseGraph._blinkPhase <= 0 && poseGraph._posture !== "Sleep_Curl") {
          poseGraph.triggerSlowBlink();
        }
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

    // Interactive Laser-Toy Dot physics & chase/pounce
    if (toyActive && poseGraph) {
      toyAngle += dt * 1.35;
      let tx, tz, ty;
      if (laserFollowPointer) {
        tx = laserTargetWorld.x + Math.sin(toyAngle * 5.2) * 0.014;
        tz = laserTargetWorld.z + Math.cos(toyAngle * 4.7) * 0.014;
        ty = laserTargetWorld.y;
      } else {
        tx = Math.cos(toyAngle) * 0.64 + Math.sin(toyAngle * 2.3) * 0.14;
        tz = Math.sin(toyAngle * 0.86) * 0.52;
        ty = poseGraph.sampleGroundY(tx, tz).y;
      }
      toyGroup.position.set(tx, ty + 0.002, tz);
      const pulse = 0.88 + 0.24 * Math.sin(toyAngle * 9.0);
      laserHalo.scale.setScalar(pulse);
      const [tnx, tny] = mapWorldToCoreNorm(tx, tz);
      wasm.cat_set_toy(1, tnx, tny, 0.78);
      const dToy = Math.hypot(tx - catGroup.position.x, tz - catGroup.position.z);
      if (dToy > 0.26) {
        if (poseGraph._posture === "Play_Pounce") poseGraph.requestPosture("Idle_Stand");
        poseGraph.walkTo(tx * 0.86, tz * 0.86, { gazeSlot: "ActiveToy", caution: 0.05 });
      } else if (poseGraph._posture === "Idle_Stand" && poseGraph._speedSpring.pos < 0.14) {
        poseGraph.requestPosture("Play_Pounce");
      }
    }

    // 7-Stage Layered Pose Graph
    pointerSpeed *= Math.exp(-dt * 8.0);
    if (poseGraph) {
      const baseLux = activeLightingPreset ? activeLightingPreset.lux : 0.55;
      const indoorLux = baseLux > 0.48 ? 0.52 : (baseLux > 0.28 ? 0.38 : 0.12);
      const lux = snap && snap.time && Number.isFinite(snap.time.ambient_lux)
        ? Math.max(0.10, Math.min(0.68, indoorLux * 0.85 + snap.time.ambient_lux * 0.15))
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

      applyConcentricEyePivotCompensation();
      catGroup.updateMatrixWorld(true);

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

      const uState = poseGraph.getShaderUniformState();
      const coreRipple = snap && snap.cat ? Math.max(snap.cat.skin_ripple || 0, snap.cat.back_skin_ripple || 0) : 0;
      const rippleAmp = Math.max(uState.skinRippleAmp, coreRipple);

      if (bodyMat && bodyMat.userData.uniforms) {
        bodyMat.userData.uniforms.uSkinRipple.value.set(rippleAmp, uState.skinRipplePhase);
      }
      if (furShellSys) {
        furShellSys.syncFromPoseState(uState);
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
          cm.userData.uniforms.uLidUpper.value = Math.min(0.74, uState.lidUpper + 0.08);
          cm.userData.uniforms.uLidLower.value = uState.lidLower;
        }
      }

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
    camera.aspect = window.innerWidth / Math.max(1, window.innerHeight);
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    if (bootDone && !isPetDragging) applyCam(camMode, true);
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
    const audioStats = audio ? audio.getStats() : null;
    return {
      breed: HERO.id,
      breedIdx: 0,
      sceneIdx,
      sceneName: SCENES[sceneIdx].key,
      brainMode,
      boneCount: Object.keys(bones).length,
      clipCount: Object.keys(actions).length,
      morphedCount: morphedMeshes.length,
      activeClip: pg.activeClip || "",
      posture: pg.posture || "",
      locoState: pg.locoState || "",
      pos: pg.pos || catGroup.position.toArray(),
      yaw: pg.yaw || 0,
      speed: pg.speed || 0,
      pawWorldY: Object.assign(pawWorldY, {
        minPawY: Number.isFinite(minPawY) ? Number(minPawY.toFixed(5)) : 0,
        maxPawY: Number.isFinite(maxPawY) ? Number(maxPawY.toFixed(5)) : 0,
        bellyY,
      }),
      footSlipMmPerFrame: Number(lastFootSlipMm.toFixed(3)),
      lidUpperDeg: Number(((pg.lidUpperRad || 0) * 180 / Math.PI).toFixed(2)),
      lidLowerDeg: Number(((pg.lidLowerRad || 0) * 180 / Math.PI).toFixed(2)),
      lidOpenNorm: pg.lidOpenNorm !== undefined ? pg.lidOpenNorm : 0.99,
      pupilDilation: pg.pupilDilation || 0.38,
      tailMinWorldY: pg.tailMinWorldY || 0,
      tailPuff: pg.tailPuff || 0,
      overstimStage: pg.overstimStage || 0,
      petZone: pg.petZone || "None",
      audioEventCount: totalAudioEventsSeen,
      audioDrainedCount: audioStats ? audioStats.drainedCount : 0,
      foodFill: snap && snap.room ? snap.room.food_fill : 0,
      waterFill: snap && snap.room ? snap.room.water_fill : 0,
      timeIdx,
      localHour: snap && snap.time ? snap.time.local_hour : 0,
    };
  }

  async function init() {
    try {
      setProgress(24, "Decompressing 45-bone v6 Ragdoll & high-res 2K fur maps...");
      const [catGlbBytes, flowLenTex, rootAoTex, clumpNrmTex, furCardTex, coat0, iris0] = await Promise.all([
        gunzipB64(CAT_GLB_GZ_B64),
        loadImgTexture(FLOW_LEN_B64, "image/png", false, false, false),
        loadImgTexture(ROOT_AO_B64, "image/jpeg", false, false, false),
        loadImgTexture(CLUMP_NRM_B64, "image/jpeg", false, false, false),
        loadImgTexture(FUR_CARD_B64, "image/png", false, false, false),
        loadImgTexture(COAT_RAGDOLL_B64, "image/jpeg", true, false, false),
        loadImgTexture(IRIS_BLUE_B64, "image/jpeg", true, false, false),
      ]);

      setProgress(56, "Booting Rust cat-core & live feline audio...");
      const [lo, hi] = splitMs(Date.now());
      const initRc = wasm.cat_init(HERO.core, lo, hi, -new Date().getTimezoneOffset(), 4242);
      if (initRc !== 0) throw new Error("cat_init failed with status " + initRc);
      wasm.cat_set_clock_hour(TIMES[timeIdx].hour);
      snap = readSnap();
      if (snap && snap.cat) {
        lastCoreTargetX = snap.cat.target_x;
        lastCoreTargetY = snap.cat.target_y;
      }
      manualLockTimer = 3.5;

      audio = window.createCatAudioV4({ breed: HERO.core, muted: true, recordLog: true });

      setProgress(74, "Building silky Ragdoll plumes & luminous sky-sapphire eyes...");
      const loader = new GLTFLoader();
      const catGltf = await new Promise((res, rej) => loader.parse(catGlbBytes.buffer, "", res, rej));
      const root = catGltf.scene;
      catScaleRoot.add(root);

      const env0 = getStudioEnv("daylight");
      const eyeRimMat = shaders.createEyeRimMaterial({ color: "#241712" });
      const whiskerMat = shaders.createWhiskerMaterial({ color: "#fbf7f0" });
      let lidMat = null;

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
          obj.receiveShadow = false;
          const attrKey = Object.keys(obj.geometry.attributes).find((k) => k.toLowerCase().includes("furattr")) || "_FURATTR";
          const hasFurAttr = Boolean(obj.geometry.attributes[attrKey]);
          bodyMat = shaders.createBodyMaterial({
            coatTex: coat0,
            rootAoTex,
            clumpNrmTex,
            sheenColor: HERO.sheen,
            earMelanin: HERO.earMelanin,
            noseWetness: HERO.noseWet,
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
            furScale: HERO.fur,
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
          const im = shaders.createIrisMaterial(iris0, {
            flipIrisY: -1.0,
            pupilDilation: 0.38,
            lidUpper: 0.72,
            lidLower: -0.76,
            limbusTint: new THREE.Color(0.022, 0.044, 0.088),
            tapetumColor: new THREE.Color(0.68, 0.14, 0.10),
            blueDesat: 0.96,
          });
          obj.material = im;
          if (n === "CatEye_Iris_L") { irisLMesh = obj; irisLMat = im; }
          else { irisRMesh = obj; irisRMat = im; }
        } else if (n === "CatEye_Cornea_L" || n === "CatEye_Cornea_R") {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 6;
          const cm = shaders.createCorneaMaterial({
            eyeEnvMap: env0.eyeEnvMap,
            flipIrisY: -1.0,
            lidUpper: 0.68,
            lidLower: -0.72,
            envMapIntensity: 0.78,
          });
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
          if (!lidMat) {
            const lidCoatUv = obj.geometry.attributes.uv1 ? "uv1" : (obj.geometry.attributes.uv2 ? "uv2" : null);
            lidMat = shaders.createEyelidMaterial(lidCoatUv
              ? { coatTex: coat0, coatUvKey: lidCoatUv, fallbackHex: HERO.lid, lashHex: "#1c130f" }
              : HERO.lid);
          }
          obj.material = lidMat;
          lidMeshes.push(obj);
        } else if (n.includes("Whisker")) {
          obj.castShadow = false;
          obj.receiveShadow = false;
          obj.renderOrder = 8;
          obj.material = whiskerMat;
        }
      });

      if (bodyMesh && bodyMesh.isSkinnedMesh) {
        furShellSys = shaders.createFurShellSystem(bodyMesh, {
          coatTex: coat0,
          flowLenTex,
          rootAoTex,
          furScale: HERO.fur,
          shellCount: isSoftwareGl ? 6 : 12,
          isSoftwareGl,
        });
        for (let i = 0; i < furShellSys.meshes.length; i += 1) {
          morphedMeshes.push(furShellSys.meshes[i]);
        }
      }

      for (let i = 0; i < catGltf.animations.length; i += 1) {
        const clip = catGltf.animations[i];
        actions[clip.name] = clip;
      }

      poseGraph = window.createCatPoseGraphV4(THREE, bones, actions, BREEDS, {
        rugCenterX: 0.0,
        rugCenterZ: 0.0,
        rugTopR: 0.95,
        rugBotR: 0.97,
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

      applyHeroShapeImmediate();
      applyTimeOfDay(timeIdx, true);
      applySceneMode(sceneIdx);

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
        selectBreed: async () => {
          applyHeroShapeImmediate();
          stepWorld(1 / 60);
          renderer.render(scene, camera);
        },
        setScene: (i) => { applySceneMode(i); renderer.render(scene, camera); },
        setCam: (i) => { applyCam(i, true); renderer.render(scene, camera); },
        setCamOrbit: (posArr, tgtArr, doRender = true) => {
          camTween = null;
          camera.up.set(0, 1, 0);
          camera.position.set(posArr[0], posArr[1], posArr[2]);
          controls.target.set(tgtArr[0], tgtArr[1], tgtArr[2]);
          controls.update();
          if (doRender) renderer.render(scene, camera);
        },
        setCamRaw: (posArr, tgtArr, upArr = [0, 1, 0], doRender = true) => {
          camTween = null;
          camera.up.set(upArr[0], upArr[1], upArr[2]);
          camera.position.set(posArr[0], posArr[1], posArr[2]);
          camera.lookAt(tgtArr[0], tgtArr[1], tgtArr[2]);
          camera.updateMatrixWorld(true);
          if (doRender) renderer.render(scene, camera);
        },
        setShadows: (enabled, doRender = true) => {
          studioGroup.visible = sceneIdx === 1 && !!enabled;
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
        resetCalm: async () => {
          clearToy();
          bowlFocusActive = false;
          hasPrevPaws = false;
          lastFootSlipMm = 0;
          pointerSpeed = 0;
          pointerValid = false;
          const [lo2, hi2] = splitMs(Date.now());
          wasm.cat_init(HERO.core, lo2, hi2, -new Date().getTimezoneOffset(), 4242);
          wasm.cat_set_clock_hour(TIMES[timeIdx].hour);
          wasm.cat_set_pet_zone(0, 0, 0, 0);
          snap = readSnap();
          if (poseGraph) {
            poseGraph.resetMood();
            poseGraph.setPositionAndYaw(0, 0, 0);
            poseGraph.requestPosture("Idle_Stand");
          }
          applyHeroShapeImmediate();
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
        resizeViewport: (w, h, refit = true) => {
          camera.aspect = w / Math.max(1, h);
          camera.updateProjectionMatrix();
          renderer.setSize(w, h, false);
          if (refit) applyCam(camMode, true);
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
          else if (low === "groom" || low === "groom_face") { setPoseByIndex(5); }
          else if (low === "eat" || low === "eat_kibble" || low === "feed" || low === "feed_wet") { doFeed("wet"); }
          else if (low === "feed_kibble") { doFeed("kibble"); }
          else if (low === "drink" || low === "drink_lap" || low === "water") { doWater(); }
          else if (low === "call") { doCallButton(); }
          else if (low === "pet" || low === "purr" || low === "happy_purr") { doPetButton(); }
          else if (low === "toy" || low === "laser") { doToyToggle(true); }
          else if (low === "toy_off" || low === "laser_off") { doToyToggle(false); }
          else if (low === "slow_blink") {
            wasm.cat_slow_blink();
            if (poseGraph) poseGraph.triggerSlowBlink();
          }
          stepWorld(1 / 60);
        },
        simulatePetDrag: (zoneName, strokes = 12, dt = 1 / 30, doRender = true) => {
          if (!poseGraph) return collectDebugState();
          const zKey = String(zoneName || "Chin");
          const zoneSpec = {
            Chin:      { bone: "Jaw",          loc: [0.00, 0.29,  0.22], nrm: [0, -0.7, 0.7],  dir: 0.9,  spd: 0.16, code: 1 },
            Cheek:     { bone: "Head",         loc: [0.04, 0.34,  0.21], nrm: [0.8, 0.0, 0.4], dir: 0.9,  spd: 0.16, code: 2 },
            Forehead:  { bone: "Head",         loc: [0.00, 0.38,  0.20], nrm: [0, 0.9, 0.3],   dir: 0.9,  spd: 0.15, code: 3 },
            Back:      { bone: "Spine2",       loc: [0.00, 0.28,  0.00], nrm: [0, 1.0, 0.0],   dir: 0.9,  spd: 0.24, code: 4 },
            TailBase:  { bone: "Pelvis",       loc: [0.00, 0.27, -0.15], nrm: [0, 0.9, -0.2],  dir: 0.9,  spd: 0.24, code: 5 },
            Belly:     { bone: "Belly_Pouch",  loc: [0.00, 0.13,  0.00], nrm: [0, -1.0, 0.0],  dir: -0.6, spd: 0.55, code: 6 },
            Paws:      { bone: "ForeDigits_L", loc: [0.04, 0.04,  0.10], nrm: [0, 0.5, 0.8],   dir: -0.4, spd: 0.42, code: 7 },
            Ears:      { bone: "Ear_L",        loc: [0.04, 0.39,  0.20], nrm: [0.6, 0.6, 0.2], dir: 0.5,  spd: 0.22, code: 8 },
            NeckChest: { bone: "Neck1",        loc: [0.00, 0.25,  0.14], nrm: [0, -0.2, 0.9],  dir: 0.8,  spd: 0.16, code: 9 },
            TailShaft: { bone: "Tail4",        loc: [0.00, 0.26, -0.28], nrm: [0, 0.8, -0.4],  dir: -0.5, spd: 0.45, code: 10 },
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


def build_live_game(glb_path, tex_dir, meta_path, out_html):
    t0 = time.time()
    print(f"[build_v5] Packing v5.1 Hero Ragdoll Live 3D Game from {glb_path}...")

    if not os.path.exists(meta_path):
        meta_path = os.path.join(V4_DIR, "v4_cat_meta.json")
    with open(meta_path, "r", encoding="utf-8") as f:
        cat_meta = json.load(f)

    # Single hero breed: Seal Bicolor Ragdoll (sharp 2K coat/normal/cards + 1K iris/flow/ao)
    breed_defs = [
        {
            "id": "01_ragdoll",
            "core": 0,
            "label": "Seal Bicolor Ragdoll",
            "sub": "Plush Longhair · Misty Sapphire Eyes · Gliding Stride",
            "build": "Plush Ragdoll · Soft Glide",
            "il": "iris_blue",
            "ir": "iris_blue",
            "fur": 1.28,
            "lid": "#3b271c",
            "sheen": "#f5ece0",
            "earMelanin": 0.48,
            "noseWet": 0.84,
            "morphs": [0.0, 0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "cards": [1.0, 1.0, 1.0],
            "walk": "Walk_Plush",
        }
    ]

    coat_b64, coat_sz = img_to_jpg_b64(os.path.join(tex_dir, "01_ragdoll.png"), 2048, quality=93)
    clump_nrm_b64, nrm_sz = img_to_jpg_b64(os.path.join(tex_dir, "cat_clump_nrm_1k.png"), 2048, quality=90)
    card_b64, card_sz = img_to_png_b64(os.path.join(tex_dir, "fur_card_atlas.png"), size=2048, mode="RGBA")
    iris_b64, iris_sz = img_to_jpg_b64(os.path.join(tex_dir, "iris_blue.png"), 1024, quality=94)
    flow_b64, flow_sz = img_to_png_b64(os.path.join(tex_dir, "cat_flow_len_1k.png"), size=1024, mode="RGBA")
    root_ao_b64, ao_sz = img_to_jpg_b64(os.path.join(tex_dir, "cat_root_ao_1k.png"), 1024, quality=90)

    pose_src = POSE_V5_PATH if os.path.exists(POSE_V5_PATH) else POSE_V4_FALLBACK
    with open(THREE_KIT_JS, "r", encoding="utf-8") as f:
        three_code = f.read()
    with open(WASM2JS_PATH, "r", encoding="utf-8") as f:
        wasm2js_code = f.read()
    audio_code = minify_js(AUDIO_V4_PATH)
    pose_code = minify_js(pose_src)
    shaders_code = minify_js(SHADERS_V5_PATH)
    cat_glb_gz_b64, cat_raw_b, cat_gz_b = file_to_gz_b64(glb_path)

    print(
        f"  Assets: GLB={cat_raw_b/1e6:.2f}MB(gz={cat_gz_b/1e6:.2f}MB) | "
        f"coat2K={coat_sz/1e3:.0f}KB | nrm2K={nrm_sz/1e3:.0f}KB | card2K_PNG={card_sz/1e3:.0f}KB | "
        f"iris1K={iris_sz/1e3:.0f}KB | flow1K_PNG={flow_sz/1e3:.0f}KB | ao1K={ao_sz/1e3:.0f}KB"
    )
    print(
        f"  JS: three={len(three_code)/1e3:.0f}KB | wasm2js={len(wasm2js_code)/1e3:.0f}KB | "
        f"audio={len(audio_code)/1e3:.0f}KB | pose={len(pose_code)/1e3:.0f}KB | shaders={len(shaders_code)/1e3:.0f}KB"
    )

    html = HTML_TEMPLATE
    html = html.replace("__THREE_KIT_JS__", three_code)
    html = html.replace("__WASM2JS_CODE__", wasm2js_code)
    html = html.replace("__AUDIO_V4_CODE__", audio_code)
    html = html.replace("__POSE_V5_CODE__", pose_code)
    html = html.replace("__SHADERS_V5_CODE__", shaders_code)
    html = html.replace("__BREEDS_JSON__", json.dumps(breed_defs, ensure_ascii=False))
    html = html.replace("__CAT_META_JSON__", json.dumps(cat_meta, ensure_ascii=False))
    html = html.replace("__COAT_RAGDOLL_B64__", coat_b64)
    html = html.replace("__IRIS_BLUE_B64__", iris_b64)
    html = html.replace("__FLOW_LEN_B64__", flow_b64)
    html = html.replace("__ROOT_AO_B64__", root_ao_b64)
    html = html.replace("__CLUMP_NRM_B64__", clump_nrm_b64)
    html = html.replace("__FUR_CARD_B64__", card_b64)
    html = html.replace("__CAT_GLB_GZ_B64__", cat_glb_gz_b64)

    out_dir = os.path.dirname(os.path.abspath(out_html))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)

    out_mb = os.path.getsize(out_html) / (1024 * 1024)
    print(f"[build_v5] Wrote {out_html} ({out_mb:.2f} MB) in {time.time() - t0:.2f}s!")
    return out_mb


def main():
    parser = argparse.ArgumentParser(description="Build Sunbeam Cats v5.1 Hero Ragdoll self-contained live 3D web game.")
    parser.add_argument("--glb", default=DEFAULT_GLB, help="Path to rigged v5.1 cat_v4_web.glb")
    parser.add_argument("--tex-dir", default=DEFAULT_TEX_DIR, help="Path to v5_4k_hero textures directory")
    parser.add_argument("--meta", default=DEFAULT_META, help="Path to v4_cat_meta.json")
    parser.add_argument("--out", default=DEFAULT_OUT, help="Output HTML file path")
    args = parser.parse_args()
    build_live_game(args.glb, args.tex_dir, args.meta, args.out)


if __name__ == "__main__":
    main()
