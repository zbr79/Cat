# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` (merged `v2-quality-overhaul`; strictly local, unpushed)
- **Active Goal:** Full-3D realistic desktop Rust cat companion game (`crates/cat-desktop` + `crates/cat-core`) and zero-download live 3D interactive preview (`sunbeam_cats_3d_live.html`) — v2 visual, face, locomotion, and living-room quality overhaul complete.
- **Standing Gates (`docs/DECISIONS.md` & `scripts/repo_gate.py`):**
  - Full-3D native desktop Rust game ONLY — zero 2D sprite games, zero 2D drawn-canvas stand-ins, zero photo-gallery apps (enforced mechanically by `NO_2D_GAME_RE`).
  - Zero Python shipped in game executables; strictly local repo until user approves push to `origin`.
- **Completed Work (`v2-quality-overhaul`):**
  - **Cat Face, Eyes & Fur:** Replaced distorted `dollface_base` warp and tabby-stripe grain leakage with clean un-warped realistic feline anatomy (`cat_v2_desktop.glb`), 5 crystalline radial irises, glossy clearcoat corneas with `RoomEnvironment` IBL catchlights, warm non-sooty fur shells, and 9 clean 1024x1024 breed coats.
  - **Grounded 4-Beat IK Gait & Animations:** Rebuilt armature with sagittal-aligned rolls and exact analytical 2-bone IK `Walk` (`2–3` paws locked within `1 mm` of floor every frame, `0.1846 m/s` calibrated stride), added `Eat_Drink` bowl animation, and synced turn-before-walk 1:1 foot-locked speed scaling in both `sunbeam_cats_3d_live.html` and `crates/cat-desktop` (`game.rs`, `skeleton.rs`, `cat.wgsl`, `room_3d.rs`).
  - **Sculpted 3D Living Room & Lighting:** Built Blender `cozy_living_room.glb` (curved boucle armchair, pinched caramel throw pillow, hollow glazed ceramic bowls, pleated linen curtains, bolstered plush cat tree, brass floor lamp, potted ficus plant, botanical wall art) + organic woven rug + balanced Morning/Sunset/Night lighting.
  - **Verification:** Playwright Chromium under exact Antigravity CSP (`0` page/console errors, 6 visual captures verified), `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace` (`74/74` passed), `gate_check.py`, `repo_gate.py --all`, fresh non-author code review, and `6.40 MB` Windows x64 `.zip` rebuilt and attached.
- **Open Decisions:** None (do not push to `origin` without user approval).
- **Next Concrete Step:** Await user feedback on upgraded v2 face, grounded movement, and cozy room before picking the next milestone (3D Kitchen/Backyard, shop & outfits, or realistic dog companions).
