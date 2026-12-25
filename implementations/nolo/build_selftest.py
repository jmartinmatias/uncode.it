#!/usr/bin/env python3
"""Self-test of `nolo build` with a scripted model (added 25 Dec 2026). A file with two intents can
be built: an example, a test or a law that needs the second waits until the second has a body. Until
then the first was refused with "unknown name" for every reply, whatever the model wrote.
Run: python3 implementations/nolo/build_selftest.py (exit 0 when every check holds)."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOLO = [sys.executable, "-B", os.path.join(HERE, "nolo.py")]
checks = []


def check(name, ok, detail=""):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n     " + str(detail).strip()[:700]))


def build(folder, text, replies):
    path, script = os.path.join(folder, "p.nolo"), os.path.join(folder, "replies.json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    with open(script, "w", encoding="utf-8") as fh:
        json.dump(replies, fh)
    out = [subprocess.run(NOLO + a, capture_output=True, text=True, timeout=120)
           for a in (["build", path, "--model-script", script], ["test", path])]
    lock = {}
    if os.path.exists(path + ".lock"):
        with open(path + ".lock", encoding="utf-8") as fh:
            lock = json.load(fh)["intents"]
    return [(r.returncode, r.stdout + r.stderr) for r in out] + [lock]


TWO = """needs model
intent double(x) = "Twice x"
intent triple(x) = "Three times x"
example double(2) == 4
example triple(2) == 6
fn both(x) = double(x) + triple(x)
law five_times(x: Int) = both(x) == 5 * x
law doubled(x: Int) = double(x) == x + x
"""
with tempfile.TemporaryDirectory() as tmp:
    (c1, o1), (c2, o2), lock = build(tmp, TWO, ["fn double(x) = x * 2", "fn triple(x) = x * 3"])
    check("a file with two intents is built, one reply each", c1 == 0 and "2 model call(s)" in o1, o1)
    check("and all its examples and laws then hold", c2 == 0 and "2 tests, 2 laws" in o2, o2)

with tempfile.TemporaryDirectory() as tmp:
    (c1, o1), _, lock = build(tmp, TWO, ["fn double(x) = x + 2", "fn double(x) = x * 2", "fn triple(x) = 6", "fn triple(x) = x * 3"])
    said = [p for e in lock.values() for r in e.get("rejected", []) for p in r["problems"]]
    check("a wrong first body is still refused by the law that names it alone", c1 == 0 and any("'doubled'" in p for p in said), (o1, said))
    check("a wrong second body is refused by the law that reaches both", any("'five_times'" in p for p in said), said)

print(f"build: {sum(checks)} of {len(checks)} hold")
sys.exit(0 if all(checks) else 1)
