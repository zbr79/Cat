# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` (synced with GitHub `origin/main` — v7 Round 6 multi-angle `> 90%` Seal Bicolor Ragdoll (`93%` overall across Front `92%`, Side `94%`, Top/Back `92%`, 3/4 `93%`), 6 per-round honest match reports, synced pure-Rust desktop engine & zero-Python Windows x64 4K bundle, and live WebGL2 3D game complete).
- **Active Goal:** Full-3D realistic desktop Rust cat companion game (`crates/cat-desktop` + `crates/cat-core`) plus zero-download live 3D interactive preview (`scripts/cat_3d_v5_4k/`).
- **Standing Gates (`docs/DECISIONS.md` & `scripts/repo_gate.py`):**
  - Full-3D native desktop Rust game ONLY — zero 2D sprite games, zero 2D drawn-canvas stand-ins, zero photo-gallery apps.
  - Zero Python shipped in game executables (dev/Blender/governance scripts only).
- **Completed & Verified Work (v7 Multi-Angle `> 90%` Ragdoll Milestone — T005):**
  - **6-Round Visual & Silhouette Match Loop (`scripts/cat_3d_v5_4k/score_v7_round.py`):** Iterated from v6 baseline (`58%`) through Rounds 1-6 (`74% -> 81% -> 86% -> 89% -> 88% -> 93%`), delivering a written honest match report and 2x4 comparison grid every round until all 4 angles cleared `> 90%` (`Front 92%`, `Side 94%`, `Top/Back 92%`, `Oblique/Back 3/4 93%`).
  - **Root-Cause Geometry, Tail & Rig Upgrades (`scripts/cat_3d_v5_4k/`):** Fixed descending `smoothstep` bug in `v5_01` unlocking razor-clean velvet ears (`fur_len=0.03` rim, zero shell stairs) and wide snowy triangular chest ruff, locked `nose_tip` to central rhinarium (`x=0`), rebuilt low-sweeping Ragdoll J-tail via right-handed Frenet mapping (`11.0-31.5%H` vs photo `12.1-31.0%H`, zero vertical tail-base fin), flushed tail sway springs on reset (`Top/Back IoU 81.6%`, `tail_mid 0.300 vs 0.307`), and passed all 19 grounded rig clips (`det_min >= 0.65`, `ch_drift <= 5.81 mm`).
  - **Native Rust `wgpu` Desktop Engine & Live Proof (`crates/cat-desktop`):** Synced `13.2 mm` plush fur shells, ear-velvet attenuation, serene ocean-sapphire iris shading, and `0.58` studio round-oval pupils into `cat.wgsl`, `renderer.rs`, and `main.rs`; passed `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`, all workspace tests, Linux Lavapipe 4K hero render, zero-Python Windows x64 4K zip repackage, and 8-shot live WebGL2 gameplay & mobile portrait proof.
- **Next Concrete Step (After User Acceptance):**
  1. Confirm user approval on the v7 Round 6 (`93%`) multi-angle Seal Bicolor Ragdoll match across live WebGL2 and Windows 4K Rust builds.
  2. Roll out the same v7 multi-angle `> 90%` 4K pipeline to the remaining interview breeds (Blue-White British Shorthair, Cream British Longhair, Orange Tabby, and guest dogs).
