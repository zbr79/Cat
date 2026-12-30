# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` (synced with GitHub `origin/main` — v4 Living Cat complete: Rust brain, desktop wgpu engine, Windows x64 bundle, live interactive 3D studio, and 4 VP9 motion proof videos verified).
- **Active Goal:** Full-3D realistic desktop Rust cat companion game (`crates/cat-desktop` + `crates/cat-core`) plus zero-download live 3D interactive preview (`scripts/cat_3d_v4/`).
- **Standing Gates (`docs/DECISIONS.md` & `scripts/repo_gate.py`):**
  - Full-3D native desktop Rust game ONLY — zero 2D sprite games, zero 2D drawn-canvas stand-ins, zero photo-gallery apps.
  - Zero Python shipped in game executables (dev/Blender/governance scripts only).
- **Completed & Verified Work (v4 Living Cat Milestone):**
  - **Living Rust Brain & `wasm2js` (`crates/cat-core`, `crates/cat-wasm`):** 9 canonical breeds (`0..=8`) + 5 legacy (`9..=13`), fixed degenerate state loops, KDE meal anticipation, 10 anatomical touch zones + Schmitt overstim hysteresis + `sulk_timer_s`, `CAT0` v2 save preserving `adoption_seed`, 8-channel `MicroLifeScheduler`, monotonic `AudioEvent` ring buffer, pure-MVP `wasm2js` build (`78/78` core+wasm tests passing).
  - **Native Rust `wgpu` Desktop Engine (`crates/cat-desktop`):** Zero-alloc 7-stage `pose.rs`, 45-bone `assets.rs` (`STEP`/morphs/`FurCards`/`EyeRim`), full 9-breed + 10-zone drag-pet + 3D gaze + v4 snapshot wiring, AgX Mild Punchy + mullioned-window IBL + Jimenez IOR 1.376 eye + combed dual-lobe fur + wet cobblestone nose + backlit ear SSS + 5-point contact AO (`17/17` desktop tests, `95/95` workspace tests, 0 clippy warnings). Compiled standalone Windows x64 `cat-desktop.exe` (6.0 MB) and verified extracted Windows `.zip` bundle (20.13 MB, zero Python) end-to-end on native Vulkan.
  - **v4 Blender Groom, 45-Bone Rig, 19 Living Clips & Live Studio (`scripts/cat_3d_v4/`):** 115k hair-curve maps, Cycles fur-card atlas, 4 pupil-free irises, 9 non-chalky coats, 45-bone symmetrical rig, 19 grounded clips, NaN-free luminance-matched fur shells, backlit-only ear SSS, trimmed cheek cards, upright ear calm resets, and exact paw-floor anti-clipping clamp.
  - **Motion Video & CSP Proof:** Zero page/console errors under exact CSP (`brainMode == rust-wasm2js`), all 4 kinematics gates PASS (`tEye 0.017s < tHead 0.100s < tChest 0.283s < tPelvis 0.733s`, `minPawY = +7.5 mm`, Stage-6 overstim retreat), 6 PNGs + 4 VP9 `.webm` motion videos recorded and visually watched.
- **Next Concrete Step (After User Acceptance):**
  1. Collect user feedback on the live 3D studio, 4 motion proof videos, and Windows x64 `.zip` build.
  2. Next milestone: home room interactivity expansion (cat tree climbing, food/water/litter economy, shop & furniture placement, dog guest visits).
