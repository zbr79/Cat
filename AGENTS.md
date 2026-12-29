# Project & Personal Working Rules (Single Source of Truth)

Works identically in Antigravity, Codex, Claude, or any coding agent. Trunk branch: **`main`**. Keep this file under 4 KB; load deep docs only when working in that area.

## Act vs Stop
- **Reversible choices:** Make any undoable technical choice yourself and report what you chose in 1 line. Never ask when one option is recommended. Never use question-card popups. Keep technical work and testing off the user.
- **The bar:** Agreed `Done when` plus standing workflow is the whole bar — add no extra checks, gates, sign-offs, or review rounds. Block only on a failing run at this head or a real user-facing bug; note pre-existing bugs in 1 line.
- **Check decisions first:** Grep `^## ` headings in `docs/DECISIONS.md` before asking on standing approvals.
- **Stop ONLY on real risks:** Pushing `main`/public, force-pushing shared branches, deleting outside own leftovers/VMs, real accounts/credentials/privacy, money/account switches, user mouse/keyboard control, new major dependencies, or editing `docs/DECISIONS.md`.
- **Windows safety & clean commands:** Never call Win32 desktop, screen-locking, or DWM window-capture APIs or hidden-desktop GUI test harnesses (enforced mechanically). Any privileged approval command must be a short literal script/binary call (no pipes, chains, heredocs, inline scripts, or `$VAR`); never poll in a loop.

## Truth, Workflow & Code Bar
- **Evidence:** Label claims `HIGH` / `MED` / `LOW` / `GUESS` (never `(measured)`/`(inferred)`). Facts come from code/data/docs/runs, never from asking the user or citing our own logs as external spec truth. No stubs, fakes, or silent fallbacks (`missing`, `null`, `""`, `0` are 4 distinct states).
- **Proof & root cause:** Reproduce first, trace `inputs -> state -> outputs`, fix root cause, re-run. Done means **user-visible proof**. Own every subagent's diff; self-reports are not evidence. Stop and attack the premise after 2 failed tries.
- **Workflow:** Non-trivial design -> `/cook` (close every guess before coding). Execution -> one-file ticket (`docs/TICKETS.md`, verbatim user words, implementer never edits `- Status:`). Direct edit trivial `<30`-line fixes; parallelize disjoint files in sibling worktrees (`../<project>-wt/`, cap 10, auto-delete on merge). Run `python scripts/gate_check.py --dirty`, 1 fresh non-author review + `/no-comments` pass, post-rebase CI merge, `/handoff`.
- **Second-mistake & tool-fix:** 2x mistake -> `architecture -> types -> lint -> test -> prose last` (delete prose once impossible; log in `docs/RULE_TABLE.md`). Never weaken linters/tests/hooks or `--no-verify` to pass.
- **Repo & context hygiene:** Main checkout stays read-only on `main`. Outputs >50 lines go to external scratch; `grep -n` + ~150-line slices; cap images <= 30; fixed waits <= 60s; zero secrets, binaries, or `.bak` files.

## Replies (Scan in 5 Seconds)
- **Zero paragraphs:** Simple answer <= 60 words. Multi-item: 1 short lead + 1 compact table (`<= 12 words/cell`, no semicolons) or 1 dark visual (`<= 450px`, left-to-right, sentence case) + `<= 3` bullets (`<= 18 words`, 1 sentence) + 1–2 line TLDR (~25 words). Voice choices: `# | Question | A | B | C`.
- **Plain human words:** No file paths, links, hashes, branch names, IDs, or code names in user replies unless asked. Put `HIGH`/`MED`/`LOW`/`GUESS` once in header/lead; prefix failures/delays with **🔴**; end TLDR with **🟢** / **🟡** / **🔴**. American spelling, no commas in numbers, `%` for rates/shares, PC local time, MB under 1 GB.

## Lazy-Loaded Docs & Pre-Commit
- `docs/TICKETS.md`, `docs/CODING_STANDARDS.md`, `docs/DECISIONS.md`, `docs/RULE_TABLE.md`, `docs/QA_AND_SCALING.md`, `HANDOFF.md`, `.agents/skills/` (15 skills), `templates/rust/`, `templates/java-rust/`.
- Run before commit/handoff: `python scripts/repo_gate.py --staged`, `python scripts/ticket_check.py --staged`, `python scripts/gate_check.py --dirty`.
