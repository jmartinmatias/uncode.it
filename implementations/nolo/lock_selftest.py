#!/usr/bin/env python3
"""A lock file in a shape nolo did not write is refused with the place that is wrong, never a
Python crash (added 29 Nov 2026). A lock file can be edited by hand, by a model or by a merge;
before, 51 of 720 damaged copies of the examples crashed build, test, audit or pending.
Run: python3 implementations/nolo/lock_selftest.py (exit 0 when every check holds)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOLO = [sys.executable, "-B", os.path.join(HERE, "nolo.py")]


def first(d):
    return next(iter(d.values()))


# (example, command, what to do to its lock, words the error must contain)
CASES = [
    ("median", "test", lambda lk: ("replace", 7), "the lock file must be an object"),
    ("median", "test", lambda lk: lk.update(intents=[]), "intents must be an object"),
    ("median", "test", lambda lk: lk["intents"].update(median=None), "intents.median must be an object"),
    ("median", "test", lambda lk: first(lk["intents"]).pop("hash"), "hash must be present"),
    ("median", "test", lambda lk: first(lk["intents"]).update(code=1.5), "code must be a text"),
    ("refunds", "test", lambda lk: first(lk["agents"]).update(replies=[1]), "replies must be a list of texts"),
    ("refunds", "audit", lambda lk: first(lk["agents"]).pop("inputs"), "inputs must be present"),
    ("refunds", "pending", lambda lk: lk["agents"].update(x="text"), "agents.x must be an object"),
    ("refunds", "test", lambda lk: first(lk["agents"])["gate"].__setitem__(0, {"entry": {"who": 1}}), "who must be a text"),
]
failed = 0
tmp = tempfile.mkdtemp()
try:
    for name, cmd, damage, want in CASES:
        work = os.path.join(tmp, "examples")
        shutil.rmtree(work, ignore_errors=True)
        shutil.copytree(os.path.join(HERE, "examples"), work)
        path = os.path.join(work, name + ".nolo")
        with open(path + ".lock", encoding="utf-8") as fh:
            lock = json.load(fh)
        out = damage(lock)
        with open(path + ".lock", "w", encoding="utf-8") as fh:
            json.dump(out[1] if isinstance(out, tuple) else lock, fh)
        r = subprocess.run(NOLO + [cmd, path], capture_output=True, text=True, timeout=120)
        text = (r.stdout + r.stderr).strip()
        good = r.returncode == 1 and "Traceback" not in text and want in text
        failed += not good
        print(("ok  " if good else "FAIL") + f" {name} {cmd}: {text.splitlines()[-1][-110:] if text else ''}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"lock: {len(CASES) - failed} of {len(CASES)} hold")
sys.exit(1 if failed else 0)
