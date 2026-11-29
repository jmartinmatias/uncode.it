#!/usr/bin/env python3
"""A model reply in a shape nolo cannot use goes back to the model as a mistake, and the run goes on
(added 29 Nov 2026). Before, {"tool": "x", "args": true} raised a Python error inside the agent
(reported as "<caller> cannot take ..."), and a reply or an effect result nested thousands deep ran
Python past its recursion limit; either way the whole test failed on one bad reply. Found by
running the examples live against random model replies.
Run: python3 implementations/nolo/model_selftest.py (exit 0 when every check holds)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOLO = [sys.executable, "-B", os.path.join(HERE, "nolo.py")]
PROGRAM = """needs model
budget 10

fn double(x) = x * 2
tool double = "Twice a number"
agent twice(n) = "Give twice n, using the tool double" uses double returns Num steps 8

test "twice 3 is 6" = twice(3) == 6
"""
DEEP = "[" * 5000 + "]" * 5000
BAD = [
    ('{"tool": "double", "args": true}', "give its arguments as a list"),
    ('{"tool": ["double"], "args": [3]}', "must name a tool"),
    ('{"answer": ' + DEEP + '}', "at most 100 levels"),
    ('{"tool": "double", "args": ' + DEEP + '}', "at most 100 levels"),
    # a lone surrogate (29 Nov 2026): the lock file was opened for writing first and then could not be
    # written, so it was left cut in the middle
    ('{"tool": "double", "args": ["A1\\ud800"]}', "failed"),
]
GOOD = ['{"tool": "double", "args": [3]}', '{"answer": 6}']
tmp = tempfile.mkdtemp()
failed = 0
try:
    path = os.path.join(tmp, "twice.nolo")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(PROGRAM)
    script = os.path.join(tmp, "script.json")
    with open(script, "w", encoding="utf-8") as fh:
        json.dump([b for b, _ in BAD] + GOOD, fh)
    r = subprocess.run(NOLO + ["test", path, "--live", "--model-script", script], capture_output=True, text=True, timeout=120)
    out = (r.stdout + r.stderr).strip()
    good = r.returncode == 0 and "Traceback" not in out
    failed += not good
    print(("ok  " if good else "FAIL") + f" the run goes on after {len(BAD)} unusable replies: {out.splitlines()[0][-80:] if out else ''}")
    log = []
    if os.path.exists(path + ".lock"):  # the old code wrote no lock: the one bad reply ended the run
        try:
            with open(path + ".lock", encoding="utf-8") as fh:
                log = next(iter(json.load(fh).get("agents", {}).values()), {}).get("log", [])
        except ValueError:  # the old code left the lock file cut in the middle
            log = []
    log += [""] * (len(BAD) - len(log))
    for (reply, want), said in zip(BAD, log):
        good = want in said
        failed += not good
        print(("ok  " if good else "FAIL") + f" {reply[:40]!r} -> {ascii(said[:90])}")
    r = subprocess.run(NOLO + ["test", path], capture_output=True, text=True, timeout=120)
    good = r.returncode == 0
    failed += not good
    print(("ok  " if good else "FAIL") + " the recorded run replays without the model")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"model: {len(BAD) + 2 - failed} of {len(BAD) + 2} hold")
sys.exit(1 if failed else 0)
