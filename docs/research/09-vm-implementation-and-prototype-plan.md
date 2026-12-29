# Remote-VM Implementation & Prototype Delivery Plan

> **Document Scope:** Concrete, empirically verified engineering plan answering the real-world delivery question: **we (the AI agents) build inside a remote Ubuntu 24.04 Linux VM with no access to your Windows PC — and with `zbr79/Cat` kept strictly local (unpushed to GitHub `origin`) for now — so how do we build, visually verify, and hand you real, clickable prototypes from Day 1 all the way to the native Windows `.exe` desktop app?**
>
> **Environment & Date Baseline:** Audited directly on this exact remote Linux VM (`devbox`, Ubuntu `24.04.5 LTS`, kernel `6.18.65`, inspected **December 29, 2026**) and reconciled with [`README.md`](./README.md), [`01`](./01-realistic-cat-model-and-ai-pipeline.md), [`03`](./03-cat-ai-brain-and-motion-architecture.md), [`04`](./04-windows-rust-engine-and-graphics.md), [`05`](./05-windows-packaging-github-updates-and-toolchain.md), [`07`](./07-cat-breeds-coats-and-behavior-catalog.md), and [`08`](./08-breed-visual-morphology-and-coat-presets.md).

---

## 1. Empirical Audit: What This Exact Linux VM Can Build & Render Right Now

Before proposing any workflow, we inspected the actual hardware, libraries, and toolchains inside this VM (strictly read-only; zero packages installed yet).

### 1.1 Audited VM Hardware & Operating System (`devbox`)

| Resource | Exact Observed Spec on This VM | Practical Implication for Building & Rendering |
| :--- | :--- | :--- |
| **OS & Kernel** | **Ubuntu `24.04.5 LTS` (Noble Numbat)**, Linux `6.18.65` (`x86_64`) | Modern glibc/Mesa 25.2 stack; compatible with official Godot `4.8-stable` and Blender `5.2 LTS` Linux binaries. |
| **CPU** | **4 cores** — `Intel(R) Xeon(R) Platinum 8581C @ 2.10 GHz` (`AVX2`, `AVX-512F/BW/VL/VNNI/BF16/FP16`, `FMA`, `AES-NI`) | Fast multi-core Rust compilation (`cargo test` / 30-day soak in seconds) and AVX-512-accelerated software rasterization (`llvmpipe`/Lavapipe) and Cycles CPU rendering. |
| **RAM & Swap** | **15 GiB RAM** (~15 GiB available, 573 MiB used) + **8.0 GiB swap** | Plenty of headroom for `cargo` LTO builds, headless Blender `5.2 LTS` scene baking, Godot asset imports, and Chromium visual verification. |
| **Disk Space** | **98 GB overlay** (`8.1 GB` used, **85 GB free**, 9% used) | Comfortably holds Rust target caches (~2–4 GB), Godot `4.8` + export templates (~1.2 GB), Blender `5.2 LTS` (~1.0 GB), and `cargo-xwin` WinSDK cache (~0.8 GB) with >75 GB to spare. |
| **GPU & Virtual Display** | **No hardware GPU** (no PCI VGA/3D device, no `/dev/dri`), **BUT `Xvfb :99` (`1280×1024×24 +GLX +RENDER`) is already running live** (`DISPLAY=:99`) | Hardware D3D12/CUDA cannot run here, **but** software OpenGL (`llvmpipe`), software Vulkan (`Lavapipe`), headless Chrome WebGL, and Blender CPU Cycles all run natively on this VM. |
| **Package Privileges** | `sudo apt-get` available (passwordless) + `Docker 29.10.0` daemon active | Missing Linux libraries (`mesa-vulkan-drivers`, `lld`, `ffmpeg`, `imagemagick`) install cleanly in ~15 seconds once you approve building. |

### 1.2 Toolchain Inventory: Ready Today vs. One-Step Additions

