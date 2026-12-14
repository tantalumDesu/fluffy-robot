"""Run the documented verification suite (the one gate list for local and CI).

This runs the Python checks listed in README "Refresh and verify" in order and
stops on the first failure. The CI workflow (.github/workflows/verify.yml)
runs this suite plus the documentation formatting check on every pull request.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = [
    [sys.executable, "tools/organize_core.py", "--check"],
    [sys.executable, "tools/format_canon.py", "--check"],
    [sys.executable, "tools/audit_core.py"],
    [sys.executable, "tools/source_audit.py"],
    [sys.executable, "tools/audit_docs.py"],
    [sys.executable, "tools/normalize_templates.py", "--check"],
    [sys.executable, "tools/untyped_entries.py", "--check"],
    [sys.executable, "-m", "unittest", "discover", "-s", "tools", "-t", "."],
]


def main() -> int:
    for command in COMMANDS:
        label = " ".join(command)
        print(f"==> {label}", flush=True)
        completed = subprocess.run(command, cwd=ROOT)
        if completed.returncode != 0:
            print(f"FAILED ({completed.returncode}): {label}", file=sys.stderr, flush=True)
            return completed.returncode
    print("All verification checks passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
