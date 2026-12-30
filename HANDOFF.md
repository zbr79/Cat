# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` (synced with GitHub `origin/main` — v4 core brain, desktop Rust engine, and v4 asset/studio pipeline scripts all landed)
- **Active Goal:** Full-3D realistic desktop Rust cat companion game (`crates/cat-desktop` + `crates/cat-core`) and zero-download live 3D interactive preview (`scripts/cat_3d_v4/`).
- **Standing Gates (`docs/DECISIONS.md` & `scripts/repo_gate.py`):**
  - Full-3D native desktop Rust game ONLY — zero 2D sprite games, zero 2D drawn-canvas stand-ins, zero photo-gallery apps.
  - Zero Python shipped in game executables (dev/Blender/governance scripts only).
- **Completed & Committed Work (v4 Living Cat Build):**
  - **Living Rust Brain & `wasm2js` (`crates/cat-core`, `crates/cat-wasm`):** All 9 canonical breeds (`0..=8`) + 5 legacy (`9..=13`) with orthogonal temperaments/voice/gait profiles; fixed degenerate `SunbeamNap`/`WindowWatch`/`ScratchPost`/ghost-`PlayStalk` loops; learned KDE meal anticipation; 10 anatomical touch zones + against-fur spike + Schmitt overstim hysteresis + `sulk_timer_s` + `welcome_home`; `CAT0` v2 save preserving immutable `adoption_seed`; 8-channel `MicroLifeScheduler` (dead-still fixations, eye-before-head ballistic snaps, dual eyelids, unilateral ear radar, tail flicks, sighs, jaw sync); 8-slot monotonic `AudioEvent` ring buffer; pure-MVP `wasm2js` bit-exact build (`78/78` core+wasm tests passing).
  - **Native Rust `wgpu` Desktop Engine (`crates/cat-desktop`):** Zero-alloc 7-stage `pose.rs` layered pose graph, 45-bone `assets.rs` with `STEP`/morphs/`FurCards`/`EyeRim`, full 9-breed + 10-zone drag-pet + 3D gaze + v4 visual snapshot wiring, `cat.wgsl` AgX Mild Punchy + mullioned-window IBL + Jimenez IOR 1.376 refracting cornea/slit pupil/caustics/tapetum + combed dual-lobe fur + wet cobblestone nose + backlit ear SSS + 5-point bone contact AO (`17/17` desktop tests, `95/95` workspace tests, 0 clippy warnings).
  - **v4 Blender 5.2 Groom, 45-Bone Rig, 19 Living Clips & Web Studio (`scripts/cat_3d_v4/`):** 115k hair-curve baked flow/root-AO/clump-normal maps + Cycles fur-card atlas + 4 pupil-free irises + 9 corrected non-chalky coats (`<= 220` sRGB); 45-bone strictly symmetric rig (`max_L1 = 0.450`, chest-card max drift `1.79 mm`, grounded `Sit_Alert`/`Loaf_Rest`/`Sleep_Curl`, lateral `LH->LF->RH->RF` walks with scapular pump, `Groom_Face`, `Eat_Kibble`, `Drink_Lap`); modular `audio_v4.js`, `pose_graph_v4.js`, `shaders_v4.js`, `build_v4_living_studio.py`, and `verify_v4_motion_video.py`.
- **Next Concrete Step (Final Verification & Packaging):**
  1. Run `build_v4_living_studio.py` + `verify_v4_motion_video.py` to generate `<ART>/sunbeam_cats_3d_live.html` and 4 PyAV VP9 `.webm` motion clips, watch them via `view_file`, and polish any motion/eye glitches.
  2. Complete Windows x64 `.zip` bundle (`cat-desktop.exe` + `cat_v4_desktop.glb` + v4 textures) and attach final desktop proof sheet + live studio card.
