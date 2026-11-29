#!/usr/bin/env python3
"""Names starting with __ are kept for the interpreter (added 29 Nov 2026). A scope's link to the
scope around it is the name __parent__, so lunna code could read the interpreter's scopes as a
record (every name in reach) and, with let __parent__ = ... in ..., replace the link for what it
ran. Run: python3 names_selftest.py (exit 0 when every check holds)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = [
    ("__parent__", False, "names starting with __ are kept for the interpreter"),
    ("let __parent__ = 1 in __parent__", False, "names starting with __ are kept for the interpreter"),
    ("keys(__parent__)", False, "names starting with __ are kept for the interpreter"),
    ("let x__y = 2 in x__y", True, "2"),
    ("let _a = 1 in _a", True, "1"),
]
failed = 0
for expr, ok, want in CHECKS:
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "lunna.py"), "eval", expr], capture_output=True, text=True, timeout=60)
    out = (r.stdout + r.stderr).strip()
    good = (want in out) and ((r.returncode == 0) == ok)
    failed += not good
    print(("ok  " if good else "FAIL") + f" {expr!r} -> {out.splitlines()[-1][:100] if out else ''}")
print(f"names: {len(CHECKS) - failed} of {len(CHECKS)} hold")
sys.exit(1 if failed else 0)
