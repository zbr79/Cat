# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` (synced with GitHub `origin/main` after explicit user push approval)
- **Active Goal:** Full-3D realistic desktop Rust cat companion game (`crates/cat-desktop` + `crates/cat-core`) and zero-download live 3D interactive preview (`scripts/cat_3d_v3/`).
- **Standing Gates (`docs/DECISIONS.md` & `scripts/repo_gate.py`):**
  - Full-3D native desktop Rust game ONLY — zero 2D sprite games, zero 2D drawn-canvas stand-ins, zero photo-gallery apps (enforced mechanically by `NO_2D_GAME_RE`).
  - Zero Python shipped in game executables (dev/Blender/governance scripts only).
- **Completed Work (Landed & Synced):**
  - **v3 3D Studio Pipeline (`scripts/cat_3d_v3/`):** Straightened symmetric head/eyes, uniform breed scaling (removed BSH horizontal squish), soft recessed eye rims, studio softbox window catchlights, feathered bicolor coats, silky pale inner-ear wisps, and unobstructed 360-degree studio verification (`0` console/page errors under strict CSP).
  - **8-Specialist Helium Real-Video Realism Pack (`docs/research/helium-realism/`):** Watched 12 real cat videos + audited 14 breed photos, delivering specs for Blender 5.2 Hair Curves flow/clump/AO baking, 4 breed sculpt archetypes, 6-layer corneal refraction + slit pupil + wet nose + ear SSS + AgX/IBL lighting, and AAA ROI roadmap.
  - **20-Specialist Helium Behavior & Living-Motion Audit (`docs/research/helium-behavior-audit/`):** Line-by-line forensic audit of `cat-core`, `cat-desktop`, `cat-wasm`, and `v3` studio revealing `88–93%` brain signal drop, silent CSP mock fallback (`wasm2js` fix), backwards diagonal walk, `-141.6` deg double-blink bug, floating postures, head-locked chest cards, silent desktop audio, and automated PyAV `.webm` motion-gate design.
- **Next Concrete Step (Wave A — Living Cat Overhaul):**
  1. Compile `cat-core` via `wasm2js` for strict CSP parity and wire 100% of `cat-core` visual/audio/drive signals through a unified layered pose graph (`pose.rs` + `pose_graph.js`).
  2. Fix `brain.rs` loops/cooldowns, `save.rs` seed reroll, 9-breed IDs, and add the 8-channel `MicroLifeScheduler` (ballistic gaze holds, dual ear radar, absolute eyelid control, asymmetric slow blink).
  3. Rebuild the symmetric 56-bone rig (lateral tightrope walk, head-first C-spine turn cascade, grounded posture transitions, fixed chest-card & joint skinning) and verify via automated `.webm` motion captures watched side-by-side against real cat videos.
