# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` (synced with GitHub `origin/main` — v6 Photo-Locked Seal Bicolor Ragdoll 1-on-1 match, both scenes, fit-to-screen camera, live WebGL2 game, Windows x64 4K bundle, and 1-on-1 visual comparison proof complete).
- **Active Goal:** Full-3D realistic desktop Rust cat companion game (`crates/cat-desktop` + `crates/cat-core`) plus zero-download live 3D interactive preview (`scripts/cat_3d_v5_4k/`).
- **Standing Gates (`docs/DECISIONS.md` & `scripts/repo_gate.py`):**
  - Full-3D native desktop Rust game ONLY — zero 2D sprite games, zero 2D drawn-canvas stand-ins, zero photo-gallery apps.
  - Zero Python shipped in game executables (dev/Blender/governance scripts only).
- **Completed & Verified Work (v6 Photo-Locked Ragdoll Milestone — T004):**
  - **Photo-Locked 4K Ragdoll 3D Model (`scripts/cat_3d_v5_4k/`):** Rebuilt head, markings, and body 1-on-1 against front/side studio reference photos — tall dark-seal upright ears (`+13.5 mm`, velvet pinna shell taper), `12.2 mm` sapphire almond eyes (`H/W = 0.72`, crisp `0.36–0.38` daylight oval pupils, pole-free hinge-swept eyelids with exterior brow coat UVs and glTF-aligned lashline), teardrop plush cheeks (`151.4 mm`), snowy inverted-V blaze & coral nose, `2290` contour-hugging silky plumes, thick plush snowy legs/paws, and low-sweeping J-tail across 45 bones and 19 grounded clips (`det_min = 0.6616 >= 0.65`, `max chest_ruff drift = 3.94 mm <= 8.0 mm`).
  - **Both Scenes & Fit-to-Screen Camera (`crates/cat-desktop`, `scripts/cat_3d_v5_4k/`):** Added toggleable Cozy Sunlit Living Room and neutral Photo Studio cyclorama (`O`/`F2` in desktop Rust, `B`/button in live WebGL2), plus aspect-aware `fit_distance_for_aspect` framing across `Hero 3/4`, `Face 1-on-1`, and `Side Profile` cameras preventing clipping on widescreen (`1280x720`) and portrait mobile (`420x740`).
  - **Native Rust `wgpu` Desktop Engine & Live Proof:** `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`, all workspace unit/soak tests (`97/97`), Windows x64 release cross-compile (`cat-desktop.exe` packaged in zero-Python 4K zip), and 8-shot headless WebGL2 Playwright visual proof (`0` console errors) all verified.
- **Next Concrete Step (After User Acceptance):**
  1. Confirm user approval on the v6 Seal Bicolor Ragdoll 1-on-1 match, both scenes, screen fit, and live actions.
  2. Roll out the same v6 photo-locked 4K pipeline to the remaining interview breeds (Blue-White British Shorthair, Cream British Longhair, Orange Tabby, and guest dogs).
