#!/usr/bin/env python3
"""The independent checkers must all accept a good log and all refuse a bad one.

Takes the shared sample log, makes forged copies the way a tamperer would, and runs
verify/verify.sh on each. A forgery that even one checker accepts is a failure.
"""
import copy
import importlib.util
import json
import os
import re
import shutil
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


# ---- a log in several files (7 Dec 2026) ----
# verify.sh wants every checker to agree, and not every checker reads a log in several files yet.
# So these cases call the checkers that do, one by one, beside the Python one: each must accept
# the good log with the same records, files and last stamp, and refuse each forgery with the
# reason the Python checker gives. To add a checker, add its command here.
ROLLED_CHECKERS = {
    "typescript": (["npx", "tsx", os.path.join(ROOT, "verify", "verify.ts")], ROOT, lambda: shutil.which("npx") and os.path.isdir(os.path.join(ROOT, "node_modules"))),
}


def rolled_cases():
    keeper = brick(4, "keeper")
    rules = {"notes": {"approval": False}, "wires": RULES["wires"]}

    def make(tmp):
        log = os.path.join(tmp, "log.json")
        keeper.init(log, limit=4)
        keeper.request(log, rules, "agent:a", "wire 100", "wires", {"amount": 100}, at="2026-12-07T10:00:00Z")
        for n in range(1, 5):
            rid = keeper.request(log, rules, "agent:a", "note %d" % n, "notes", {"n": n}, at="2026-12-07T10:00:0%dZ" % n)
            keeper.act(log, rules, rid, lambda q: q["data"]["n"], at="2026-12-07T10:00:0%dZ" % n)
        with open(os.path.join(tmp, "rules.json"), "w") as fh:
            json.dump(rules, fh)
        return log

    def forged(log, change):
        with open(log) as fh:
            stored = json.load(fh)
        entries = [link["entry"] for link in stored["rolled"]]
        change(entries[0]["detail"])
        links = chain.build(entries)
        with open(log, "w") as fh:
            json.dump({"rolled": list(links), "head": chain.head(links)}, fh)

    def old_file_changed(log):
        with open(log + ".1") as fh:
            stored = json.load(fh)
        stored["log"][0]["entry"]["detail"]["data"]["amount"] = 9
        with open(log + ".1", "w") as fh:
            json.dump(stored, fh)

    def count_respelled(log):
        with open(log) as fh:
            text = fh.read()
        with open(log, "w") as fh:
            fh.write(re.sub(r'"records": ([0-9]+)', r'"records": \1.0', text, count=1))

    cases = [
        ("a log in several files is accepted", lambda log: None, True),
        ("the count of a carry record written 8.0, which seals as 8", count_respelled, False),
        ("a finished request claimed in a carry record, seals recomputed", lambda log: forged(log, lambda d: d["finished"]["notes"]["done"].append("f" * 64)), False),
        ("an open request dropped from a carry record, seals recomputed", lambda log: forged(log, lambda d: d["open"].clear()), False),
        ("the amount of an open request changed in a carry record, seals recomputed", lambda log: forged(log, lambda d: d["open"][0]["data"].update(amount=9)), False),
        ("an older file removed", lambda log: os.remove(log + ".2"), False),
        ("an amount changed in an older file", old_file_changed, False),
    ]
    for lang, (cmd, cwd, there) in ROLLED_CHECKERS.items():
        if not there():
            print(f"skip several files, {lang}: it cannot run here")
            continue
        for name, change, expect_ok in cases:
            with tempfile.TemporaryDirectory() as tmp:
                log = make(tmp)
                change(log)
                got = []
                for one in ([sys.executable, os.path.join(ROOT, "verify", "verify.py")], cmd):
                    r = subprocess.run(one + [log, os.path.join(tmp, "rules.json")], cwd=cwd, capture_output=True, text=True)
                    lines = [l for l in r.stdout.splitlines() if l.startswith("{")]
                    got.append(json.loads(lines[-1]) if lines else {"ok": None, "reason": r.stderr.strip()[-120:]})
            py, other = got
            agree = all(py.get(key) == other.get(key) for key in ("ok", "reason", "records", "head", "files", "at"))
            good = agree and py["ok"] is expect_ok and (not expect_ok or py.get("files", 0) >= 3)
            results.append(good)
            print(("ok   " if good else "FAIL ") + f"several files: {name}  [python, {lang}]" + ("" if good else f"\n     python: {py}\n     {lang}: {other}"))


rolled_cases()

print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
