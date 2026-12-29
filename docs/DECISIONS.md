# Locked Decisions

Keep this file under 25 KB. If it grows larger, split by domain into `docs/decisions/<area>.md` and keep only a 1-line index here.
Grep `^## ` headings before asking the user about standing approvals.

## Full-3D Native Desktop Rust Game Only (Zero 2D / Zero Photo Galleries)
- **Date:** 2026-12-29
- **What:** Build a genuine full-3D, realistic, lightweight native desktop Rust game first (Windows target + Linux headless Vulkan verification); strictly forbid 2D sprite games, 2D drawn-canvas cutouts, static photo-gallery apps, and silent quality downgrades when a chat preview blocks 3D.
- **User Approval:** `"No fucking TD ever allows... The project was supposed to be a desktop Rust game... It's supposed to be a Rust game, never to the full 3D. Go ahead and build that."`
- **Limits:** Applies to every deliverable, prototype, and crate going forward; phone previews may show real full-3D engine renders or videos only when live 3D is blocked, never 2D stand-ins.
- **Re-open Criteria:** Explicit user request to build a 2D view or non-3D tool.

## Zero Python Shipped & Local-Only Repo Until Push Approved
- **Date:** 2026-12-29
- **What:** Ship pure Rust native binaries with zero Python runtime; keep all commits local on `main` without pushing to `origin` until explicitly asked.
- **User Approval:** `"If you have better, please don't tell me Python. Python is never a good answer anyway."` / `"You should commit to origin always, but not that you should always just keep it local for now."`
- **Limits:** Offline build/governance/Blender scripts may use Python in dev only; zero Python in shipped game binaries; zero `git push` until user approves.
- **Re-open Criteria:** Explicit user command to push to GitHub or publish a Release.
