# Rule-to-Check Audit Matrix

Every repeated mistake escalates `architecture -> types -> lint -> test -> prose last`. Track every active rule here so mechanical gates stay wired and dead prose gets deleted.

| Rule / Invariant | Mechanical Home | Runs In | Self-Tested | Status |
|---|---|---|---|---|
| Zero-echo secrets, `.env`, keys, user home paths | `scripts/repo_gate.py` + `scripts/tool_guard.py` | Pre-commit, CI, Tool hook | Yes | Active |
| Repo root allowlist, zero `.bak`, valid filenames, binary cap | `scripts/repo_gate.py` | Pre-commit, CI | Yes | Active |
| Strict LF on `.githooks/*` and `*.sh` | `.gitattributes` + `scripts/repo_gate.py` | Pre-commit, CI | Yes | Active |
| Doc size caps (`AGENTS.md <= 4 KB`, `HANDOFF <= 3.5 KB`, `DECISIONS <= 25 KB`) | `scripts/repo_gate.py` | Pre-commit, CI | Yes | Active |
| Single canonical guide (no duplicate root `GEMINI.md` / `AGENTS.override.md`) | `scripts/repo_gate.py` | Pre-commit, CI | Yes | Active |
| Win32 desktop-lock/capture API ban | `scripts/repo_gate.py` + `scripts/tool_guard.py` | Pre-commit, CI, Tool hook | Yes | Active |
| Tool-fix boundary & base-pinned gate lock | `scripts/repo_gate.py` + `scripts/tool_guard.py` + `ci.yml` | Pre-commit, CI, Tool hook | Yes | Active |
| Main checkout pinned to `main`; no direct trunk push / `--no-verify` | `.githooks/{post-checkout,pre-push}` + `scripts/tool_guard.py` | Git hooks, Tool hook | Yes | Active |
| Ticket shape, brevity (`30w/40w/60w`), `HIGH/MED/LOW/GUESS` labels, `- Status:` lock | `scripts/ticket_check.py` | Pre-commit, CI | Yes | Active |
| Rust & Java anti-evasion (`NO-TEST-DELETE`, `TEST-CONTRACT`, `WARN-OFF`, `STAND-IN`, `TEST-SMUGGLE`, `FFI-PANIC`, empty `catch`) | `scripts/gate_check.py` | Pre-commit, `--dirty`, CI `--range` | Yes | Active |
| Rust native compiler bar (`unsafe_code=forbid`, deny panics/unwraps/raw casts/unordered maps) | `templates/rust/Cargo.workspace.lints.toml` + `clippy.toml` | Local + CI `cargo clippy` | Compiler | Template |
| Java + Rust bridge quarantine & strict Java bar | `templates/java-rust/{ffi_guard.rs,java_quality.gradle.kts}` | Local + CI Gradle/Cargo | Compiler + JNI | Template |
| 5-exception No-Comments law | `.agents/skills/no-comments/SKILL.md` (fresh reviewer) | Pre-merge review | Review pass | Active |
| Full-3D Rust desktop only (forbid new 2D canvas / sprite-cutout game code) | `scripts/repo_gate.py` (`NO_2D_GAME_RE`) + `docs/DECISIONS.md` | Pre-commit, CI | Yes | Active |
