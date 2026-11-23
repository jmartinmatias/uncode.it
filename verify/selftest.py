#!/usr/bin/env python3
"""The independent checkers must all accept a good log and all refuse a bad one.

Takes the shared sample log, makes forged copies the way a tamperer would, and runs
verify/verify.sh on each. A forgery that even one checker accepts is a failure.
"""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "specs", "level-4", "keeper")


def brick(level, name):
    path = os.path.join(ROOT, "implementations", "python", f"level-{level}", name, "__init__.py")
    spec = importlib.util.spec_from_file_location(f"uncode_selftest_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


chain = brick(1, "chain")
with open(os.path.join(FIX, "fixture-log.json")) as fh:
    GOOD = json.load(fh)
with open(os.path.join(FIX, "fixture-rules.json")) as fh:
    RULES = json.load(fh)
ENTRIES = [link["entry"] for link in GOOD["log"]]


def resealed(entries):
    """A tamperer who can recompute every seal: the chain is consistent again, only the rules can object."""
    log = chain.build(entries)
    return {"log": log, "head": chain.head(log)}


def edited(entries, i, change):
    out = copy.deepcopy(entries)
    change(out[i])
    return out


def flip(text):
    return ("0" if text[0] != "0" else "1") + text[1:]


results = []


def run(name, stored, rules, expect_ok, head=None):
    with tempfile.TemporaryDirectory() as tmp:
        log_path, rules_path = os.path.join(tmp, "log.json"), os.path.join(tmp, "rules.json")
        with open(log_path, "w") as fh:
            json.dump(stored, fh)
        with open(rules_path, "w") as fh:
            json.dump(rules, fh)
        cmd = [os.path.join(ROOT, "verify", "verify.sh"), log_path, rules_path] + (["--head", head] if head else [])
        r = subprocess.run(cmd, capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if l.startswith("{")]
    verdicts = [json.loads(l) for l in lines]
    ran = len(verdicts)
    if expect_ok:
        good = r.returncode == 0 and ran >= 2 and all(v["ok"] for v in verdicts)
    else:
        # every checker that ran must refuse on its own, except where only the expected head can tell
        good = r.returncode != 0 and ran >= 2 and (head is not None or not any(v["ok"] for v in verdicts))
    results.append(good)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[:120]
    print(("ok   " if good else "FAIL ") + name + f"  [{ran} checkers]" + ("" if good else "\n     " + last))


run("the sample log is accepted by every checker", GOOD, RULES, True)
run("and again with its head pinned", GOOD, RULES, True, head=GOOD["head"])

bad = copy.deepcopy(GOOD)
bad["log"][3]["entry"]["detail"]["data"]["amount"] = 9
run("an amount changed in place, seals untouched", bad, RULES, False)

run("an amount changed and every seal recomputed", resealed(edited(ENTRIES, 3, lambda e: e["detail"]["data"].update(amount=9))), RULES, False)
run("the approval's signature altered, seals recomputed", resealed(edited(ENTRIES, 4, lambda e: e["detail"].update(sig=flip(e["detail"]["sig"])))), RULES, False)
run("the approval signed off as someone else, seals recomputed", resealed(edited(ENTRIES, 4, lambda e: e.update(who="person:bob"))), RULES, False)
run("the approval moved before its request, seals recomputed", resealed([ENTRIES[4]] + ENTRIES[:4]), RULES, False)
run("a start recorded twice, seals recomputed", resealed(ENTRIES[:2] + [ENTRIES[1]] + ENTRIES[2:]), RULES, False)
run("time made to run backwards, seals recomputed", resealed(edited(ENTRIES, 2, lambda e: e.update(when="2026-11-22T09:00:00Z"))), RULES, False)

other_key = copy.deepcopy(RULES)
other_key["wires"]["keys"]["person:ana"] = flip(other_key["wires"]["keys"]["person:ana"])
run("the same log against a different public key", GOOD, other_key, False)

stricter = copy.deepcopy(RULES)
stricter["notes"] = {"approval": True, "approvers": ["person:ana"], "keys": RULES["wires"]["keys"]}
run("the same log against a rule that wanted approval", GOOD, stricter, False)

cut = resealed(ENTRIES[:4])
run("the newest record cut off and resealed: accepted without a pinned head (the known limit)", cut, RULES, True)
run("the same cut log with the head pinned: refused", cut, RULES, False, head=GOOD["head"])

print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
