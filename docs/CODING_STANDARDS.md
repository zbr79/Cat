# Coding Standards and Anti-Patterns

Read this before designing modules, writing Rust or Java, or reviewing diffs.

## 1. The No-Comments Law (Fresh Reviewer Pass)
Only 5 comment types survive review (when in doubt, delete):
1. Legal or license headers.
2. Unavoidable behavior forced by an external dependency, OS, protocol, or `// SAFETY:` proof on `unsafe` code (short factual cite, never prose essays).
3. Formatter or style-only skips (`rustfmt::skip`, `prettier-ignore`).
4. Public API caller contracts (`///` or Javadoc on public interfaces only; keep internal missing-doc lints OFF so internal code stays clean).
5. Issue or RFC links explaining a constraint code cannot express.

Kill on sight: narration comments, section banners, phase labels in tests (put context in assertion messages), commented-out code, workaround justifications, and surprises in our own code (rename, extract, or type it instead).
Constraint comments (`IMPORTANT`, `do not remove`, `too risky`): verify first, then encode as the cheapest type, runtime assertion, test, or lint — then delete the comment.

## 2. Four Simplicity and Scope Pillars
1. **Think before coding:** Surface assumptions and ambiguities before writing code; push back on bad premises.
2. **Simplicity first:** No speculative abstractions, one-use wrappers, extra config flags, or impossible-state guards.
3. **Surgical diffs:** Touch only lines serving the task bar. Mention unrelated dead code instead of drive-by editing it.
4. **Verifiable goals:** Write a failing repro or observable test criterion first, then loop until green.

## 3. Twelve Core Engineering Principles
1. **Fix root causes:** Fix the first wrong place; retries, guards, and swallowed errors hide bugs.
2. **Prove it works:** Inspect real outputs and diffs directly; never rely on proxies or subagent self-reports.
3. **Attack the premise:** After 2 failed fixes sharing a premise, stop and falsify the premise before try #3.
4. **Encode lessons in structure:** Repeated mistakes escalate `architecture -> types -> lint -> test -> prose last`.
5. **Type-system discipline:** Make illegal states unrepresentable; parse and narrow at boundaries; match exhaustively.
6. **Boundary discipline:** Validate at CLI, HTTP, DB, and FFI edges; keep core domain logic pure and typed.
7. **Model the domain:** Prefer state machines, enums, and tables over scattered conditionals or synced booleans.
8. **Test behavior, not internals:** Expected values come from the spec, not from copying implementation output.
9. **Minimize reader load:** Collapse single-caller indirection and shrink mutable scope.
10. **Never block on the human:** Make reversible choices and move; stop only on the stop-list.
11. **Separate before serializing:** Give parallel workers disjoint files/state before reaching for locks.
12. **Guard the context window:** Route >50-line outputs to external scratch; slice reads instead of dumping huge files.

## 4. Eight Design Red Flags to Reject in Review
1. Shallow modules (interface as complex as implementation).
2. Information leakage (two modules sharing an undocumented format).
3. Temporal decomposition (splitting by step order instead of shared knowledge).
4. Pass-through methods adding zero semantics.
5. Split ownership of one mutable state.
6. Two ways to do the same task.
7. Importable internals leaking private representation.
8. Hand-synced duplicate lists (derive from one source).

## 5. Strict Data, Error, and Polyglot Boundary Rules
- **Four distinct states:** `missing`, `null`/`None`, `""` (empty string), and `0` are never interchangeable. Ban silent fallback defaults (`unwrap_or(0)`, empty `catch`).
- **No stubs or fakes:** Never ship log-only, no-op, or constant-return stand-ins.
- **Rust core crates:** `#![forbid(unsafe_code)]`; deny `unwrap`, `expect`, `panic`, raw `as` numeric casts, `todo!`, `unimplemented!`, and unordered `HashMap`/`HashSet` in deterministic paths.
- **Java + Rust bridge:** Quarantine ALL `unsafe` and `extern "C"` calls into one thin `*-ffi` crate and one Java `*.ffi.*` package. Wrap every C/JNI entrypoint in a panic-catching `ffi_guard!` (`panic = "unwind"`). Generate schemas/bindings from one source and test unsigned 64-bit, UTF-8/surrogate/NUL strings, `-0.0`/`NaN`, and 4-way nullability round-trips.
