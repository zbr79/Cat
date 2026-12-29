#!/usr/bin/env python3
"""Workflow 5.0 ticket validator, label linter, Status-lock guard, and monotonic ID allocator.

Works identically across Antigravity, Codex, and Claude via git pre-commit and CI.

Modes:
  --staged       Check staged ticket files in docs/tickets/ (blocks implementer - Status: edits).
  --all          Check all tracked ticket files.
  check <PATH>   Validate one ticket file (shape, brevity, labels).
  new-id         Print next monotonic ticket ID (e.g. T001).
  --selftest     Run adversarial tests in a temporary git repository.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

VALID_LABELS = {"HIGH", "MED", "LOW", "GUESS"}
BANNED_LABEL_RE = re.compile(r"\((measured|inferred)\)|\bchecked\s*/\s*not\s+checked\b", re.IGNORECASE)
STATUS_LINE_RE = re.compile(r"^\s*-\s*Status\s*:", re.IGNORECASE)
TICKET_FILE_RE = re.compile(r"^docs/tickets/([A-Z]+)(\d+)\.md$")
VALID_STATUSES = {"Open", "Ready to verify", "Approved", "Rejected", "Closed", "On hold"}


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


def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text.strip()))


def validate_ticket_text(rel: str, text: str) -> list[str]:
    errors: list[str] = []
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        errors.append(f"{rel}:1: ticket must start with '# <ID> <title>'")

    # Header status check
    found_status = False
    for idx, ln in enumerate(lines[:20], start=1):
        if STATUS_LINE_RE.match(ln):
            found_status = True
            val = ln.split(":", 1)[1].strip()
            if val not in VALID_STATUSES:
                errors.append(f"{rel}:{idx}: invalid Status '{val}' (expected one of {sorted(VALID_STATUSES)})")
    if not found_status:
        errors.append(f"{rel}: missing '- Status:' header")

    # Parse sections
    section = ""
    done_when_issues: list[tuple[int, str, dict[str, str]]] = []
    cur_issue: tuple[int, str, dict[str, str]] | None = None

    for idx, ln in enumerate(lines, start=1):
        if BANNED_LABEL_RE.search(ln):
            errors.append(f"{rel}:{idx}: banned evidence wording (use HIGH/MED/LOW/GUESS)")

        if ln.startswith("## "):
            section = ln[3:].strip()
            cur_issue = None
            continue

        if section == "Done when":
            m_top = re.match(r"^-\s+(.+)$", ln)
            m_sub = re.match(r"^\s{2,}-\s*(name|words|check|play)\s*:\s*(.*)$", ln)
            if m_top:
                issue_txt = m_top.group(1).strip()
                cur_issue = (idx, issue_txt, {})
                done_when_issues.append(cur_issue)
                wc = word_count(issue_txt)
                if wc > 30:
                    errors.append(f"{rel}:{idx}: Done when issue has {wc} words (cap 30)")
            elif m_sub and cur_issue is not None:
                k, v = m_sub.group(1), m_sub.group(2).strip()
                cur_issue[2][k] = v
                if k == "check":
                    wc = word_count(v)
                    if wc > 40:
                        errors.append(f"{rel}:{idx}: Done when check has {wc} words (cap 40)")

        elif section == "Decisions":
            s = ln.strip()
            if s.startswith("|") and s.endswith("|"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if not cells or cells[0].lower() == "time" or all(set(c) <= {"-", ":"} for c in cells):
                    continue
                label = cells[-1].strip("`* ")
                if label not in VALID_LABELS:
                    errors.append(
                        f"{rel}:{idx}: Decisions row label '{label}' must be one of HIGH, MED, LOW, GUESS"
                    )

        elif section == "Proofs":
            m_pt = re.match(r"^-\s+point\s+\d+\s*:\s*(.+)$", ln)
            if m_pt:
                wc = word_count(m_pt.group(1))
                if wc > 60:
                    errors.append(f"{rel}:{idx}: first-line proof note has {wc} words (cap 60)")

    for idx, _, meta in done_when_issues:
        if "name" not in meta or not meta["name"]:
            errors.append(f"{rel}:{idx}: Done when issue missing '- name:'")
        if "check" not in meta or not meta["check"]:
            errors.append(f"{rel}:{idx}: Done when issue missing '- check:'")

    return errors


def check_status_lock(repo: Path, rel: str) -> list[str]:
    """Block implementers from modifying '- Status:' on existing tickets unless ALLOW_STATUS_EDIT=1."""
    if os.environ.get("ALLOW_STATUS_EDIT") == "1":
        return []
    base_proc = run_git(repo, ["show", f"HEAD:{rel}"], check=False)
    if base_proc.returncode != 0:
        return []  # New ticket file creation is allowed
    base_lines = [ln.strip() for ln in base_proc.stdout.decode("utf-8", errors="replace").splitlines() if STATUS_LINE_RE.match(ln)]
    head_lines = [
        ln.strip()
        for ln in run_git(repo, ["show", f":{rel}"]).stdout.decode("utf-8", errors="replace").splitlines()
        if STATUS_LINE_RE.match(ln)
    ]
    if base_lines != head_lines:
        return [
            f"{rel}: [STATUS-LOCK] implementer cannot edit '- Status:' (set ALLOW_STATUS_EDIT=1 for verifier/coordinator)"
        ]
    return []


def list_ticket_files(repo: Path, mode: str) -> list[str]:
    if mode == "staged":
        args = ["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"]
    else:
        args = ["ls-files", "-z"]
    raw = run_git(repo, args).stdout.decode("utf-8", errors="surrogateescape")
    return [p.replace("\\", "/") for p in raw.split("\0") if TICKET_FILE_RE.match(p.replace("\\", "/"))]


def check_repo(repo: Path, mode: str) -> list[str]:
    errors: list[str] = []
    for rel in list_ticket_files(repo, mode):
        if mode == "staged":
            text = run_git(repo, ["show", f":{rel}"]).stdout.decode("utf-8", errors="replace")
            errors.extend(check_status_lock(repo, rel))
        else:
            text = (repo / rel).read_text(encoding="utf-8", errors="replace")
        errors.extend(validate_ticket_text(rel, text))
    return errors


def allocate_new_id(repo: Path, prefix: str = "T") -> str:
    tdir = repo / "docs" / "tickets"
    max_num = 0
    if tdir.is_dir():
        for p in tdir.iterdir():
            m = re.match(rf"^{re.escape(prefix)}(\d+)\.md$", p.name)
            if m:
                max_num = max(max_num, int(m.group(1)))
    return f"{prefix}{max_num + 1:03d}"


def run_selftest() -> int:
    with tempfile.TemporaryDirectory(prefix="ticket_check_st_") as td:
        tmp = Path(td)
        run_git(tmp, ["init", "-q"])
        run_git(tmp, ["config", "user.email", "test@example.com"])
        run_git(tmp, ["config", "user.name", "Test"])
        tdir = tmp / "docs" / "tickets"
        tdir.mkdir(parents=True)

        assert allocate_new_id(tmp) == "T001"

        good = (
            "# T001 Login validation\n\n"
            "- Status: Open\n"
            "- Kind: Bug\n\n"
            "## User's words\n\n"
            "> Fix blank email login (2026-12-28 18:00)\n\n"
            "## Done when\n\n"
            "- Blank email shows clear validation error.\n"
            "  - name: Blank email check\n"
            "  - words: \"Fix blank email login\"\n"
            "  - check: Submit empty email and verify error banner appears.\n\n"
            "## Decisions\n\n"
            "| time | decision | why | evidence | label |\n"
            "|---|---|---|---|---|\n"
            "| 18:00 | Reject empty string | Spec requires email | auth.rs:42 | HIGH |\n\n"
            "## Proofs\n\n"
            "- point 1: Added empty check and verified banner on form submit.\n"
        )
        (tdir / "T001.md").write_text(good, encoding="utf-8")
        run_git(tmp, ["add", "docs/tickets/T001.md"])
        errs = check_repo(tmp, "staged")
        assert not errs, f"good ticket failed: {errs}"
        run_git(tmp, ["commit", "-q", "-m", "add T001"])
        assert allocate_new_id(tmp) == "T002"

        # Test Status lock + bad label + banned wording + >30w issue
        bad = good.replace("- Status: Open", "- Status: Approved").replace("| HIGH |", "| SURE |")
        bad += "\n- " + " ".join(["word"] * 35) + "\n"
        bad = bad.replace("## Done when\n\n", "## Done when\n\n- " + " ".join(["word"] * 35) + "\n")
        bad += "Note: (inferred) guess.\n"
        (tdir / "T001.md").write_text(bad, encoding="utf-8")
        run_git(tmp, ["add", "docs/tickets/T001.md"])
        errs = check_repo(tmp, "staged")
        assert any("[STATUS-LOCK]" in e for e in errs), f"status lock missed: {errs}"
        assert any("Decisions row label" in e for e in errs), f"label lint missed: {errs}"
        assert any("banned evidence wording" in e for e in errs), f"banned wording missed: {errs}"
        assert any("cap 30" in e for e in errs), f"brevity cap missed: {errs}"

    print("ticket_check.py --selftest: ALL PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Workflow 5.0 ticket validator and ID allocator")
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("cmd", nargs="?")
    parser.add_argument("target", nargs="?")
    args = parser.parse_args()

    try:
        if args.selftest:
            return run_selftest()
        repo = find_repo_root()
        if args.cmd == "new-id":
            prefix = args.target or "T"
            print(allocate_new_id(repo, prefix))
            return 0
        if args.cmd == "check" and args.target:
            p = Path(args.target)
            if not p.is_absolute():
                p = repo / p
            errs = validate_ticket_text(str(args.target), p.read_text(encoding="utf-8"))
            if errs:
                for e in errs:
                    print(f"FAIL: {e}", file=sys.stderr)
                return 1
            print(f"ticket_check.py check ({args.target}): PASS")
            return 0
        mode = "staged" if args.staged else "all"
        errs = check_repo(repo, mode)
        if errs:
            for e in errs:
                print(f"FAIL: {e}", file=sys.stderr)
            return 1
        print(f"ticket_check.py ({mode}): PASS")
        return 0
    except Exception as exc:
        print(f"ERROR (fail-closed): {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
