# Ticket Lifecycle (Workflow 5.0 — Generalized)

One file per ticket: `docs/tickets/<ID>.md` (replaces scattered trackers and separate decision sheets). Allocate IDs with `python scripts/ticket_check.py new-id`.

## Who Writes What (Verification Separation)
| Part | Writer | When |
|---|---|---|
| File, header, verbatim `## User's words`, raw `## Done when` | Coordinator / User | Ticket start (on `main`) |
| Refined `## Done when` (`name`, `words`, `check`), `## Test plan` | Implementer (on branch) | Restate before coding |
| `## Decisions`, `## Proofs`, `- point <n>:` notes | Implementer (on branch) | Before handoff / merge |
| `- Status:` and `## Ready` | Verifier / Coordinator ONLY (`ALLOW_STATUS_EDIT=1`) | After merge + checks pass |
| `## Verdict` (`Approved` / `Rejected`) | User / Independent Verification | During acceptance check |
| `## Version <N-1> issues` + `## Version <N>` refiling | Coordinator (`/next-version`) | When refiling rejected items |

**Mechanical rule:** Implementers NEVER edit `- Status:`. `scripts/ticket_check.py --staged` blocks `- Status:` edits unless `ALLOW_STATUS_EDIT=1` is set explicitly.

## Ticket Template
```markdown
# <ID> <short title>

- Status: Open | Ready to verify | Approved | Rejected | Closed
- Kind: Bug | Feature | Tool | Spike
- Owner: <worker or agent label>
- Branch: <feature branch>
- Started: YYYY-MM-DD HH:MM (local)

## User's words

> <verbatim user request> (YYYY-MM-DD HH:MM)

## Done when

- <one observable sentence (<= 30 words)>
  - name: <2 to 5 words>
  - words: "<verbatim user words quoted>"
  - check: <exact step and observable result (<= 40 words)>

## Test plan

- <exact commands, fixtures, or UI checks to prove every Done when point>

## Decisions

| time | decision | why | evidence | label |
|---|---|---|---|---|

## Proofs

- Stamp: <commit sha> <CI or test report> PASS|FAIL
- point 1: <what changed and concrete proof (first line <= 60 words)>

## Ready

- <YYYY-MM-DD HH:MM> merged as <sha>; Ready to verify

## Verdict

- <YYYY-MM-DD HH:MM> issue 1 Approved | Rejected: "<user reason>"
```

## Rules & Checks (`python scripts/ticket_check.py check <ID>`)
- **Brevity bar:** Issues `<= 30` words, `check:` `<= 40` words, first line of `- point <n>:` `<= 60` words (put extra details on indented sub-lines or in `## Decisions`).
- **Evidence labels:** Every `## Decisions` row MUST end with `HIGH`, `MED`, `LOW`, or `GUESS` (rejects `(measured)`, `(inferred)`, `checked`).
- **`partly:` / `not built:`:** Use `partly:` ONLY when work is genuinely incomplete — never for a finished item awaiting user judgment.
- **Proof vs Verdict:** Agent proof (`## Proofs`) NEVER equals user approval (`## Verdict`). Ticket approval is decoupled from whole-release pass/fail.
- **`Tool` vs user-visible tickets:** `Tool` tickets (build, CI, linters, scripts) close to `Closed` once verified; user-visible `Feature`/`Bug` tickets move to `Ready to verify` for acceptance.
