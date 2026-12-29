#!/usr/bin/env python3
"""One-command Day-1 setup and verification for your full portable working environment."""
from __future__ import annotations

import argparse
import os
import stat
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path) -> None:
    print(f"+ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(cwd), check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Activate .githooks and run all 4 gate self-tests")
    parser.add_argument("--test-only", action="store_true", help="Run self-tests only without touching git config")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    py = sys.executable

    if not args.test_only:
        if not (root / ".git").exists():
            print("Note: not a git repo yet. Run 'git init -b main' first, then re-run scripts/setup.py.", file=sys.stderr)
            return 1
        run(["git", "config", "core.hooksPath", ".githooks"], root)
        if os.name != "nt":
            for hook in (root / ".githooks").iterdir():
                if hook.is_file():
                    hook.chmod(hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    run([py, "-X", "utf8", str(root / "scripts" / "repo_gate.py"), "--selftest"], root)
    run([py, "-X", "utf8", str(root / "scripts" / "ticket_check.py"), "--selftest"], root)
    run([py, "-X", "utf8", str(root / "scripts" / "gate_check.py"), "--selftest"], root)
    run([py, "-X", "utf8", str(root / "scripts" / "tool_guard.py"), "--selftest"], root)

    if not args.test_only:
        run([py, "-X", "utf8", str(root / "scripts" / "repo_gate.py"), "--all"], root)
        run([py, "-X", "utf8", str(root / "scripts" / "ticket_check.py"), "--all"], root)

    print("Full environment setup and verification complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
