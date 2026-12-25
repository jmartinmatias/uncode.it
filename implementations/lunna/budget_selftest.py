#!/usr/bin/env python3
"""The step budget stops a run wherever its time goes (added 25 Dec 2026). The work inside ==, <, show,
hash and the other built-ins was free, so a few hundred steps could run for ever: a list that holds
one part twice, forty times over, is built in 200 steps and has 2^40 ends to compare, show or hash.
Every program here must end with the budget error, or with its answer, within the time limit.
Run: python3 budget_selftest.py (exit 0 when every check holds)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TWICE = "fold(range(60), [1], (x, _) => [x, x])"
CHECKS = [
    (f"{TWICE} == {TWICE}", "step budget exceeded"),
    (f"{TWICE} < {TWICE}", "step budget exceeded"),
    (f"show({TWICE})", "step budget exceeded"),
    (f"hash({TWICE})", "step budget exceeded"),
    (f"{TWICE} + 1", "step budget exceeded"),
    (f"has({{a: 1}}, {TWICE})", "step budget exceeded"),
    (f"get({{a: 1}}, {TWICE}, 0)", "step budget exceeded"),
    (f"has([{TWICE}], {TWICE})", "step budget exceeded"),
    ("let xs = range(100000) in fold(range(100000), 0, (a, _) => get(xs, -1, 0))", "step budget exceeded"),
    ("let a = fold(range(19), 3, (x, _) => x * x) in let b = fold(range(18), 3, (x, _) => x * x) in fold(range(9000), 0, (n, _) => (a + n) % b)", "step budget exceeded"),
    (TWICE, "a list too large to show"),
    ("let xs = range(100000) in fold(range(100000), 0, (a, _) => len(map(xs, show)))", "step budget exceeded"),
    ("let xs = range(100000) in fold(range(100000), 0, (a, _) => a + (if has(xs, -1) then 1 else 0))", "step budget exceeded"),
    ("let s = fold(range(23), \"a\", (a, _) => a + a) in fold(range(100000), 0, (a, _) => len(codepoints(s)))", "step budget exceeded"),
    ("fold(range(2000), true, (a, x) => a && range(200) == range(200))", "true"),
]
failed = 0
for expr, want in CHECKS:
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "lunna.py"), "eval", expr], capture_output=True, text=True, timeout=60)
        out = (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        out = "still running after 60 s"
    good = want in out and "Traceback" not in out
    failed += not good
    print(("ok  " if good else "FAIL") + f" {expr[:70]!r} -> {out.splitlines()[-1][:100] if out else ''}")
print(f"budget: {len(CHECKS) - failed} of {len(CHECKS)} hold")
sys.exit(1 if failed else 0)
