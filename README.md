# Full Portable Working Environment (Tool-Agnostic: Antigravity, Codex, Claude)

Copy everything in this folder into the root of any new repository so you immediately have your full working environment (spec-first `/cook`, Workflow 5.0 tickets, 15 workflow skills, strict Rust/Java+Rust gates, no-comments review, and personal reply/autonomy rules) with zero old-project baggage and zero tool lock-in.

## Tool Parity
- **Antigravity & Codex:** Automatically read `AGENTS.md` and all 15 skills in `.agents/skills/`.
- **Claude (optional):** Reads the 2-line `CLAUDE.md` pointer to `AGENTS.md`, plus optional `.claude/` hooks/agents calling the exact same shared `scripts/tool_guard.py`.
- **All tools equally:** Bound by versioned `.githooks/` and `.github/workflows/ci.yml`.

## 3-Step Activation
1. `git init -b main` (if brand-new repo)
2. `python scripts/setup.py` (activates `.githooks`, runs all 4 gate self-tests)
3. First commit (gates protect themselves against accidental agent edits, so opt in once):
   - PowerShell: `$env:ALLOW_TOOL_EDIT='1'; git add .; git commit -m "Initialize portable working environment"`
   - Bash: `ALLOW_TOOL_EDIT=1 git add . && ALLOW_TOOL_EDIT=1 git commit -m "Initialize portable working environment"`

## Optional Language Templates
- **Rust:** paste `templates/rust/Cargo.workspace.lints.toml` into `Cargo.toml`; copy `templates/rust/clippy.toml` to repo root.
- **Java + Rust:** drop `templates/java-rust/ffi_guard.rs` into your `*-ffi` crate; apply `templates/java-rust/java_quality.gradle.kts` to Gradle.
