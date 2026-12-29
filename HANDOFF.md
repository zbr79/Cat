# Cold-Start Handoff

Rewrite this file in place (keep under 3.5 KB). Delete resolved items immediately.

- **Branch / Tip:** `main` -> `feat/t001-playable-cat` (strictly local, unpushed)
- **Active Goal:** Build playable Rust-WASM digital cat companion v0.1 (`T001`) with `cat-core`, `cat-wasm`, and a self-contained zero-CDN HTML+WASM interactive prototype.
- **In-Flight Work / Jobs:** Phase A bootstrap complete (`new-project-kit`, `.githooks`, Rust workspace, `wasm32-unknown-unknown`, `T001` opened); Phase B parallel build swarm ready on `feat/t001-playable-cat`.
- **Open Decisions:** None (strictly local repo; do not push to `origin`).
- **Next Concrete Step:** Implement `cat-core` simulation, `cat-wasm` `ffi_guard!` bridge, and standalone HTML+WASM UI on `feat/t001-playable-cat`, then verify with Playwright Chromium and all governance gates.