| Capability Area | Already Preinstalled on This VM (Exact Verified Versions) | One-Step Additions Needed Later (Zero Manual User Work) |
| :--- | :--- | :--- |
| **Rust Core & WASM** | `rustc 1.100.0`, `cargo 1.100.0`, `rustup 1.29.3` (target installed: `x86_64-unknown-linux-gnu`; `wasm32-unknown-unknown` & `x86_64-pc-windows-msvc` available in `rustup target list`) | **Prototype 0:** `rustup target add wasm32-unknown-unknown` + `wasm-bindgen-cli` (or zero-dep raw WASM ABI). *(Optional `rustup update stable` → `1.101.0`; `1.100.0` already supports Rust 2024 edition.)* |
| **Web / Prototype Harness & Automated Browser QC** | `node v22.23.5`, `npm 12.2.2`, `pnpm 12.21.0`, `yarn 1.22.22`, `bun`, **`Google Chrome 158.0.8127.36`**, **Playwright (`chromium-1255`, `firefox-1572`, `webkit-2388`)**, `Python 3.12.16` + **`Pillow 13.0.0`** | **None required for Prototype 0!** We can compile Rust → WASM, bundle a self-contained HTML app, launch it in headless Chromium on `Xvfb :99`, test clicks/events, and inspect PNG screenshots right now. |
| **Headless 3D Look-Dev & Asset Factory** | `Python 3.12.16`, `Pillow 13.0.0`, `zip`/`unzip`, `cmake 3.28.3`, `make 4.3` | **Prototype 1:** Official static **`Blender 5.2 LTS`** Linux `.tar.xz` (~350 MB from `download.blender.org` — *skip* Ubuntu `apt`'s stale `4.0.2` candidate!), `gltfpack`, `KTX-Software 4.4.2`, `ffmpeg` (`apt`: `6.1.1`), `imagemagick` (`apt`). |
| **Headless Godot 4.8 Software Rendering** | `Xvfb 2:21.1.12` (**already running on `:99`**), `libvulkan1 1.3.275.0`, Mesa `25.2.8` (`libgl1-mesa-dri`, `swrast_dri.so`), **all Godot X11 runtime libs** (`libgl1`, `libfontconfig1`, `libxcursor1`, `libxinerama1`, `libxrandr2`, `libxi6`, `libxkbcommon0`, `libasound2t64`, `libdbus-1-3`) | **Prototype 2:** `sudo apt-get install mesa-vulkan-drivers vulkan-tools` (installs Mesa `25.2.8` **Lavapipe** software Vulkan 1.4 at `/usr/share/vulkan/icd.d/lvp_icd.x86_64.json`, ~96 MB) + official **`Godot 4.8-stable`** Linux x64 binary (~70 MB). |
| **Linux → Windows x64 Native Cross-Build** | `clang 18.1.3` + `libclang1-18`, `gcc`/`g++ 13.3.0`, **`.NET SDK 8.0.134` & `10.0.115`**, `git 2.56.1`, `gh 2.103.3` | **Prototype 2:** `sudo apt-get install lld`, `rustup target add x86_64-pc-windows-msvc`, `cargo install cargo-xwin`, `Godot_v4.8-stable_export_templates.tpz` (~950 MB → `~/.local/share/godot/export_templates/4.8.stable/`), and `dotnet tool install -g vpk --version 1.2.161` (for Linux-hosted `vpk [win] pack`!). |

### 1.3 Honest Boundary Check: What This VM Can vs. Cannot Do Alone

| Task | Executable Directly on This VM? | Honest Engineering Reality & Clean Mitigation |
| :--- | :---: | :--- |
| Build & soak-test pure-Rust `cat-core` (30-day sim, saves, breed AI) | **YES (100% now)** | Runs natively in `< 5 sec` on 4 Xeon cores (`cargo test --release`). |
| Deliver clickable interactive prototypes right inside chat (WASM + WebGL/Canvas + Web Audio purr) | **YES (100% now)** | Compiled on VM, verified in Playwright Chromium on `:99`, rendered live in your chat artifact pane with **zero downloads**. |
| Scripted 3D cat mesh/rig/coat look-dev & 4K 8-panel PNG QC sheets | **YES (CPU Cycles / Lavapipe)** | Blender `5.2 LTS` CPU Cycles + Godot Lavapipe render accurate 4K PNGs (~1–8 min on CPU) for your vision model; zero Windows PC needed. |
| Cross-compile real Windows `cat_gdext.dll`, `CatEngine.exe`, `Cat.pck`, `Cat.exe`, and `Setup.exe` | **YES (from Linux!)** | `cargo-xwin` (`msvc`) + Godot Linux headless Windows export + Velopack `vpk [win] pack` produce genuine Windows x64 binaries with zero Windows VM. |
| Run 24 GB VRAM generative 3D AI weights (`Hi3DGen` / `TRELLIS.2` / `UniRig`) | **NO (0 GPU)** | Optional **1-time <\$5 cloud GPU pass** (2–4 hrs RTX 4090/L40S) only when upgrading from scripted Blender mesh to AI soft-tissue sculpt; commits only ~8–12 MB `.glb`/`.ktx2`. |
| Final real-GPU Direct3D 12 iGPU FPS, MSAA A2C hardware check, Win11 EcoQoS & SmartScreen UX | **NO (Linux CPU VM)** | Verified by **you** double-clicking our Prototype 2 Windows `.zip` / `Setup.exe` on your real Windows PC (and later automated via WARP on GitHub Actions `windows-latest` once you approve pushing). |

---

## 2. Solving "You Don't Have My PC": Three Concrete Delivery Mechanisms

Instead of making you wait weeks in the dark until a Windows CI pipeline exists, **one shared pure-Rust core (`cat-core`) built on this VM feeds three progressive delivery channels**:

```mermaid
flowchart LR
    subgraph VM["Remote Ubuntu 24.04 Linux VM (Local zbr79/Cat — Unpushed Until You Approve)"]
        CORE["Pure-Rust cat-core\nPhysiology, Borbely Sleep,\nUtility AI, Breeds 07/08, NOAA Sun"]
        WASM["Mechanism 1: WASM + Self-Contained HTML\nwasm32-unknown-unknown + Inlined JS/WebGL\nVerified by Playwright Chromium on Xvfb :99"]
        RENDER["Mechanism 2: Headless 3D Visual QC\nBlender 5.2 LTS CPU Cycles +\nGodot 4.8 Forward+ on Mesa Lavapipe"]
        XBUILD["Mechanism 3: Linux-to-Windows Cross-Build\ncargo-xwin MSVC DLL + Godot Win64 Export +\nVelopack vpk win-x64 / Portable ZIP"]
        CORE --> WASM
        CORE --> RENDER
        CORE --> XBUILD
    end

    subgraph YOU["Your Side (Zero Dev Tools Installed on Windows PC)"]
        CHAT["Instant Playable Artifact in Chat\nClick, Feed, Pet, Scrub Day/Night,\nSwitch Breeds Immediately"]
        VISION["4K 8-Panel PNG QC Sheets\nFeed to Your Frontier Vision Model\nfor Critique and Iteration"]
        WINPC["Native Windows x64 Prototype\nPrivate Test ZIP or Setup.exe ->\nLater GitHub Releases Auto-Updater"]
    end

    WASM -->|"0 Downloads"| CHAT
    RENDER -->|"Lossless 4K PNG"| VISION
    XBUILD -->|"Private Delivery or GH Release"| WINPC
```

### 2.1 Mechanism 1 — Instant Interactive Prototypes Right Inside This Chat (Zero User Installs)

Because this environment supports **self-contained `.html` interactive artifacts** (`UserFacing: true`) rendered directly beside the conversation — and our VM already has `rustc 1.100.0`, `node v22.23.5`, and Playwright Chromium — we can give you a **real, playable, clickable cat prototype running our actual Rust brain inside your browser pane** without touching your Windows PC or pushing anything to GitHub:

1. **Zero-Throwaway Rust Brain (`cat-core` → `wasm32-unknown-unknown`):**
   - `cat-core` (`#![forbid(unsafe_code)]`, zero OS/GPU dependencies) compiles to a tiny WebAssembly module via `cargo build --release --target wasm32-unknown-unknown -p cat-wasm` using `opt-level = "z"`, `lto = true`, `codegen-units = 1`, `panic = "abort"`, and `strip = true` (~**45–120 KB** raw `.wasm`).
   - A tiny thin bridge crate (`crates/cat-wasm`) exposes deterministic functions (`tick_sim(dt_sec)`, `fast_forward(minutes)`, `apply_pet(zone, velocity)`, `serve_food(wet_or_dry)`, `refill_water()`, `select_breed(breed_id)`, `get_frame_snapshot_json()`) directly from the **exact same Rust state machine** that will later power `cat_gdext.dll` on Windows.
2. **100% Self-Contained Single-File HTML Artifact (No `localhost`, No External CDNs):**
   - Servers started on this remote VM cannot be reached from your Windows PC's `localhost`, and sandboxed artifact frames should never rely on flaky external CDNs.
   - Instead, our VM build script **base64-inlines the compiled `.wasm` binary** (decoded locally with `WebAssembly.instantiate(bytes)`) plus a compact, zero-CDN **WebGL2 / Canvas2D room & articulated cat renderer** and a **Web Audio API breathing-coupled purr synthesizer** (26 Hz fundamental + 52/78/140 Hz laptop-audible harmonics mirroring `cat-audio-dsp`) into **one standalone `.html` artifact** (~200–450 KB total).
3. **Autonomous Pre-Handoff Verification on This VM:**
   - Before handing you any HTML prototype, we launch it inside this VM's preinstalled **Playwright Chromium (`chromium-1255`)** on `Xvfb :99`, execute scripted interactions (scrubbing clock 06:00 → 15:00 → 23:00, clicking Wet Food, over-petting belly to trigger Stage 4–6 warnings, switching Orange Tabby → Siamese → Calico → British Shorthair), assert **zero JS/WASM runtime errors**, and visually inspect rendered PNG snapshots ourselves.
4. **What You Can Click & Feel Immediately:**
   - Watch the window sunbeam drift across the hardwood floor and rug as you scrub the 24-hour clock (or watch in real time), seeing the cat seek 30–38 °C warmth and cycle through polyphasic NREM/REM naps.
   - Feed wet food vs. dry kibble and watch the moisture-coupled hydration ODE change her water-bowl visits.
   - Pet different body zones (chin/cheeks vs. spine vs. forbidden belly) at slow vs. fast strokes and watch the **6-stage feline overstimulation ladder** fire live alongside her ears, tail, pupils, and purr audio.
   - Flip live between **Orange Tabby, Siamese, Calico, and British Shorthair** (using the exact Feline Five offsets & coat palettes from [`07`](./07-cat-breeds-coats-and-behavior-catalog.md) and [`08`](./08-breed-visual-morphology-and-coat-presets.md)) and inspect the real-time Utility AI decision scores.

### 2.2 Mechanism 2 — Headless Linux Visual Rendering & 4K Vision-Model QC Verification

You do **not** need a Windows PC (nor do we need to push to GitHub) to produce and audit photorealistic 3D renders and standardized **4K (`3840×2160`, 4×2 of `960×1080`) 8-panel QC sheets (`P1`–`P8`)** for your stronger vision model:

1. **Path A — Headless Blender `5.2 LTS` Look-Dev & Asset Factory (Runs Right Here on Xeon AVX-512 CPU):**
   - Download the official self-contained `blender-5.2.x-linux-x64.tar.xz` (~350 MB, bundles its own Python) into `/home/<user>/.local/opt/blender-5.2` (leaving the git repo clean!).
   - Run completely headless via:
     ```bash
     blender -b --python tools/blender/build_and_render_qc.py -- --breed orange_tabby --out artifacts/qc-blender-p1.png --samples 64
     ```
   - **Cycles CPU** (default when no GPU device is configured in Blender `5.2 LTS`) + OpenImageDenoise renders physically accurate `IOR 1.38` corneal refraction, backlit ear pinna SSS, and fur shell lighting at 64–128 denoised samples in ~1–4 minutes per 4K sheet on our 4 AVX-512 cores (verified late-2026 CPU benchmark: an unoptimized 512-sample 1600×1000 scene takes ~8 min on CPU vs. 9.6 s on an L40S cloud GPU — so 64–96 denoised samples is fast and crisp for iterative anatomy/lighting checks!). For 10-second rapid geometry checks, Blender **EEVEE** also runs under `DISPLAY=:99` via Mesa `llvmpipe`.
2. **Path B — Real Godot `4.8-stable` Engine `--capture-qc-sheet` on Mesa Lavapipe Software Vulkan:**
   - **Verified Godot 4.x technical trap (from `05` & Nov 2026 CLI testing):** Passing `godot --headless` forces `--display-driver headless` + the `dummy` renderer, where the viewport texture is `null` and screenshots hang forever.
   - **Verified Linux solution on THIS VM:** Because `Xvfb :99` and all Godot X11 runtime libraries (`libgl1`, `libxcursor1`, `libxinerama1`, `libxrandr2`, `libxi6`, `libfontconfig1`, `libvulkan1`) are **already preinstalled**, installing one Ubuntu package — `sudo apt-get install -y mesa-vulkan-drivers` (`25.2.8-0ubuntu0.24.04.5`, ~96 MB) — adds Mesa's software Vulkan 1.4 driver (**Lavapipe**, `/usr/share/vulkan/icd.d/lvp_icd.x86_64.json`).
   - Exact zero-GDScript capture command on this VM:
     ```bash
     VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json \
     xvfb-run -a -s "-screen 0 1280x720x24" \
       godot --path godot --rendering-driver vulkan --audio-driver Dummy \
       -- --capture-qc-sheet --seed 42 --out artifacts/qc-godot-sheet.png
     ```
   - **Byte-Deterministic Visual Diffing:** Mesa Lavapipe renders Godot's exact **Forward+** shader pipeline (12–32 MSAA A2C fur shells, optical eyes, ear SSS, Coat Genome) byte-deterministically across Linux runs (~20–60 s for all 8 panels), letting us run `magick compare -metric AE -fuzz 1%` before surfacing `qc-sheet.png` + `qc-sheet.json` directly as an image artifact for your frontier vision model!

### 2.3 Mechanism 3 — Producing Real Native Windows `.exe` Prototypes Directly From This Linux VM

Even while `zbr79/Cat` remains **100% local and unpushed to GitHub**, this Linux VM can compile and package a **real, runnable Windows x64 `.exe` + `cat_gdext.dll` + `Cat.pck` (and even a Velopack `Setup.exe`)** without touching your PC or spinning up a Windows VM!

#### Step A — Cross-Compiling Rust `cat_gdext.dll` & `Cat.exe`: `cargo-xwin` (`msvc`) vs. `mingw-w64` (`gnu`)

A critical late-2025/2026 upstream milestone makes this dramatically cleaner than older guides suggest: **`godot-rust` (`gdext v0.5.6`) eliminated its `bindgen` / LLVM / C-compiler dependency**, generating Godot bindings purely from JSON inside Rust! Only the final Windows DLL link step (plus `cat-win32` Win32/DXGI calls) needs Windows CRT & SDK import libraries.

| Cross-Compile Target on Ubuntu 24.04 | Setup Required on This VM | Godot `4.8` `gdext` & `windows-rs` Compatibility | Windows Defender & ABI Verdict | Recommendation |
| :--- | :--- | :--- | :--- | :---: |
| **`x86_64-pc-windows-msvc` via `cargo-xwin` + `lld`** | `sudo apt-get install lld`, `rustup target add x86_64-pc-windows-msvc`, `cargo install --locked cargo-xwin` (~800 MB Microsoft CRT/WinSDK cached in `~/.cache/cargo-xwin`) | **100% exact ABI match** with official Godot `4.8` Windows binaries (MSVC-built) and seamless linking for `windows-rs` (`DXGI_STATUS_OCCLUDED`, Win11 EcoQoS, `ReplaceFileW`). | Produces genuine MSVC PE binaries (`lld-link`); **dramatically fewer Windows Defender false positives** than MinGW DLLs; identical target triple to GitHub Actions `windows-latest`. | **PRIMARY (Locked)** |
| **`x86_64-pc-windows-gnullvm` (`llvm-mingw`)** | Docker image (`ufoot/godot-rust-cross-compiler`) or `llvm-mingw` release tarball | Works for pure-Rust `gdext` (proven in `godot-rust-cross-compiler`), uses UCRT. | Good container fallback, but adds Docker layer complexity and still diverges from `windows-latest` MSVC target. | Backup / Docker option |
| **`x86_64-pc-windows-gnu` (`mingw-w64`)** | `sudo apt-get install mingw-w64` (`11.0.1`), `rustup target add x86_64-pc-windows-gnu` | Works for basic C-ABI `gdext` exports, but can hit static/import-lib friction with modern Win11 SDK APIs & `libgcc_s_seh` unwinding quirks. | **Higher Windows Defender heuristic false-positive rate** on unsigned MinGW-linked PE binaries; mismatches official MSVC CI target. | Diagnostic fallback only |

Exact cross-compile commands on this VM:
```bash
cargo xwin build --release --target x86_64-pc-windows-msvc -p cat-godot -p cat-launcher
# Outputs:
#   target/x86_64-pc-windows-msvc/release/cat_gdext.dll   (real Windows MSVC x64 DLL)
#   target/x86_64-pc-windows-msvc/release/cat_launcher.exe (thin ~1.5 MB Windows launcher -> Cat.exe)
```

#### Step B — Exporting a Real Windows `.exe` + `.pck` Headlessly From Linux Godot `4.8`

Godot's Linux binary natively exports Windows executables using Godot's official cross-platform export templates — **zero Windows OS required**:
1. Download `Godot_v4.8-stable_linux.x86_64.zip` (~70 MB) and `Godot_v4.8-stable_export_templates.tpz` (~950 MB, standard ZIP archive) into `/home/<user>/.local/opt/` and unpack `templates/*` into `~/.local/share/godot/export_templates/4.8.stable/`.
2. Ensure `godot/cat.gdextension` maps `windows.release.x86_64 = "res://bin/cat_gdext.dll"` and `godot/export_presets.cfg` sets `binary_format/embed_pck=false` (keeping `Cat.pck` separate for small Velopack Zstd deltas).
3. Export the native Windows build directly on Linux:
   ```bash
   cp target/x86_64-pc-windows-msvc/release/cat_gdext.dll godot/bin/
   godot --headless --path godot --import
   godot --headless --path godot --export-release "Windows Desktop" /home/<user>/zbr79/Cat/build/win64/CatEngine.exe
   cp target/x86_64-pc-windows-msvc/release/cat_launcher.exe build/win64/Cat.exe
   cp godot/bin/cat_gdext.dll build/win64/
   ```
   *(Note: `--headless` works cleanly for `--import` and `--export-release` because exporting packs files and stamps the Windows template executable without rendering frames!)*

#### Step C — Packaging & Private Delivery (Before You Approve Pushing to GitHub)

Because **`.NET SDK 8.0.134` and `10.0.115` are already preinstalled** on this VM — and verified against Velopack's official cross-compiling documentation (`docs.velopack.io/packaging/cross-compiling`) — Velopack supports building Windows packages right on Linux via `vpk [win]`:
```bash
dotnet tool install -g vpk --version 1.2.161
vpk [win] pack --runtime win-x64 -u CatCompanion -v 0.1.0 -p build/win64 -e Cat.exe -o dist/ \
  --packTitle "Cat Companion" --delta BestSize
```
*(Signing note: unsigned alpha builds work out of the box on Linux; in Phase 1, `Velopack 1.3+` adds cross-platform `--azureTrustedSignFile`, or GitHub Actions `windows-latest` handles native signing.)*

**How You Receive Early Windows Test Builds While Keeping GitHub Unpushed:**
1. **Local Portable `.zip` or `Setup.exe` Built on VM:** Stays strictly inside `/home/<user>/zbr79/Cat/dist/` (gitignored, never pushed).
2. **Private Handoff Only When You Ask:** When Prototype 2 is ready for you to double-click on your Windows PC, we can either upload the signed-hash `CatCompanion-proto2-win64.zip` + `SHA256SUMS.txt` into a **private folder in your connected Google Drive** (`gdrive` plugin, already linked to your account) or attach the file resource — giving you a private 1-click download to your Windows PC with **zero public GitHub push**!
3. **Seamless Flip to GitHub Releases Later:** The moment you approve `git push origin main` + tagging `v0.1.0`, the exact same Rust crates and Godot project switch seamlessly to GitHub Actions (`windows-latest` native MSVC) and automated Velopack GitHub Releases (`05`).

### 2.4 Honest Strategic Check: Why Dual-Delivery Gives You the Best of Both Worlds

A fair question is: *"If we can preview in HTML/WASM right away, why not make the whole final project a web app — or conversely, why spend time on an HTML prototype if the final app is native Windows?"*

| Architecture Layer | Written Once & Shared Across Prototypes 0–3? | Web Prototype Role (Prototypes 0–1) | Native Windows App Role (Prototypes 2–3) |
| :--- | :---: | :--- | :--- |
| **`cat-core` (Physiology, Borbély Sleep, Hydration ODE, Utility AI, Feline Five, 16 Breeds, NOAA Sun, `.cat` Saves, 30-Day Soak)** | **YES — 100% IDENTICAL RUST CODE** | Compiled to `.wasm` (~45–120 KB) so you feel the real brain live in chat on Day 1. | Compiled into `cat_gdext.dll` (`x86_64-pc-windows-msvc`). |
| **`CatVisualGenome` (80 B: `CoatGenome` 32 B + `EyeGenetics` 16 B + `BreedMorphs` 32 B) & `BreedBehaviorProfile` (`07`/`08`)** | **YES — 100% IDENTICAL DATA** | Drives instant breed & coat switching in the interactive sandbox. | Drives Godot `4.8` D3D12 fur/eye shaders & shape keys. |
| **Purr Acoustics Math (25–30 Hz + Laptop Harmonics)** | **YES — SAME DSP MODEL** | Lightweight Web Audio mirror so you can audition purr response while petting. | Lock-free `cat-audio-dsp` + 48 kHz Opus room foley. |
| **3D Cat Mesh, 64-Joint Rig, Fur Shells, Eyes (`Blender 5.2 LTS`)** | **YES — SAME PRODUCTION ASSETS** | Audited via 4K 8-panel PNG QC sheets rendered headless on this VM. | Exported via `gltfpack` + `ktx create` into `Cat.pck`. |
| **Presentation Shell** | **Prototype-Only (~600–900 LOC JS/HTML)** | Thin disposable sandbox UI in chat — gives immediate tactile feedback for ~1 day of effort. | **Godot `4.8` D3D12 + `cat-win32`**: 12–32 MSAA A2C fur shells, **0.0% GPU DXGI occlusion + EcoQoS**, Compact Corner Perch, NTFS `ReplaceFileW` crash-proof saves. |

**Bottom Line:** Keeping the final product a **native Windows Godot `4.8` + Rust app** preserves photorealistic D3D12 fur, whisper-quiet laptop iGPU power (`<5%` / `0.0%` occluded), native always-on-top corner perch ergonomics, and crash-proof local `.cat` files — while **Prototype 0's WASM/HTML shell** removes the "blind build" delay completely so you can play with and steer the cat's personality from session one!

---

## 3. Concrete Step-by-Step Prototype Roadmap (`Prototype 0` → `Prototype 3`)

Every stage below has a **tangible artifact you can directly click, inspect, or run**, plus strict engineering exit gates before advancing.

### Prototype 0 — "Living Cat Brain + Interactive Breed & Day/Night Sandbox"
* **Timeline & Location:** **~1–2 sessions**, built & verified **100% locally on this Linux VM** (zero Windows PC needed, zero GitHub push, zero cloud GPU, \$0).
* **What We Build:**
  1. **Production Rust Workspace (`crates/cat-core` + `crates/cat-wasm`):**
     - Homeostatic physiology ODEs (hunger, moisture-coupled wet/dry hydration, energy, thermal comfort targeting 30–38 °C sunbeam spots, social affinity, petting stimulation load).
     - Borbély polyphasic sleep engine (~14.7 h/day across ~25 min NREM / ~6 min REM dream micro-twitches).
     - IAUS Utility AI + hysteresis + top-K softmax + 3-tier interrupts + deterministic **5-minute offline catch-up** (`< 0.2 ms` per 24 h) + **>18 h Zero-Guilt Safety Floor**.
     - **4 Launch-Ready Selectable Breeds/Coats** (using real Feline Five offsets, vocalization multipliers, thermal weights & visual palettes from `07`/`08`): **Orange Mackerel Tabby**, **Siamese (Colorpoint)**, **Calico ("Tortie")**, and **British Shorthair**.
     - Automated **30-day headless Monte Carlo soak test** (`cargo test -p cat-core --release` — verifies 0 starvation, 0 state thrashing, realistic ~14–16 h daily sleep distribution across all 4 breeds).
  2. **Self-Contained Interactive Sandbox Artifact (`cat_proto0_sandbox.html`, `UserFacing: true`):**
     - Embeds the base64-inlined `cat-core` `.wasm` binary + interactive sunlit room canvas (animated anatomical cat blockout showing posture, ear angle, pupil dilation, tail wave, whisker/REM twitch, and coat markings) + 24-hour sunbeam clock scrubber + Wet/Dry Food & Water buttons + clickable **Body-Zone Petting Pad** (chin/cheeks, head, back, belly) with stroke-speed sensing and live **6-stage overstimulation cues** + Web Audio purr synthesizer toggle + live Mood/Utility-AI/Save-Export inspector.
     - Verified headlessly in Playwright Chromium (`Xvfb :99`) before delivery.
* **What You Test & Approve (Gate 0):** You click directly inside the chat artifact pane — scrub morning → afternoon → night, feed wet vs. dry food, pet until she warns you gently, switch between Siamese and British Shorthair, and confirm *"Yes, she already thinks and feels like a real cat!"*

### Prototype 1 — "First Realistic 3D Cat Look-Dev & 4K Vision-Model QC Sheet"
* **Timeline & Location:** **~2–3 sessions** on this Linux VM (Tier 1A: \$0), with optional **Tier 1B (<\$5 one-time cloud GPU pass)** for AI soft-tissue sculpt upgrade.
* **What We Build:**
  1. **VM Asset Factory Setup:** Download official static **Blender `5.2 LTS`** Linux tarball (`~350 MB`) + `gltfpack` + `KTX-Software 4.4.2` outside the git tree (`~/.local/opt/`).
  2. **Tier 1A — Scripted Headless Blender Anatomical DSH Cat (\$0 Right Here):**
     - Pure-Python `bpy` pipeline constructing the locked **4-sub-mesh topology** (`Cat_BodyFur`, `Cat_FaceMorph`, `Cat_Eyes`, `Cat_AccentCards`) bound to the **64-deform-joint skeleton + 14 facial morph targets** (`01`/`04`).
     - Optical two-layer eyes (`IOR 1.38` cornea, slit-to-saucer iris, *tapetum lucidum*, wet tear meniscus), thin backlit ears with Henry's pocket, separated toes, 4-row whiskers, and procedural **`CatVisualGenome` / `CoatGenome` shader presets** for Orange Tabby, Siamese, Calico, and British Shorthair (`08`).
     - Renders our standardized **4K (`3840×2160`) 8-panel QC contact sheet (`P1`–`P8`)** + `qc-sheet.json` using Blender `5.2 LTS` Cycles CPU (denoised) and surfaces it directly as a viewable PNG artifact!
  3. **Tier 1B — Optional AI Sculpt & Neural Skin Upgrade (<\$5 Cloud RTX 4090/L40S Pass):**
     - Only after Tier 1A's topology, rig, and QC harness are locked: run `Hi3DGen` / `TripoSG` (MIT) + `UniRig` Stage 2 (MIT) on a temporary 2–4 hr cloud GPU, shrinkwrap our clean quad cage onto the organic sculpt, bake tangent/comb/AO maps, and commit only the optimized **≤12 MB `.glb` + `.ktx2`** files into `zbr79/Cat`.
* **What You Test & Approve (Gate 1):** You grab our rendered `qc-sheet.png` + `qc-sheet.json`, feed them to your stronger vision-capable AI model, hand us its structured `BLOCKER`/`MAJOR` critique, and we iterate until **all 8 panels score ≥ 8.5/10** with zero uncanny-valley flags!

### Prototype 2 — "First Playable Native Windows `.exe` Vertical Slice (`v0.1`)"
* **Timeline & Location:** **~3–5 sessions**, compiled & visually verified on this Linux VM via **Mechanism 2 (Lavapipe)** + **Mechanism 3 (`cargo-xwin` + Godot Linux Win64 export)** — still **zero GitHub push required**!
* **What We Build:**
  1. **VM Cross-Build & Vulkan QC Setup:** Install `mesa-vulkan-drivers` (`25.2.8` Lavapipe), `lld`, `ffmpeg`, `imagemagick`, `cargo-xwin`, `Godot 4.8-stable` Linux + Windows export templates, and `vpk` (`1.2.161`).
  2. **Native Rust + Godot `4.8` Integration (`crates/cat-godot`, `cat-audio-dsp`, `cat-win32`, `cat-launcher`):**
     - Wire `cat-core` (unchanged from Prototype 0!) into `gdext v0.5.6` (`cat_gdext.dll`, zero GDScript), 3-bone digitigrade IK + `SO(3)` springs, 12–32 MSAA A2C fur shells + 16-slot petting furrow buffer (`512 B`), optical eyes, sunlit room corner with drifting NOAA sunbeam, wet/dry feeding, J-scoop water lapping, 6-stage petting cascade, breathing-coupled Rust purr DSP + 48 kHz Opus foley, and NTFS `ReplaceFileW` `%APPDATA%\CatCompanion\saves\active.cat` saves.
  3. **Linux Software-Vulkan Gate → Cross-Compiled Windows Build:**
     - Run `godot --rendering-driver vulkan` under `Xvfb` + Mesa Lavapipe to emit the real **Godot engine 4K QC sheet (`P1`–`P8`)** and verify curled-donut fur sorting + shaders before building Windows artifacts.
     - Cross-compile `cat_gdext.dll` + `Cat.exe` via `cargo xwin build --release --target x86_64-pc-windows-msvc`, export `CatEngine.exe` + `Cat.pck` via Linux Godot headless, and package `CatCompanion-v0.1-win64-portable.zip` (and optional `vpk [win]` `Setup.exe`) + `SHA256SUMS.txt`.
* **What You Test & Approve (Gate 2):** We hand you the private Windows test build (e.g., via your connected Google Drive folder on request); you double-click `Cat.exe` on your real Windows PC (clicking SmartScreen *More info → Run anyway* for this unsigned alpha), check real-GPU D3D12 fur smoothness, laptop fan silence, audio purring, and run `Cat.exe --capture-qc-sheet` once on your real GPU for final vision-model confirmation!

### Prototype 3 — "GitHub Releases Auto-Updating Desktop Companion (`v1.0`)"
* **Timeline & Location:** Triggered **only when you explicitly approve pushing `zbr79/Cat` to GitHub `origin`** (~4–6 weeks polish after Prototype 2).
* **What We Build:**
  1. Push local repo + enable the 6-stage **GitHub Actions (`windows-latest`) CI/CD workflow** (`05`) compiling natively on Windows Server 2025 + Visual Studio 2026 (\$0 on public repo).
  2. Ship Velopack `CatCompanion-win-Setup.exe` (~65–110 MB) + zero-API-limit Ed25519-signed CDN feed (`feed-win-x64.json`, ~2–12 MB Zstd delta updates) + 30-second crash-loop auto-rollback.
  3. Add **Dual-Mode Windows UX** (Cozy Room ↔ **Compact Corner Perch** + 1-click **Focus Mode** at 15 FPS `<5%` iGPU + fullscreen-game auto-suspend), full ~30-clip feline motion bank (`SLEAP+Anipose`), 4-week trust arc, circadian habit learning, Polaroid album, 1-click `.cat` Export/Import, and Phase-1 Code Signing (**SignPath Foundation** \$0 OSS or **Azure Artifact Signing** \$9.99/mo).
* **What You Test & Approve (Gate 3):** 1-click install from `https://github.com/zbr79/Cat/releases/latest`, quiet background delta update test preserving your `.cat` save untouched, and all-day silent coexistence on your Windows desktop.

### 3.1 Master Prototype Summary & Exit-Gate Matrix

| Stage | Primary Deliverable You Touch | Built Where? | Needs Your Windows PC? | Needs GitHub Push? | Hard Engineering Exit Gate |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Prototype 0** *(1–2 sessions)* | Interactive `cat_proto0_sandbox.html` artifact right inside chat (**real Rust `cat-core` WASM**) | **This Linux VM** | **No** (browser/chat pane) | **No** | 30-day soak passes (`0` failures across 4 breeds); Playwright Chromium checks pass; petting/feeding/sunbeam feel natural. |
| **Prototype 1** *(2–3 sessions)* | **4K 8-panel PNG QC sheets (`P1`–`P8`)** + `qc-sheet.json` + optimized `.glb`/`.ktx2` | **This Linux VM** *(+ optional <\$5 cloud GPU)* | **No** (image artifacts in chat) | **No** | Your frontier vision model scores all 8 panels **≥ 8.5/10** with `0` `BLOCKER` anatomy/eye/fur defects. |
| **Prototype 2** *(3–5 sessions)* | Real Windows **`CatEngine.exe` + `Cat.pck` + `cat_gdext.dll` + `Cat.exe`** (`.zip` / `Setup.exe`) | **This Linux VM** (`cargo-xwin` + Godot Win64 + Lavapipe QC) | **Yes — 1st real-PC test** (double-click only, 0 dev tools) | **No** (private handoff) | Lavapipe 4K QC passes; boots cleanly on your Windows PC; `<5%` iGPU idle / `0%` occluded; `.cat` save survives restart. |
| **Prototype 3** *(`v1.0`)* | Signed **`CatCompanion-win-Setup.exe`** on GitHub Releases + Zstd delta auto-updates | **GitHub Actions (`windows-latest`)** | **Yes** (1-click install) | **Yes** (when you approve) | Clean delta update preserves `%APPDATA%\CatCompanion\saves\active.cat`; Dual-Mode Corner Perch & Focus Mode verified. |

### 3.2 Concrete Repository & Out-of-Tree VM Tooling Layout

Keeping heavy binaries outside `zbr79/Cat` ensures the git repository stays clean, fast, and lightweight while staying strictly local (unpushed) on this VM:

```text
/home/<user>/.local/opt/              # OUT OF GIT — VM-only build/render tools (~4.2 GB max of 85 GB free)
├── blender-5.2/                           # Static Blender 5.2 LTS (~1.0 GB unpacked) — Prototype 1
├── godot-4.8/godot                        # Official Godot 4.8-stable Linux x64 (~150 MB) — Prototype 2
├── gltfpack + ktx                         # Meshopt & KTX-Software 4.4.2 CLIs (~60 MB) — Prototype 1
└── ~/.local/share/godot/export_templates/4.8.stable/   # Win64 + Linux templates (~1.1 GB) — Prototype 2
~/.cache/cargo-xwin/                       # Cached Microsoft CRT + WinSDK (~800 MB) — Prototype 2

/home/<user>/zbr79/Cat/               # STRICTLY LOCAL GIT REPO (never pushed until you approve)
├── Cargo.toml                             # Workspace root (shared across WASM, Linux QC, and Win64 MSVC)
├── crates/
│   ├── cat-core/                          # Pure Rust (#![forbid(unsafe_code)]): mind, breeds, NOAA sun, .cat saves
│   ├── cat-wasm/                          # Thin wasm32-unknown-unknown cdylib bridge (Prototype 0)
│   ├── cat-audio-dsp/                     # Lock-free breathing-coupled purr DSP (Prototype 2)
│   ├── cat-win32/                         # DXGI occlusion, Win11 EcoQoS, ReplaceFileW NTFS saves (Prototype 2)
│   ├── cat-godot/                         # gdext v0.5.6 cdylib -> libcat_gdext.so (Linux QC) / cat_gdext.dll (Win64)
│   └── cat-launcher/                      # Thin ~1.5 MB Velopack watchdog launcher -> Cat.exe (Prototype 2)
├── web-proto/                             # Prototype 0 builder -> bundles base64 .wasm + HTML/WebGL + WebAudio
├── tools/
│   ├── blender/                           # Headless bpy mesh, 64-joint rig, CoatGenome & 4K QC render scripts
│   └── verify/                            # Playwright Chromium smoke tests + Lavapipe QC diff runner
├── godot/                                 # Godot 4.8 project (project.godot, cat.gdextension, export_presets.cfg, shaders)
├── dist/                                  # GITIGNORED — local cross-compiled Windows .zip / Setup.exe & QC PNGs
└── docs/research/                         # Architecture & ethology library (01–09 + README.md)
```

#### Staged VM Tooling & Disk Budget (Zero Premature Installs)

| Stage (Triggered Only When You Say Go) | Exact Packages / Static Tools Added to This VM | Install Time | Disk Used (of 85 GB Free) |
| :--- | :--- | :---: | :---: |
| **Stage 0 (Prototype 0)** | `rustup target add wasm32-unknown-unknown` + `wasm-bindgen-cli` *(or zero-dep raw C-ABI WASM)* | ~15–45 s | **~0.2 GB** |
| **Stage 1 (Prototype 1)** | Official static `Blender 5.2 LTS` `.tar.xz`, `gltfpack`, `KTX-Software 4.4.2`, `apt: imagemagick` | ~60 s | **+1.3 GB** |
| **Stage 2 (Prototype 2)** | `apt: mesa-vulkan-drivers vulkan-tools lld ffmpeg`, `rustup target add x86_64-pc-windows-msvc`, `cargo-xwin`, `Godot 4.8-stable` + `.tpz` templates, `dotnet tool install -g vpk --version 1.2.161` | ~2–3 min | **+2.7 GB** |
| **Total VM Footprint** | Complete end-to-end Rust + WASM + Blender + Godot Lavapipe + Windows MSVC cross-build factory | ~4 min total | **~4.2 GB (~5% of free disk)** |

### 3.3 Prototype 0 Technical Contract: `cat-wasm` Build Profile & Automated Playwright Gate

To guarantee Prototype 0 loads instantaneously in your chat artifact viewer and behaves identically to the native Windows engine:

1. **Compact WASM Profile (`Cargo.toml`):**
   ```toml
   [profile.wasm-release]
   inherits = "release"
   opt-level = "z"
   lto = true
   codegen-units = 1
   panic = "abort"
   strip = true
   ```
   Compiling `cat-core` + `cat-wasm` with this profile keeps the embedded `.wasm` binary around **~45–120 KB** (~60–160 KB base64-inlined inside the single `.html` artifact), loading and instantiating in `< 15 ms` with zero network fetches.
2. **Single Shared `FrameSnapshot` Contract:** Both `cat-wasm` (Prototype 0) and `cat-godot` (Prototype 2) read the **exact same `cat-core` snapshot struct** — containing posture state, 2D/3D room coordinates, NOAA sunbeam polygon & lux, pupil dilation (`0.08` bright slit → `0.95` dim saucer), ear rotation pitch/yaw, tail tension & curl, purr frequency/amplitude, active 6-stage overstimulation cue (`0..6`), active `CatVisualGenome` + `BreedArchetypeId`, and top-3 Utility AI motivation scores.
3. **Autonomous Headless Verification Before Delivery (Playwright on `Xvfb :99`):** Every Prototype 0 build runs `python3 tools/verify/smoke_proto0.py` against this VM's preinstalled **Playwright `chromium-1255`** on `DISPLAY=:99`:
   - Loads the generated standalone `cat_proto0_sandbox.html` via `file://` (proving **zero CDN / zero localhost dependency**).
   - Fails immediately on any `pageerror`, `console.error`, or WASM trap.
   - Drives scripted clicks across: *(a)* 24-hour sunbeam clock scrub (`07:00`, `14:30`, `22:00`), *(b)* Wet Food vs. Dry Kibble + Water refill, *(c)* rapid belly petting confirming Stage 4–6 overstimulation warnings trigger cleanly without negative NaN states, and *(d)* switching Orange Tabby → Siamese → Calico → British Shorthair confirming distinct vocal/thermal/activity telemetry.
   - Captures verification screenshots to inspect layout, readability, and contrast before handing the artifact to you.

### 3.4 Linux → Windows Cross-Build & Headless QC Verification Checklist (Prototype 2)

Cross-compiling and rendering on Linux introduces four well-known pitfalls; our build scripts enforce concrete guards for every one:

1. **Dual-Platform `godot/cat.gdextension` Mapping:** List **both** the Linux Lavapipe QC library (`libcat_gdext.so`, built natively on this VM) and the cross-compiled Windows MSVC library (`cat_gdext.dll`, built via `cargo-xwin`) inside one `.gdextension` manifest so the exact same Godot project renders QC sheets on Linux and exports cleanly to Windows:
   ```ini
   [libraries]
   linux.release.x86_64   = "res://bin/libcat_gdext.so"
   windows.release.x86_64 = "res://bin/cat_gdext.dll"
   ```
2. **Linux-Side PE/DLL Export Verification Before Handoff:** Immediately after `cargo xwin build --release --target x86_64-pc-windows-msvc`, run `file` and `llvm-objdump -p target/x86_64-pc-windows-msvc/release/cat_gdext.dll` right here on Linux to verify: *(a)* PE32+ x86-64 DLL header, *(b)* exported `gdext_rust_init` entry symbol present, and *(c)* import table links only standard Windows OS DLLs (`KERNEL32.dll`, `USER32.dll`, `dxgi.dll`, `VCRUNTIME140.dll`/UCRT — zero stray MinGW `libgcc`/`libwinpthread` runtime DLLs!).
3. **Godot CLI Relative-Path Export Guard:** Per Godot 4.x command-line documentation, `--export-release` resolves relative output paths relative to the directory containing `project.godot` (not the shell's working directory). Always pass absolute paths (`--export-release "Windows Desktop" /home/<user>/zbr79/Cat/build/win64/CatEngine.exe`) and verify `CatEngine.exe` + `Cat.pck` + `cat_gdext.dll` exist and are non-empty.
4. **Bounded `Xvfb` Software-Vulkan Execution:** Late-2026 container testing notes `xvfb-run` can occasionally hang before Godot attaches; wrap Lavapipe QC captures with `timeout 180s`, force `VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json`, assert non-null/non-black PNG output dimensions (`3840×2160`), and check perceptual diff (`magick compare -metric AE -fuzz 1%`) against the prior baseline before sending fresh sheets to your vision model.

---

## 4. Plain-English Summary: What Happens Next If You Say "Go"

1. **You still install zero coding tools and we still push nothing to GitHub:** Everything stays private and local inside this workspace until you explicitly ask to publish.
2. **First thing we build (Prototype 0) is the real Rust cat brain (`cat-core`) plus a clickable interactive sandbox right inside this chat:** We compile our real Rust simulation to WebAssembly on this Linux VM and open it directly in your chat artifact viewer — no downloads, no Windows setup.
3. **You immediately get to play with the cat and test her personality:** Scrub the morning-to-night sunbeam clock, offer wet vs. dry food, pet her chin vs. her belly to see real feline warning cues, hear the breathing-synced purr, and flip between Orange Tabby, Siamese, Calico, and British Shorthair.
4. **Next (Prototype 1), we render high-resolution 4K 8-panel 3D cat look-dev sheets right here on Linux:** You paste those PNG sheets straight into your stronger vision model so we fix every eye, ear, paw, and fur flaw *before* shipping a Windows build.
5. **Then (Prototype 2 → 3), we cross-compile a real native Windows `.exe` directly from this Linux VM** using the exact same Rust brain and 3D cat — handing you a private Windows test build first, and flipping on 1-click GitHub Releases auto-updates only when you give the green light.
