# Advanced Verification & Scale-Up Playbook

Do not install heavy machinery on Day 1. Pull these battle-tested patterns off the shelf the moment your codebase or agent fleet crosses the trigger threshold.

## 1. Seven-Point Anti-Hidden-Faults Protocol (Activate Before First Release)
1. **Changed-line execution coverage:** Run `cargo-llvm-cov` (Rust) and `JaCoCo` (Java) diff-coverage in CI; refuse merges with untested changed production lines.
2. **Boundary differential testing:** Test `missing`, `null`, `""`, `0`, negative, max-int/unsigned-64 boundary, `-0.0`/`NaN`/subnormals, UTF-8 surrogates/embedded NUL, and late-state transitions side-by-side against reference specs.
3. **Mutation testing ("Test the tests"):** Run `cargo-mutants` (Rust) and `PITest` (Java) on core modules, or plant 50–60 env-toggled faults (`PLANT_ID=<N>` with `AtomicBool` hit telemetry) to expose blind spots in your test suite.
4. **100% fixture/asset load exercise:** Strict typed loaders fail on malformed real data that loose prototypes silently ignored; run a full fixture-load pass in CI.
5. **Zero-tolerance golden table diff:** Refuse silent coercions (`"1" != 1 != 1.0`, `MISSING != "" != null`, duplicate JSON keys rejected).
6. **Paired A/B/A perf & RSS soak:** Pin exact SHAs, interleave A/B/A runs, refuse same-file reuse, gate `B vs A % <= max(2 * A_spread%, max_regress%)`, and run 100k-call handle/memory soak tests (`active_handles == 0`). On Linux `.so` artifacts, check `objdump -T` max `GLIBC_` ceiling.
7. **Unannounced canary-fault reviewer audit:** Periodically slip one known-fault diff into a reviewer queue unannounced to verify reviewers catch real defects instead of rubber-stamping.

## 2. Batch-Migration Factory Pattern (Activate for >50-Unit Repetitive Ports)
- **Deterministic `NEXT:` CLI state machine:** One small script prints the single next unit, its disjoint file allowlist, and exact pass command so workers never coordinate ad-hoc.
- **Blind dual-worker consensus:** On high-ambiguity units, run two independent workers blind and diff their outputs; reconcile disagreements with a strict `YES`/`NO` judge citing ±40-line source slices.
- **Exception escalation (`ALLOW` -> `LOOK`):** Every gate waiver requires a structured reason and independent review sign-off.
- **Quantitative circuit breakers:** Escalate after 3 tries on one unit; pause the wave if reject rate exceeds 4/10 or 1/3 over 20 units; run a trial of 5 hard units before opening a 50-unit wave.
- **Serialize heavy integration builds:** Give single-unit workers a fast read-only self-check (`gate_check.py --dirty`), but serialize shared integration/join builds so concurrent workers never thrash locks.

## 3. Cross-Tool Sandboxed External Worker Pattern
When fanning out read-only scans or isolated edits across Codex, Antigravity, Claude, or Grok:
1. Export tracked files ONLY into an external temp directory (no `.git`, no secrets, no host installs).
2. Point `TEMP`/`TMP` to an isolated per-worker folder.
3. Enforce a wall-clock + idle timeout and a 3-strike circuit breaker.
4. Inspect the resulting patch and apply cleanly via `git apply` (never blindly trust subagent self-reports).

## 4. Parallel Shared-ID Reservation Ledger (Activate When Parallel Workers Mint Shared IDs)
Keep an append-only `docs/tickets/ID_RESERVATIONS.tsv` mutated only under a PID+creation-time lock on `main` (reading the trunk file via `git show main:...` to reject overlaps against existing or external IDs).
