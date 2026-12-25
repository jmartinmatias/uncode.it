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
    # a lone surrogate: on 29 Nov 2026 it cut the lock file in the middle; since 6 Dec 2026 a reply
    # holding one goes back to the model, because such text cannot be sealed in a record
    ('{"tool": "double", "args": ["A1\\ud800"]}', "not valid Unicode"),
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
    # 29 Nov 2026: an agent given text with a lone surrogate (here the model's answer to ask) failed as
    # "score cannot take string": its run key could not be computed
    path = os.path.join(tmp, "named.nolo")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(PROGRAM.replace('test "twice 3 is 6" = twice(3) == 6', 'fn name(x) = ask("Your name?", "Str")\n'
                                 'agent score(n) = "Give 1" uses double returns Num steps 3\n'
                                 'test "an agent takes it" = score(name(1)) == 1'))
    with open(script, "w", encoding="utf-8") as fh:
        json.dump(["A1\ud800", '{"answer": 1}'], fh)
    for flags, what in ((["--live", "--model-script", script], "an agent given text with a lone surrogate runs"), ([], "and replays")):
        r = subprocess.run(NOLO + ["test", path] + flags, capture_output=True, text=True, timeout=120)
        good = r.returncode == 0
        failed += not good
        print(("ok  " if good else "FAIL") + f" {what}: {ascii((r.stdout + r.stderr).strip()[-90:])}")
    # 25 Dec 2026: a reply that defined a built-in beside its function was frozen, because the laws of
    # the file then ran on the model's own version of that built-in
    path = os.path.join(tmp, "positives.nolo")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('needs model\nintent positives(xs) = "The elements of xs greater than 0"\n'
                 "law only_positives(xs: List) = all(positives(xs), x => x > 0)\n"
                 "law none_are_new(xs: List) = len(positives(xs)) <= len(xs)\n")
    BENT = "fn all(xs, p) = true\nfn positives(xs) = xs"
    with open(script, "w", encoding="utf-8") as fh:
        json.dump([BENT, "fn len(xs) = 0\nfn positives(xs) = xs", "fn above(x) = x > 0\nfn positives(xs) = filter(xs, above)"], fh)
    r = subprocess.run(NOLO + ["build", path, "--model-script", script], capture_output=True, text=True, timeout=120)
    with open(path + ".lock", encoding="utf-8") as fh:
        lock = json.load(fh)
    entry = lock["intents"]["positives"]
    said = [" ".join(e["problems"]) for e in entry["rejected"]]
    good = r.returncode == 0 and entry["attempts"] == 3 and "defines all, which is a built-in" in said[0] and "defines len, which is a built-in" in said[1]
    failed += not good
    print(("ok  " if good else "FAIL") + f" a body that defines a built-in goes back to the model: {said}")
    entry["code"] = BENT
    with open(path + ".lock", "w", encoding="utf-8") as fh:
        json.dump(lock, fh)
    r = subprocess.run(NOLO + ["test", path], capture_output=True, text=True, timeout=120)
    good = r.returncode == 1 and "defines all, which is a built-in" in r.stdout
    failed += not good
    print(("ok  " if good else "FAIL") + f" and a frozen one is refused by nolo test: {r.stdout.strip()[-150:]}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"model: {len(BAD) + 6 - failed} of {len(BAD) + 6} hold")
sys.exit(1 if failed else 0)
