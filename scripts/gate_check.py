#!/usr/bin/env python3
"""Fail-closed Rust and Java anti-evasion gate (catches what Clippy and javac miss).

Modes:
  --staged           Inspect staged git diff (pre-commit hook).
  --dirty            Fast read-only worker self-check against HEAD (staged + unstaged).
  --range BASE..HEAD Inspect full commit range in CI (defeats --no-verify).
  --selftest         Run adversarial unit tests in temporary git repositories.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ALLOW_GATE_MARKER = "ALLOW-GATE:"

# Rust patterns (applied to tokenized / comment-aware views)
RS_SUPPRESS_RE = re.compile(r"#!?\[\s*(allow|expect)\s*\(([^)]*)\)")
RS_STYLE_ALLOWS = {
    "clippy::module_name_repetitions",
    "clippy::missing_errors_doc",
    "clippy::missing_panics_doc",
    "rustfmt::skip",
}
RS_TEST_SMUGGLE_RE = re.compile(r"(?m)^\s*(pub\s+)?mod\s+[A-Za-z0-9_]*tests?\s*;")
RS_PATH_TEST_SMUGGLE_RE = re.compile(r'#\[\s*path\s*=\s*"[^"]*test[^"]*"\s*\]')
RS_EXTERN_C_RE = re.compile(r'\bextern\s+""\s+fn\s+([A-Za-z0-9_]+)')
RS_VACUOUS_ASSERT_RE = re.compile(
    r"\b(?:debug_)?assert!\s*\(\s*true\s*\)"
    r"|\b(?:debug_)?assert_eq!\s*\(\s*(\d+|\"[^\"]*\"|'[^']*'|true|false)\s*,\s*\1\s*\)"
    r"|\b(?:debug_)?assert_eq!\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,\s*\2\s*\)"
)
RS_REAL_ASSERT_RE = re.compile(
    r"\b(?:debug_|prop_)?assert(?:_eq|_ne|_matches)?!\s*\(|\bpanic!\s*\(|#\[\s*should_panic\b"
)

# Java patterns
JAVA_SUPPRESS_RE = re.compile(r"@SuppressWarnings\s*\(([^)]*)\)")
JAVA_TEST_DISABLE_RE = re.compile(r"@(Disabled|Ignore)\b")
JAVA_VACUOUS_ASSERT_RE = re.compile(
    r"\bassertTrue\s*\(\s*true\s*\)"
    r"|\bassertEquals\s*\(\s*(\d+|\"[^\"]*\"|true|false)\s*,\s*\1\s*\)"
)
JAVA_EMPTY_CATCH_RE = re.compile(r"\bcatch\s*\([^)]*\)\s*\{\s*\}")
JAVA_BAD_CALL_RE = re.compile(r"\bSystem\.out\.println\s*\(|\.\s*printStackTrace\s*\(")

STUB_COMMENT_RE = re.compile(
    r"\b(TODO|FIXME|HACK|XXX|placeholder|temporary workaround)\b", re.IGNORECASE
)


@dataclass
class RustTestInfo:
    name: str
    body_tokens: int
    real_asserts: int
    ignored: bool


def run_git(repo: Path, args: list[str], check: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=check,
    )


def find_repo_root() -> Path:
    return Path(run_git(Path.cwd(), ["rev-parse", "--show-toplevel"]).stdout.decode().strip())


def strip_rust_comments_and_strings(src: str) -> tuple[str, list[tuple[int, str]]]:
    """Return code with strings masked and comments removed (preserving line count),
    plus a list of (line_no, comment_text) for comment-level stub checks."""
    out: list[str] = []
    comments: list[tuple[int, str]] = []
    i = 0
    n = len(src)
    line = 1
    while i < n:
        ch = src[i]
        # Line comment
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            start_line = line
            j = i + 2
            while j < n and src[j] != "\n":
                j += 1
            comments.append((start_line, src[i:j]))
            out.append(" ")
            i = j
            continue
        # Nested block comment
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            start_line = line
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if src[j] == "\n":
                    line += 1
                    out.append("\n")
                    j += 1
                elif src[j] == "/" and j + 1 < n and src[j + 1] == "*":
                    depth += 1
                    j += 2
                elif src[j] == "*" and j + 1 < n and src[j + 1] == "/":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            comments.append((start_line, src[i:j]))
            out.append(" ")
            i = j
            continue
        # Raw string r#"..."#
        if ch == "r" and i + 1 < n and src[i + 1] in ('"', "#"):
            j = i + 1
            hashes = 0
            while j < n and src[j] == "#":
                hashes += 1
                j += 1
            if j < n and src[j] == '"':
                end_seq = '"' + "#" * hashes
                k = src.find(end_seq, j + 1)
                if k == -1:
                    k = n
                else:
                    k += len(end_seq)
                newlines = src[i:k].count("\n")
                line += newlines
                out.append('""' + "\n" * newlines)
                i = k
                continue
        # Standard string
        if ch == '"':
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "\n":
                    line += 1
                    out.append("\n")
                if src[j] == '"':
                    j += 1
                    break
                j += 1
            out.append('""')
            i = j
            continue
        if ch == "\n":
            line += 1
        out.append(ch)
        i += 1
    return "".join(out), comments


def strip_java_comments_and_strings(src: str) -> tuple[str, list[tuple[int, str]]]:
    """Comment/string aware scanner for Java (handles //, /* */, and strings)."""
    out: list[str] = []
    comments: list[tuple[int, str]] = []
    i = 0
    n = len(src)
    line = 1
    while i < n:
        ch = src[i]
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            start_line = line
            j = i + 2
            while j < n and src[j] != "\n":
                j += 1
            comments.append((start_line, src[i:j]))
            out.append(" ")
            i = j
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            start_line = line
            j = i + 2
            while j + 1 < n and not (src[j] == "*" and src[j + 1] == "/"):
                if src[j] == "\n":
                    line += 1
                    out.append("\n")
                j += 1
            j = min(n, j + 2)
            comments.append((start_line, src[i:j]))
            out.append(" ")
            i = j
            continue
        if ch in ('"', "'"):
            quote = ch
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "\n":
                    line += 1
                    out.append("\n")
                if src[j] == quote:
                    j += 1
                    break
                j += 1
            out.append(quote + quote)
            i = j
            continue
        if ch == "\n":
            line += 1
        out.append(ch)
        i += 1
    return "".join(out), comments


def find_matching_brace(src: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return len(src) - 1


def extract_rust_tests(clean_src: str) -> dict[str, RustTestInfo]:
    tests: dict[str, RustTestInfo] = {}
    lines = clean_src.splitlines()
    # Map line index to char offset
    offsets = []
    pos = 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln) + 1

    i = 0
    while i < len(lines):
        if re.search(r"#\[\s*(?:tokio::)?test\b", lines[i]):
            attrs = [lines[i]]
            j = i + 1
            while j < len(lines) and (lines[j].strip().startswith("#[") or not lines[j].strip()):
                attrs.append(lines[j])
                j += 1
            if j < len(lines):
                m_fn = re.search(r"\bfn\s+([A-Za-z0-9_]+)\s*\(", lines[j])
                if m_fn:
                    name = m_fn.group(1)
                    attr_blob = "\n".join(attrs)
                    ignored = bool(re.search(r"#\[\s*ignore\b", attr_blob))
                    brace_pos = clean_src.find("{", offsets[j])
                    if brace_pos != -1:
                        end_pos = find_matching_brace(clean_src, brace_pos)
                        body = clean_src[brace_pos + 1 : end_pos]
                        body_tokens = len(re.findall(r"[A-Za-z0-9_]+|[^\sA-Za-z0-9_]", body))
                        vacuous_count = len(RS_VACUOUS_ASSERT_RE.findall(body))
                        total_asserts = len(RS_REAL_ASSERT_RE.findall(body))
                        if re.search(r"#\[\s*should_panic\b", attr_blob):
                            total_asserts += 1
                        real_asserts = max(0, total_asserts - vacuous_count)
                        tests[name] = RustTestInfo(name, body_tokens, real_asserts, ignored)
                    i = j + 1
                    continue
        i += 1
    return tests


def mask_rust_cfg_test(clean_src: str) -> str:
    """Return production-only Rust source with #[cfg(test)] items/modules blanked out."""
    out = list(clean_src)
    for m in re.finditer(r"#\[\s*cfg\s*\(\s*test\s*\)\s*\]", clean_src):
        brace = clean_src.find("{", m.end())
        semi = clean_src.find(";", m.end())
        if brace != -1 and (semi == -1 or brace < semi):
            end = find_matching_brace(clean_src, brace)
            for k in range(m.start(), end + 1):
                if out[k] != "\n":
                    out[k] = " "
        elif semi != -1:
            for k in range(m.start(), semi + 1):
                if out[k] != "\n":
                    out[k] = " "
    return "".join(out)


def check_rust_file(rel: str, base_src: str, head_src: str, added_lines: set[int]) -> list[str]:
    errors: list[str] = []
    head_clean, head_comments = strip_rust_comments_and_strings(head_src)
    base_clean, _ = strip_rust_comments_and_strings(base_src)
    is_test_file = "/tests/" in f"/{rel}" or rel.endswith("_test.rs") or rel.endswith("_tests.rs")

    # 1. NO-TEST-DELETE: existing tests cannot be deleted, emptied, stripped, or ignored
    base_tests = extract_rust_tests(base_clean)
    head_tests = extract_rust_tests(head_clean)
    for name, bt in base_tests.items():
        if name not in head_tests:
            errors.append(f"{rel}: [NO-TEST-DELETE] existing test '{name}' was deleted")
            continue
        ht = head_tests[name]
        if not bt.ignored and ht.ignored:
            errors.append(f"{rel}: [NO-TEST-DELETE] existing test '{name}' was marked #[ignore]")
        if bt.body_tokens > 2 and ht.body_tokens <= 2:
            errors.append(f"{rel}: [NO-TEST-DELETE] existing test '{name}' was emptied")
        if bt.real_asserts > 0 and ht.real_asserts == 0:
            errors.append(f"{rel}: [NO-TEST-DELETE] all real assertions stripped from test '{name}'")

    # Newly added ignored tests
    for name, ht in head_tests.items():
        if name not in base_tests and ht.ignored:
            errors.append(f"{rel}: [NO-TEST-DELETE] new test '{name}' starts #[ignore]")

    # 2. TEST-CONTRACT: vacuous assertions on added lines
    head_lines = head_src.splitlines()
    for ln in sorted(added_lines):
        if 1 <= ln <= len(head_lines):
            if RS_VACUOUS_ASSERT_RE.search(head_lines[ln - 1]):
                errors.append(f"{rel}:{ln}: [TEST-CONTRACT] vacuous assertion added")

    if not is_test_file:
        prod_head = mask_rust_cfg_test(head_clean)
        prod_lines = prod_head.splitlines()

        # 3. WARN-OFF: suppression creep on added non-test lines
        for ln in sorted(added_lines):
            if 1 <= ln <= len(prod_lines):
                line_code = prod_lines[ln - 1]
                raw_line = head_lines[ln - 1] if ln <= len(head_lines) else ""
                prev_raw = head_lines[ln - 2] if ln >= 2 else ""
                if ALLOW_GATE_MARKER in raw_line or ALLOW_GATE_MARKER in prev_raw:
                    continue
                for m in RS_SUPPRESS_RE.finditer(line_code):
                    lints = {x.strip() for x in m.group(2).split(",") if x.strip()}
                    if not lints.issubset(RS_STYLE_ALLOWS):
                        errors.append(
                            f"{rel}:{ln}: [WARN-OFF] new lint suppression '#[{m.group(1)}({m.group(2)})]' requires '{ALLOW_GATE_MARKER} <reason>'"
                        )

        # 4. TEST-SMUGGLE: prod mod including *_tests without #[cfg(test)]
        for m in RS_TEST_SMUGGLE_RE.finditer(prod_head):
            ln = prod_head[: m.start()].count("\n") + 1
            if ln in added_lines:
                errors.append(f"{rel}:{ln}: [TEST-SMUGGLE] test-named module included without #[cfg(test)]")
        for ln in sorted(added_lines):
            if 1 <= ln <= len(prod_lines) and prod_lines[ln - 1].strip():
                if ln <= len(head_lines) and RS_PATH_TEST_SMUGGLE_RE.search(head_lines[ln - 1]):
                    errors.append(f"{rel}:{ln}: [TEST-SMUGGLE] #[path=...test...] included without #[cfg(test)]")

        # 5. FFI-PANIC: extern "C" fn must wrap in catch_unwind or ffi_guard!
        for m in RS_EXTERN_C_RE.finditer(prod_head):
            ln = prod_head[: m.start()].count("\n") + 1
            if ln in added_lines:
                brace = prod_head.find("{", m.end())
                if brace != -1:
                    body = prod_head[brace : find_matching_brace(prod_head, brace) + 1]
                    if "catch_unwind" not in body and "ffi_guard!" not in body:
                        errors.append(
                            f"{rel}:{ln}: [FFI-PANIC] extern \"C\" fn '{m.group(1)}' must wrap body in ffi_guard! or catch_unwind"
                        )

        # 6. STAND-IN: comment stubs on added non-test lines
        for ln, ctext in head_comments:
            if ln in added_lines and STUB_COMMENT_RE.search(ctext) and ALLOW_GATE_MARKER not in ctext:
                # Verify line is still in prod area (not blanked by cfg(test))
                if ln <= len(prod_lines) and (ln <= len(head_lines) and prod_lines[ln - 1].strip() or ctext.strip()):
                    # Skip if inside #[cfg(test)] block
                    if re.search(r"#\[\s*cfg\s*\(\s*test\s*\)\s*\]", "\n".join(head_lines[:ln])):
                        continue
                    errors.append(f"{rel}:{ln}: [STAND-IN] placeholder or temporary stub comment forbidden in prod code")

    return errors


def extract_java_tests(clean_src: str) -> dict[str, bool]:
    """Return {method_name: is_disabled} for JUnit @Test methods."""
    tests: dict[str, bool] = {}
    lines = clean_src.splitlines()
    i = 0
    while i < len(lines):
        if re.search(r"@Test\b", lines[i]):
            start = max(0, i - 3)
            window = "\n".join(lines[start : min(len(lines), i + 6)])
            disabled = bool(JAVA_TEST_DISABLE_RE.search(window))
            m = re.search(r"\bvoid\s+([A-Za-z0-9_]+)\s*\(", window)
            if m:
                tests[m.group(1)] = disabled
        i += 1
    return tests


def check_java_file(rel: str, base_src: str, head_src: str, added_lines: set[int]) -> list[str]:
    errors: list[str] = []
    head_clean, head_comments = strip_java_comments_and_strings(head_src)
    base_clean, _ = strip_java_comments_and_strings(base_src)
    is_test_file = "/test/" in f"/{rel}" or rel.endswith("Test.java") or rel.endswith("Tests.java")
    head_lines = head_src.splitlines()
    clean_lines = head_clean.splitlines()

    # 1. JAVA-NO-TEST-DELETE
    base_tests = extract_java_tests(base_clean)
    head_tests = extract_java_tests(head_clean)
    for name, was_disabled in base_tests.items():
        if name not in head_tests:
            errors.append(f"{rel}: [JAVA-NO-TEST-DELETE] existing @Test '{name}' was deleted")
        elif not was_disabled and head_tests[name]:
            errors.append(f"{rel}: [JAVA-NO-TEST-DELETE] existing @Test '{name}' was disabled")
    for name, is_disabled in head_tests.items():
        if name not in base_tests and is_disabled:
            errors.append(f"{rel}: [JAVA-NO-TEST-DELETE] new @Test '{name}' starts @Disabled/@Ignore")

    # 2. JAVA-TEST-CONTRACT
    for ln in sorted(added_lines):
        if 1 <= ln <= len(head_lines) and JAVA_VACUOUS_ASSERT_RE.search(head_lines[ln - 1]):
            errors.append(f"{rel}:{ln}: [JAVA-TEST-CONTRACT] vacuous assertion added")

    if not is_test_file:
        # 3. JAVA-WARN-OFF, bad calls, empty catch
        for ln in sorted(added_lines):
            if 1 <= ln <= len(clean_lines):
                raw = head_lines[ln - 1]
                prev = head_lines[ln - 2] if ln >= 2 else ""
                if ALLOW_GATE_MARKER not in raw and ALLOW_GATE_MARKER not in prev:
                    m_sup = JAVA_SUPPRESS_RE.search(clean_lines[ln - 1])
                    if m_sup:
                        errors.append(
                            f"{rel}:{ln}: [JAVA-WARN-OFF] new @SuppressWarnings requires '{ALLOW_GATE_MARKER} <reason>'"
                        )
                if JAVA_BAD_CALL_RE.search(clean_lines[ln - 1]):
                    errors.append(f"{rel}:{ln}: [JAVA-STAND-IN] System.out.println or printStackTrace forbidden in prod")

        for m in JAVA_EMPTY_CATCH_RE.finditer(head_clean):
            ln = head_clean[: m.start()].count("\n") + 1
            if ln in added_lines:
                errors.append(f"{rel}:{ln}: [JAVA-STAND-IN] empty catch block swallows errors")

        for ln, ctext in head_comments:
            if ln in added_lines and STUB_COMMENT_RE.search(ctext) and ALLOW_GATE_MARKER not in ctext:
                errors.append(f"{rel}:{ln}: [JAVA-STAND-IN] placeholder or temporary stub comment forbidden in prod")

    return errors


def parse_added_lines_from_diff(diff_text: str) -> set[int]:
    added: set[int] = set()
    line_no = 0
    for ln in diff_text.splitlines():
        if ln.startswith("@@"):
            m = re.search(r"\+(\d+)", ln)
            if m:
                line_no = int(m.group(1))
            continue
        if ln.startswith("+++"):
            continue
        if ln.startswith("+"):
            added.add(line_no)
            line_no += 1
    return added


def get_changed_files(repo: Path, mode: str, rev_range: str | None) -> list[str]:
    if mode == "staged":
        args = ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"]
    elif mode == "dirty":
        has_head = run_git(repo, ["rev-parse", "--verify", "HEAD"], check=False).returncode == 0
        if has_head:
            args = ["diff", "HEAD", "--name-only", "--diff-filter=ACMR", "-z"]
        else:
            args = ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"]
    else:
        assert rev_range
        args = ["diff", "--name-only", "--diff-filter=ACMR", "-z", rev_range]
    out = run_git(repo, args).stdout.decode("utf-8", errors="surrogateescape")
    files = [p for p in out.split("\0") if p]
    if mode == "dirty":
        untracked = run_git(repo, ["ls-files", "--others", "--exclude-standard", "-z"]).stdout.decode(
            "utf-8", errors="surrogateescape"
        )
        for u in untracked.split("\0"):
            if u and u not in files:
                files.append(u)
    return [f for f in files if f.endswith(".rs") or f.endswith(".java")]


def read_base_and_head(repo: Path, rel: str, mode: str, rev_range: str | None) -> tuple[str, str, set[int]]:
    if mode == "staged":
        base_proc = run_git(repo, ["show", f"HEAD:{rel}"], check=False)
        base_src = base_proc.stdout.decode("utf-8", errors="replace") if base_proc.returncode == 0 else ""
        head_src = run_git(repo, ["show", f":{rel}"]).stdout.decode("utf-8", errors="replace")
        diff_txt = run_git(repo, ["diff", "--cached", "-U0", "--", rel]).stdout.decode("utf-8", errors="replace")
        return base_src, head_src, parse_added_lines_from_diff(diff_txt)

    if mode == "dirty":
        base_proc = run_git(repo, ["show", f"HEAD:{rel}"], check=False)
        base_src = base_proc.stdout.decode("utf-8", errors="replace") if base_proc.returncode == 0 else ""
        head_src = (repo / rel).read_text(encoding="utf-8", errors="replace")
        if base_proc.returncode == 0:
            diff_txt = run_git(repo, ["diff", "HEAD", "-U0", "--", rel]).stdout.decode("utf-8", errors="replace")
            added = parse_added_lines_from_diff(diff_txt)
        else:
            added = set(range(1, len(head_src.splitlines()) + 1))
        return base_src, head_src, added

    assert rev_range and ".." in rev_range
    base_ref, head_ref = rev_range.split("..", 1)
    base_proc = run_git(repo, ["show", f"{base_ref}:{rel}"], check=False)
    base_src = base_proc.stdout.decode("utf-8", errors="replace") if base_proc.returncode == 0 else ""
    head_src = run_git(repo, ["show", f"{head_ref}:{rel}"]).stdout.decode("utf-8", errors="replace")
    diff_txt = run_git(repo, ["diff", "-U0", rev_range, "--", rel]).stdout.decode("utf-8", errors="replace")
    return base_src, head_src, parse_added_lines_from_diff(diff_txt)


def check_repo(repo: Path, mode: str, rev_range: str | None = None) -> list[str]:
    errors: list[str] = []
    for rel in get_changed_files(repo, mode, rev_range):
        base_src, head_src, added = read_base_and_head(repo, rel, mode, rev_range)
        if rel.endswith(".rs"):
            errors.extend(check_rust_file(rel, base_src, head_src, added))
        elif rel.endswith(".java"):
            errors.extend(check_java_file(rel, base_src, head_src, added))
    return errors


def run_selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="gate_check_st_") as td:
        tmp = Path(td)
        run_git(tmp, ["init", "-q"])
        run_git(tmp, ["config", "user.email", "test@example.com"])
        run_git(tmp, ["config", "user.name", "Test"])

        (tmp / "src").mkdir()
        (tmp / "src" / "lib.rs").write_text(
            "pub fn add(a: i32, b: i32) -> i32 { a + b }\n"
            "#[cfg(test)]\n"
            "mod tests {\n"
            "    use super::*;\n"
            "    #[test]\n"
            "    fn adds_numbers() {\n"
            "        assert_eq!(add(2, 3), 5);\n"
            "    }\n"
            "}\n",
            encoding="utf-8",
        )
        (tmp / "src" / "AppTest.java").write_text(
            "class AppTest {\n"
            "  @Test\n"
            "  void works() { assertEquals(5, 2 + 3); }\n"
            "}\n",
            encoding="utf-8",
        )
        run_git(tmp, ["add", "."])
        run_git(tmp, ["commit", "-q", "-m", "base"])

        # 1. Clean Rust + Java edit passes
        (tmp / "src" / "good_ffi.rs").write_text(
            'pub extern "C" fn safe_entry() -> i32 { ffi_guard!(0) }\n',
            encoding="utf-8",
        )
        errs = check_repo(tmp, "dirty")
        assert not errs, f"clean FFI failed: {errs}"
        (tmp / "src" / "good_ffi.rs").unlink()

        # 2. Rust: deleted test, suppression creep, vacuous assert, naked extern "C", stub comment
        stub_word = "FIX" + "ME"
        vac_rs = "assert!" + "(true);"
        (tmp / "src" / "lib.rs").write_text(
            "#[allow(clippy::unwrap_used)]\n"
            f"// {stub_word} later\n"
            'pub extern "C" fn bad_entry() -> i32 { 1 }\n'
            "pub fn add(a: i32, b: i32) -> i32 { a + b }\n"
            "#[cfg(test)]\n"
            "mod tests {\n"
            "    #[test]\n"
            f"    fn fake() {{ {vac_rs} }}\n"
            "}\n",
            encoding="utf-8",
        )
        errs = check_repo(tmp, "dirty")
        assert any("[NO-TEST-DELETE]" in e for e in errs), f"NO-TEST-DELETE missed: {errs}"
        assert any("[WARN-OFF]" in e for e in errs), f"WARN-OFF missed: {errs}"
        assert any("[FFI-PANIC]" in e for e in errs), f"FFI-PANIC missed: {errs}"
        assert any("[STAND-IN]" in e for e in errs), f"STAND-IN missed: {errs}"
        assert any("[TEST-CONTRACT]" in e for e in errs), f"TEST-CONTRACT missed: {errs}"

        # 3. Java: disabled test, empty catch, @SuppressWarnings
        (tmp / "src" / "AppTest.java").write_text(
            "class AppTest {\n"
            "  @Disabled\n"
            "  @Test\n"
            "  void works() { assertEquals(5, 2 + 3); }\n"
            "}\n",
            encoding="utf-8",
        )
        (tmp / "src" / "Bad.java").write_text(
            '@SuppressWarnings("unchecked")\n'
            "class Bad {\n"
            "  void run() { try { int x = 1; } catch (Exception e) {} }\n"
            "}\n",
            encoding="utf-8",
        )
        errs = check_repo(tmp, "dirty")
        assert any("[JAVA-NO-TEST-DELETE]" in e for e in errs), f"JAVA-NO-TEST-DELETE missed: {errs}"
        assert any("[JAVA-WARN-OFF]" in e for e in errs), f"JAVA-WARN-OFF missed: {errs}"
        assert any("empty catch" in e for e in errs), f"empty catch missed: {errs}"

    print("gate_check.py --selftest: ALL PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Rust and Java anti-evasion gate")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--staged", action="store_true")
    group.add_argument("--dirty", action="store_true")
    group.add_argument("--range", dest="rev_range", type=str)
    group.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    try:
        if args.selftest:
            return run_selftest()
        repo = find_repo_root()
        mode = "staged" if args.staged else ("dirty" if args.dirty else "range")
        errors = check_repo(repo, mode, args.rev_range)
        if errors:
            for e in errors:
                print(f"FAIL: {e}", file=sys.stderr)
            return 1
        print(f"gate_check.py ({mode}): PASS")
        return 0
    except Exception as exc:
        print(f"ERROR (fail-closed): {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
