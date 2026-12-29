#!/usr/bin/env python3
"""Fail-closed repository hygiene, secret-redaction, policy, and tamper gate.

Modes:
  --staged    Check git staged paths and added lines (fast pre-commit mode).
  --all       Check all tracked files in the repository (CI mode).
  --selftest  Run adversarial tests inside isolated temporary git repositories.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Iterable

SECRET_FILENAME_RE = re.compile(
    r"(^|/)(\.env(\..+)?|.*\.(pem|key|p12|pfx)|.*credentials.*|api_keys.*|.*secret.*\.json)$",
    re.IGNORECASE,
)
ALLOWED_ENV_EXAMPLE_RE = re.compile(r"(^|/)\.env\.example$", re.IGNORECASE)
BACKUP_FILE_RE = re.compile(r"\.(bak|old|orig)(\.[^/]*)?$|\.bak[-_0-9]", re.IGNORECASE)

SECRET_LINE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private-key-header", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("github-token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("openai-or-anthropic-key", re.compile(r"\bsk-(ant-|proj-)?[A-Za-z0-9_-]{24,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
]

USER_HOME_PATH_RE = re.compile(
    r"([A-Za-z]:\\Users\\[^\\\s\"'`<>]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/)"
)
HOME_PLACEHOLDER_RE = re.compile(r"(<name>|<user>|username|example)", re.IGNORECASE)

WIN32_DESKTOP_BAN_RE = re.compile(
    r"\b("
    + "|".join(
        [
            "Create" + "DesktopW",
            "Create" + "DesktopA",
            "SetThread" + "Desktop",
            "Switch" + "Desktop",
            "LockWork" + "Station",
            "Print" + "Window",
        ]
    )
    + r")\b"
)

NO_2D_GAME_RE = re.compile(r"""getContext\(\s*['"]2d['"]|\bgame_sprites\b""")

LF_REQUIRED_RE = re.compile(r"(^\.githooks/|\.sh$)")
INVALID_WIN_CHAR_RE = re.compile(r"[\x00-\x1f<>:\"|?*\ue000-\uf8ff]")


def run_git(repo: Path, args: list[str], check: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=check,
    )


def find_repo_root(start: Path | None = None) -> Path:
    proc = run_git(start or Path.cwd(), ["rev-parse", "--show-toplevel"])
    return Path(proc.stdout.decode("utf-8", errors="replace").strip())


def load_policy(repo: Path, policy_override: Path | None = None) -> dict:
    path = policy_override or (repo / "config" / "repo_policy.json")
    if not path.is_file():
        raise RuntimeError(f"missing policy file: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def get_target_files(repo: Path, mode: str) -> list[str]:
    if mode == "staged":
        proc = run_git(repo, ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"])
    else:
        proc = run_git(repo, ["ls-files", "-z"])
    raw = proc.stdout.decode("utf-8", errors="surrogateescape")
    return [p for p in raw.split("\0") if p]


def read_blob(repo: Path, rel_path: str, mode: str) -> bytes:
    if mode == "staged":
        proc = run_git(repo, ["show", f":{rel_path}"])
        return proc.stdout
    return (repo / rel_path).read_bytes()


def iter_added_lines(repo: Path, rel_path: str) -> Iterable[tuple[int, str]]:
    proc = run_git(repo, ["diff", "--cached", "-U0", "--", rel_path])
    text = proc.stdout.decode("utf-8", errors="replace")
    line_no = 0
    for raw_line in text.splitlines():
        if raw_line.startswith("@@"):
            m = re.search(r"\+(\d+)", raw_line)
            if m:
                line_no = int(m.group(1))
            continue
        if raw_line.startswith("+++"):
            continue
        if raw_line.startswith("+"):
            yield line_no, raw_line[1:]
            line_no += 1


def is_binary_bytes(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def check_repo(repo: Path, mode: str, policy_override: Path | None = None) -> list[str]:
    policy = load_policy(repo, policy_override)
    errors: list[str] = []
    allowed_root = set(policy.get("allowed_root_entries", []))
    forbid_root = set(policy.get("forbid_root_files", []))
    doc_caps: dict[str, int] = policy.get("doc_max_bytes", {})
    protected_prefixes: list[str] = policy.get("protected_paths", [])
    max_binary = int(policy.get("max_binary_bytes", 524288))
    allow_tool_edit = os.environ.get("ALLOW_TOOL_EDIT") == "1"

    files = get_target_files(repo, mode)
    for rel in files:
        norm = rel.replace("\\", "/")
        parts = norm.split("/")
        top = parts[0]

        for part in parts:
            if INVALID_WIN_CHAR_RE.search(part):
                errors.append(f"{norm}: invalid filename character or private-use codepoint")

        if allowed_root and top not in allowed_root:
            errors.append(f"{norm}: top-level entry '{top}' not in config/repo_policy.json allowed_root_entries")

        if len(parts) == 1 and top in forbid_root:
            errors.append(f"{norm}: forbidden duplicate root instruction file (keep single AGENTS.md)")

        if BACKUP_FILE_RE.search(norm):
            errors.append(f"{norm}: suffix backup file forbidden (use git history)")

        if SECRET_FILENAME_RE.search(norm) and not ALLOWED_ENV_EXAMPLE_RE.search(norm):
            errors.append(f"{norm}: [SECRET] credential or key file forbidden (<REDACTED>)")
            continue

        if mode == "staged" and not allow_tool_edit:
            for pref in protected_prefixes:
                if norm == pref or norm.startswith(pref):
                    errors.append(
                        f"{norm}: protected gate/hook/CI path modified (set ALLOW_TOOL_EDIT=1 if intentional)"
                    )
                    break

        try:
            data = read_blob(repo, norm, mode)
        except Exception as exc:
            errors.append(f"{norm}: failed to read content ({exc})")
            continue

        if norm in doc_caps and len(data) > doc_caps[norm]:
            errors.append(f"{norm}: {len(data)} bytes exceeds cap of {doc_caps[norm]} bytes")

        if LF_REQUIRED_RE.search(norm):
            has_crlf = b"\r\n" in data
            wt_file = repo / norm
            if not has_crlf and wt_file.is_file():
                has_crlf = b"\r\n" in wt_file.read_bytes()
            if has_crlf:
                errors.append(f"{norm}: CRLF line endings forbidden in hooks/shell scripts (use LF)")

        if is_binary_bytes(data):
            if len(data) > max_binary:
                errors.append(f"{norm}: binary file ({len(data)} bytes) exceeds {max_binary}-byte cap")
            continue

        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"{norm}: non-UTF-8 text file forbidden")
            continue

        lines_to_scan: Iterable[tuple[int, str]]
        if mode == "staged":
            lines_to_scan = iter_added_lines(repo, norm)
        else:
            lines_to_scan = enumerate(text.splitlines(), start=1)

        for lineno, line in lines_to_scan:
            for rule_name, pat in SECRET_LINE_PATTERNS:
                if pat.search(line):
                    errors.append(f"{norm}:{lineno}: [SECRET] {rule_name} detected (<REDACTED>)")
            m_home = USER_HOME_PATH_RE.search(line)
            if m_home and not HOME_PLACEHOLDER_RE.search(m_home.group(0)):
                errors.append(f"{norm}:{lineno}: [PRIVACY] hardcoded user home path detected (<REDACTED>)")
            if WIN32_DESKTOP_BAN_RE.search(line):
                errors.append(f"{norm}:{lineno}: [SAFETY] Win32 desktop-lock/capture API forbidden")
            if (
                norm != "scripts/repo_gate.py"
                and (mode == "staged" or norm.startswith("crates/cat-desktop/"))
                and NO_2D_GAME_RE.search(line)
            ):
                errors.append(f"{norm}:{lineno}: [3D-ONLY] 2D canvas/sprite game fallback forbidden by DECISIONS.md")

    return errors


def _init_temp_repo(tmp: Path) -> None:
    run_git(tmp, ["init", "-q"])
    run_git(tmp, ["config", "user.email", "test@example.com"])
    run_git(tmp, ["config", "user.name", "Test"])
    run_git(tmp, ["config", "core.autocrlf", "false"])
    (tmp / "config").mkdir(parents=True, exist_ok=True)
    (tmp / "config" / "repo_policy.json").write_text(
        json.dumps(
            {
                "trunk_branch": "main",
                "allowed_root_entries": [".githooks", "AGENTS.md", "CLAUDE.md", "config", "src"],
                "doc_max_bytes": {"AGENTS.md": 64, "CLAUDE.md": 64},
                "forbid_root_files": ["GEMINI.md"],
                "protected_paths": [".githooks/"],
                "max_binary_bytes": 128,
            }
        ),
        encoding="utf-8",
    )
    run_git(tmp, ["add", "config/repo_policy.json"])
    run_git(tmp, ["commit", "-q", "-m", "init"])


def run_selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="repo_gate_st_") as td:
        tmp = Path(td)
        _init_temp_repo(tmp)

        # 1. Clean commit passes
        (tmp / "src").mkdir()
        (tmp / "src" / "ok.txt").write_text("clean content\n", encoding="utf-8")
        run_git(tmp, ["add", "src/ok.txt"])
        errs = check_repo(tmp, "staged")
        assert not errs, f"expected clean pass, got {errs}"

        # 2. Zero-echo secret block
        fake_tok = "ghp_" + "A" * 36
        (tmp / "src" / "leak.txt").write_text(f"token={fake_tok}\n", encoding="utf-8")
        run_git(tmp, ["add", "src/leak.txt"])
        errs = check_repo(tmp, "staged")
        assert any("[SECRET]" in e and fake_tok not in e for e in errs), f"secret zero-echo failed: {errs}"
        run_git(tmp, ["reset", "-q", "HEAD", "src/leak.txt"])
        (tmp / "src" / "leak.txt").unlink()

        # 3. Hardcoded user home path block
        fake_home = "C:\\" + "Users\\alice\\work"
        (tmp / "src" / "home.txt").write_text(f"p = '{fake_home}'\n", encoding="utf-8")
        run_git(tmp, ["add", "src/home.txt"])
        errs = check_repo(tmp, "staged")
        assert any("[PRIVACY]" in e and "alice" not in e for e in errs), f"home-path failed: {errs}"
        run_git(tmp, ["reset", "-q", "HEAD", "src/home.txt"])
        (tmp / "src" / "home.txt").unlink()

        # 4. Disallowed root file & forbidden GEMINI.md & .bak
        (tmp / "stray.txt").write_text("oops\n", encoding="utf-8")
        (tmp / "GEMINI.md").write_text("dup\n", encoding="utf-8")
        (tmp / "src" / "a.txt.bak").write_text("old\n", encoding="utf-8")
        run_git(tmp, ["add", "stray.txt", "GEMINI.md", "src/a.txt.bak"])
        errs = check_repo(tmp, "staged")
        assert any("allowed_root_entries" in e for e in errs), f"root allowlist failed: {errs}"
        assert any("GEMINI.md" in e for e in errs), f"forbid root failed: {errs}"
        assert any("backup file" in e for e in errs), f"bak guard failed: {errs}"
        run_git(tmp, ["reset", "-q", "HEAD", "stray.txt", "GEMINI.md", "src/a.txt.bak"])

        # 5. CRLF hook + protected path block + doc cap + Win32 desktop ban
        (tmp / ".githooks").mkdir()
        (tmp / ".githooks" / "pre-commit").write_bytes(b"#!/bin/sh\r\necho hi\r\n")
        (tmp / "AGENTS.md").write_text("x" * 100 + "\n", encoding="utf-8")
        bad_api = "Create" + "DesktopW"
        (tmp / "src" / "win.py").write_text(f"fn = {bad_api}\n", encoding="utf-8")
        bad_2d = 'ctx = c.get' + 'Context("2d")'
        (tmp / "src" / "bad2d.js").write_text(f"{bad_2d}\n", encoding="utf-8")
        run_git(tmp, ["add", ".githooks/pre-commit", "AGENTS.md", "src/win.py", "src/bad2d.js"])
        errs = check_repo(tmp, "staged")
        assert any("CRLF" in e for e in errs), f"CRLF guard failed: {errs}"
        assert any("protected" in e for e in errs), f"protected guard failed: {errs}"
        assert any("exceeds cap" in e for e in errs), f"doc cap failed: {errs}"
        assert any("[SAFETY]" in e for e in errs), f"Win32 desktop guard failed: {errs}"
        assert any("[3D-ONLY]" in e for e in errs), f"3D-only guard failed: {errs}"

    print("repo_gate.py --selftest: ALL PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Repository hygiene and safety gate")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--staged", action="store_true")
    group.add_argument("--all", action="store_true")
    group.add_argument("--selftest", action="store_true")
    parser.add_argument("--policy", type=Path, default=None)
    args = parser.parse_args()

    try:
        if args.selftest:
            return run_selftest()
        repo = find_repo_root()
        mode = "staged" if args.staged else "all"
        errors = check_repo(repo, mode, args.policy)
        if errors:
            for e in errors:
                print(f"FAIL: {e}", file=sys.stderr)
            return 1
        print(f"repo_gate.py ({mode}): PASS")
        return 0
    except Exception as exc:
        print(f"ERROR (fail-closed): {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
