#!/usr/bin/env python3
"""Code that ends where more is needed is a lunna error, not a crash (added 29 Nov 2026). A program
cut off after "{" or "(" ran the parser past its last token and raised an IndexError. Found by
fuzzing the parser with cut-off and mutated copies of the shipped examples.
Run: python3 parse_selftest.py (exit 0 when every check holds)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = ["{", "fold([1], {", "f(", "let x = ", "[1, 2", "if true then", "{ x ->"]
failed = 0
for expr in CHECKS:
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "lunna.py"), "eval", expr], capture_output=True, text=True, timeout=60)
    out = (r.stdout + r.stderr).strip()
    good = r.returncode != 0 and out.startswith("error:") and "Traceback" not in out
    failed += not good
    print(("ok  " if good else "FAIL") + f" {expr!r} -> {out.splitlines()[-1][:100] if out else ''}")
print(f"parse: {len(CHECKS) - failed} of {len(CHECKS)} hold")
sys.exit(1 if failed else 0)
