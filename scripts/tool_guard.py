#!/usr/bin/env python3
"""Fail-closed PreToolUse safety guard for Claude Code (.claude/settings.json).

Blocks:
  1. git commit/push/merge --no-verify (hook bypass)
  2. git push --force/-f to shared branches or direct push to main/master
  3. Reading or writing secret/credential files (.env, *.pem, *.key, credentials, api_keys)
  4. Editing protected gate/hook/CI files unless ALLOW_TOOL_EDIT=1
  5. Unbounded tail -f/-F/--follow without --pid or timeout
  6. Win32 desktop-lock/capture API calls
"""
from __future__ import annotations

import json
import os
import re
import sys

NO_VERIFY_RE = re.compile(r"\bgit\b[^\n]*\s(--no-verify|-n)\b")
FORCE_PUSH_RE = re.compile(r"\bgit\s+push\b[^\n]*(\s--force\b|\s-f\b)")
FORCE_WITH_LEASE_RE = re.compile(r"--force-with-lease\b")
MAIN_PUSH_RE = re.compile(r"\bgit\s+push\b[^\n]*\b(origin\s+)?(HEAD:)?(refs/heads/)?(main|master)\b")
TAIL_FOLLOW_RE = re.compile(r"\btail\b[^\n]*(\s-[fF]\b|--follow\b)")
TAIL_BOUNDED_RE = re.compile(r"(--pid\b|\btimeout\s+\d+)")
SECRET_PATH_RE = re.compile(
    r"(^|[\\/])(\.env(\..+)?|.*\.(pem|key|p12|pfx)|.*credentials.*|api_keys.*|.*secret.*\.json)$",
    re.IGNORECASE,
)
ALLOWED_ENV_EXAMPLE_RE = re.compile(r"(^|[\\/])\.env\.example$", re.IGNORECASE)
PROTECTED_EDIT_RE = re.compile(
    r"(^|[\\/])(\.githooks[\\/]|\.github[\\/]workflows[\\/]|scripts[\\/](repo_gate|gate_check|tool_guard)\.py$|config[\\/]repo_policy\.json$|clippy\.toml$)",
    re.IGNORECASE,
)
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


def evaluate(payload: dict) -> str | None:
    tool = str(payload.get("tool_name") or payload.get("tool") or "")
    tinput = payload.get("tool_input") or {}
    if not isinstance(tinput, dict):
        return None

    # Shell commands
    cmd = str(tinput.get("command") or tinput.get("CommandLine") or "")
    if cmd:
        if NO_VERIFY_RE.search(cmd):
            return "Blocked: --no-verify hook bypass is forbidden."
        if MAIN_PUSH_RE.search(cmd) and os.environ.get("ALLOW_TRUNK_PUSH") != "1":
            return "Blocked: direct push to main/master is forbidden (open a PR)."
        if FORCE_PUSH_RE.search(cmd) and not FORCE_WITH_LEASE_RE.search(cmd):
            return "Blocked: raw git push --force forbidden (use --force-with-lease on feature branches only)."
        if TAIL_FOLLOW_RE.search(cmd) and not TAIL_BOUNDED_RE.search(cmd):
            return "Blocked: unbounded tail -f/-F forbidden (add --pid or literal timeout N)."
        if WIN32_DESKTOP_BAN_RE.search(cmd):
            return "Blocked: Win32 desktop-lock/capture APIs are forbidden."

    # File read/write/edit targets
    path_str = str(tinput.get("file_path") or tinput.get("path") or tinput.get("Path") or "")
    if path_str:
        if SECRET_PATH_RE.search(path_str) and not ALLOWED_ENV_EXAMPLE_RE.search(path_str):
            return "Blocked: access to secret/credential files is forbidden."
        is_write = tool in ("Write", "Edit", "MultiEdit", "NotebookEdit", "write_file", "edit_file")
        if is_write and PROTECTED_EDIT_RE.search(path_str) and os.environ.get("ALLOW_TOOL_EDIT") != "1":
            return "Blocked: tool-fix boundary forbids editing gates/hooks/CI without ALLOW_TOOL_EDIT=1."

    # Content checks on writes/edits
    content = str(tinput.get("content") or tinput.get("new_string") or tinput.get("Replacement") or "")
    if content and WIN32_DESKTOP_BAN_RE.search(content):
        return "Blocked: writing Win32 desktop-lock/capture APIs is forbidden."

    return None


def run_selftest() -> int:
    assert evaluate({"tool_name": "Bash", "tool_input": {"command": "git commit --no-verify -m x"}})
    assert evaluate({"tool_name": "Bash", "tool_input": {"command": "git push origin main"}})
    assert evaluate({"tool_name": "Bash", "tool_input": {"command": "git push --force origin feat"}})
    assert evaluate({"tool_name": "Bash", "tool_input": {"command": "git push --force-with-lease origin feat"}}) is None
    assert evaluate({"tool_name": "Bash", "tool_input": {"command": "tail -f app.log"}})
    assert evaluate({"tool_name": "Bash", "tool_input": {"command": "timeout 10 tail -f app.log"}}) is None
    assert evaluate({"tool_name": "Read", "tool_input": {"file_path": "/repo/.env"}})
    assert evaluate({"tool_name": "Read", "tool_input": {"file_path": "/repo/.env.example"}}) is None
    assert evaluate({"tool_name": "Edit", "tool_input": {"file_path": "scripts/repo_gate.py", "new_string": "pass"}})
    assert evaluate({"tool_name": "Edit", "tool_input": {"file_path": "src/main.rs", "new_string": "fn f() {}"}}) is None
    print("tool_guard.py --selftest: ALL PASS")
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        return run_selftest()
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return 0
        payload = json.loads(raw)
        reason = evaluate(payload)
        if reason:
            out = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
            print(json.dumps(out))
        return 0
    except Exception as exc:
        out = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": f"tool_guard fail-closed error: {exc}",
            }
        }
        print(json.dumps(out))
        return 0


if __name__ == "__main__":
    sys.exit(main())
