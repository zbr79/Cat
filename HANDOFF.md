# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` (merged `T003` as `44bb4ce`; strictly local, unpushed)
- **Active Goal:** Native full-3D desktop Rust cat companion game (`crates/cat-desktop` + `crates/cat-core`) live and verified locally (`T003` Ready to verify).
- **Standing Gates (`docs/DECISIONS.md` & `scripts/repo_gate.py`):**
  - Full-3D native desktop Rust game ONLY — zero 2D sprite games, zero 2D drawn-canvas stand-ins, zero photo-gallery apps (enforced mechanically by `NO_2D_GAME_RE`).
  - Zero Python shipped in game executables; strictly local repo until user approves push to `origin`.
- **Completed Work (`T003`):**
  - Built pure-Rust `crates/cat-desktop` (`#![forbid(unsafe_code)]`, 7.8 MB release binary, zero lint suppressions, zero `as` casts): `wgpu 24` + `winit 0.30` + `gltf 1.4` + `glam 0.29` + `image 0.25`.
  - Real-time 3D GPU renderer: 36-bone skeletal animation & crossfade, 16-shell volumetric fur (`4x MSAA` + alpha-to-coverage), `1024x1024` PCF shadow map, glass eye corneas with dual catchlights, procedural PBR 3D living room (oak floor, woven rug, walls, window sky, sage armchair, 3-tier cat tree, food/water bowls, floor lamp), and live 9-breed texture hot-swap.
  - Full `cat-core` integration: 3D room navigation, feeding bowl fill, water refresh, forward-ray click-to-pet (separated from camera drag), pose cycling, Morning/Golden Sunset/Cozy Night solar lighting, lamp toggle, orbital camera + 3 presets, swapchain recovery, and explicit missing-asset errors.
  - Local verification: `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace` (73 passed, 0 failed), fresh non-author code review (all 5 blocking findings + comment cleanup resolved), live 1920x1080 4-panel native Vulkan Lavapipe proof visually verified, and all repo/ticket/anti-evasion gates PASS.
- **Open Decisions:** None (`T003` awaits user acceptance verdict; do not push to `origin` without approval).
- **Next Concrete Step:** Await user choice for next milestone: Windows `.exe` cross-build + packaged asset zip, 3D Kitchen + Backyard rooms, 3D interactive toys & shop HUD, or the 5 realistic dog companion models.
