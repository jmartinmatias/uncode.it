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


# ---- signed requests (13 Dec 2026; specs/level-3/gate/SPEC.md) ----
# Under a rule that lists `askers`, every checker must refuse a request that its asker did not
# sign for that place in that log, and an approval under the asker's own key.
def signed_requests():
    keeper = brick(4, "keeper")
    sign = keeper.gate._signature
    sa, sb = "11" * 32, "22" * 32  # test keys, used nowhere else
    pa, pb = sign.public_key(sa), sign.public_key(sb)
    rules = {"money": {"approval": True, "approvers": ["person:ana", "person:bo"],
                       "keys": {"person:ana": pb, "person:bo": pa}, "askers": {"agent:a": pa}},
             "free": {"approval": False}}
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "log.json")
        keeper.init(path)
        keeper.request(path, rules, "agent:z", "look", "free")
        rid = keeper.request(path, rules, "agent:a", "pay", "money", {"n": 1}, secret=sa)
        keeper.answer(path, rules, "approve", rid, "person:ana", secret=sb)
        keeper.act(path, rules, rid, lambda q: "paid")
        with open(path) as fh:
            good = json.load(fh)
    entries = [link["entry"] for link in good["log"]]
    at = next(i for i, e in enumerate(entries) if e.get("detail", {}).get("sig") and e["who"] == "agent:a")
    run("signed requests: a log asked, approved and done under keys is accepted", good, rules, True, head=good["head"])
    run("signed requests: the request's signature removed, seals recomputed", resealed(edited(entries, at, lambda e: e["detail"].pop("sig"))), rules, False)
    run("signed requests: the request's signature altered, seals recomputed", resealed(edited(entries, at, lambda e: e["detail"].update(sig=flip(e["detail"]["sig"])))), rules, False)
    run("signed requests: the amount changed under the signature, seals recomputed", resealed(edited(entries, at, lambda e: e["detail"]["data"].update(n=9))), rules, False)
    run("signed requests: the request filed under another name, seals recomputed", resealed(edited(entries, at, lambda e: e.update(who="agent:x"))), rules, False)
    run("signed requests: the signed request copied to another place in the log, seals recomputed", resealed(entries + [entries[at]]), rules, False)
    run("signed requests: the signed request moved to the start of the log, seals recomputed", resealed([entries[at]] + entries[:at]), rules, False)
    unlisted = copy.deepcopy(rules)
    unlisted["money"]["askers"] = {"agent:b": pa}
    run("signed requests: the same log against rules that do not list the asker", good, unlisted, False)
    other = copy.deepcopy(rules)
    other["money"]["askers"]["agent:a"] = pb
    run("signed requests: the same log against rules where the asker holds the approver's key", good, other, False)
    malformed = copy.deepcopy(rules)
    malformed["money"]["askers"] = ["agent:a"]
    run("signed requests: the same log against rules whose askers are a list", good, malformed, False)


signed_requests()


# ---- a request names its rule (24 Dec 2026; specs/level-3/gate/SPEC.md) ----
# Under a stamped rule every checker must refuse a log handed over with a changed rule, and a
# stamp written in afterwards where the asker signed the old one.
def stamped_rules():
    keeper = brick(4, "keeper")
    gate = keeper.gate
    sign = gate._signature
    sa, sb = "11" * 32, "22" * 32  # test keys, used nowhere else
    pa, pb = sign.public_key(sa), sign.public_key(sb)
    rules = {"money": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": pb}, "askers": {"agent:a": pa}, "stamped": True},
             "notes": {"approval": False, "stamped": True}, "free": {"approval": False}}
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "log.json")
        keeper.init(path)
        keeper.request(path, rules, "agent:z", "look", "free")
        keeper.request(path, rules, "agent:z", "note", "notes")
        rid = keeper.request(path, rules, "agent:a", "pay", "money", {"n": 1}, secret=sa)
        keeper.answer(path, rules, "approve", rid, "person:ana", secret=sb)
        keeper.act(path, rules, rid, lambda q: "paid")
        with open(path) as fh:
            good = json.load(fh)
    entries = [link["entry"] for link in good["log"]]
    note = next(i for i, e in enumerate(entries) if e["rule"] == "notes")
    pay = next(i for i, e in enumerate(entries) if e["rule"] == "money" and e["detail"]["kind"] == "request")

    def changed(change):
        out = copy.deepcopy(rules)
        change(out)
        return out

    run("stamped rules: a log asked under stamped rules is accepted", good, rules, True, head=good["head"])
    run("stamped rules: another rule changed, and a rule added: still accepted", good, changed(lambda r: (r["free"].update(approval=True), r.update(new={"approval": False}))), True)
    eve = changed(lambda r: (r["money"]["approvers"].append("person:eve"), r["money"]["keys"].update({"person:eve": pa})))
    run("stamped rules: the same log against rules with an approver added", good, eve, False)
    run("stamped rules: the same log against rules that ask for one approval less", good, changed(lambda r: r["money"].update(approval=False)), False)
    run("stamped rules: the same log against rules that no longer ask for a stamp", good, changed(lambda r: r["notes"].pop("stamped")), False)
    run("stamped rules: the same log against a rule that now wants approval", good, changed(lambda r: r["notes"].update(approval=True)), False)
    run("stamped rules: a stamp removed, seals recomputed", resealed(edited(entries, note, lambda e: e["detail"].pop("stamp"))), rules, False)
    run("stamped rules: a stamp altered, seals recomputed", resealed(edited(entries, note, lambda e: e["detail"].update(stamp=flip(e["detail"]["stamp"])))), rules, False)
    run("stamped rules: the signed request restamped for the changed rules, seals recomputed",
        resealed(edited(entries, pay, lambda e: e["detail"].update(stamp=gate.rule_stamp(eve["money"])))), eve, False)
    # the known limit: an unsigned request can be restamped by whoever holds the log, and only a pinned head tells
    wants = changed(lambda r: r["notes"].update(checkers=["person:ana"]))
    restamped = resealed(edited(entries[:note + 1], note, lambda e: e["detail"].update(stamp=gate.rule_stamp(wants["notes"]))))
    run("stamped rules: an unsigned request restamped and resealed: accepted without a pinned head (the known limit)", restamped, wants, True)
    run("stamped rules: the same with the head pinned: refused", restamped, wants, False, head=good["head"])


stamped_rules()

# ---- a log in several files, by the Go checker (7 Dec 2026; verify/README.md) ----
# The Python keeper rolls a log over into three files; the Go checker must give the verdict of
# the Python checker on it, to the word, and refuse each forgery with the same reason.
def go_rolled():
    import shutil
    if not shutil.which("go"):
        return
    keeper = brick(4, "keeper")
    rules = {"notes": {"approval": False}, "wires": RULES["wires"]}

    def verdict(cmd, cwd, log, rules_path):
        r = subprocess.run(cmd + [log, rules_path], cwd=cwd, capture_output=True, text=True)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        out.pop("checker")
        return r.returncode, out

    def both(name, log, rules_path, expect_ok, why=None):
        py = verdict([sys.executable, os.path.join(ROOT, "verify", "verify.py")], ROOT, log, rules_path)
        go = verdict(["go", "run", "."], os.path.join(ROOT, "verify", "go"), log, rules_path)
        good = go == py and go[1]["ok"] is expect_ok and go[0] == (0 if expect_ok else 1) and (why or "") in go[1]["reason"]
        results.append(good)
        print(("ok   " if good else "FAIL ") + name + "  [go, as python]" + ("" if good else "\n     go: %s\n     python: %s" % (go, py)))

    def forged(log, change):
        with open(log) as fh:
            stored = json.load(fh)
        entries = [link["entry"] for link in stored["rolled"]]
        change(entries[0]["detail"])
        links = chain.build(entries)
        with open(log, "w") as fh:
            json.dump({"rolled": list(links), "head": chain.head(links)}, fh)

    forgeries = [
        ("a finished request the file before does not show", lambda d: d["finished"]["notes"]["done"].append("f" * 64), "claims a finished request"),
        ("a finished request left out", lambda d: d["finished"]["notes"]["done"].pop(0), "leaves out a finished request"),
        ("the waiting wire called done", lambda d: d["finished"].update(wires={"done": [d["open"].pop(0)["id"]]}), "claims a finished request"),
        ("the waiting wire made allowed", lambda d: d["open"][0].update(status="allowed"), "alters an open request"),
        ("the amount of the waiting wire changed", lambda d: d["open"][0]["data"].update(amount=9), "alters an open request"),
        ("a slip claimed as taken", lambda d: d["slips"].append("a" * 64), "does not hold the slips"),
        ("the count of records changed", lambda d: d.update(records=d["records"] + 1), "does not count the records"),
        ("another stamp named for the file before", lambda d: d.update({"from": "c" * 64}), "does not end at the stamp"),
        # the number of the file before made 1: the machine's last step is then said to be in a file after
        # the one the record goes on from, which no carry record holds; with that put right too, the link fails
        ("the second file skipped", lambda d: d.update(file=1), "does not hold a log"),
        ("the second file skipped, and the machine's file with it", lambda d: (d.update(file=1), d["machines"]["agent:a"]["run"].update(file=1)), "does not end at the stamp"),
        # the keys and the machines of the carry record (7 Dec 2026)
        ("a call of a key moved to another file", lambda d: d["keys"]["agent:a"]["k"][0].__setitem__(1, 2), "names another file than the one a request ended in"),
        ("a key dropped", lambda d: d["keys"].clear(), "leaves out a request asked with a key"),
        ("a call added under a key", lambda d: d["keys"]["agent:a"]["k"].append(["f" * 64, 2]), "names under a key a request the files before it do not show"),
        ("the steps of a machine counted wrongly", lambda d: d["machines"]["agent:a"]["run"].update(steps=2), "does not count the steps of a machine rightly"),
        ("another request named as the last step of a machine", lambda d: d["machines"]["agent:a"]["run"].update(last=d["keys"]["agent:a"]["k"][0][0]), "names a last step of a machine that is not its last"),
        ("the last step of a machine put in another file", lambda d: d["machines"]["agent:a"]["run"].update(file=1), "names another file than the one the last step of a machine is in"),
        ("a machine dropped", lambda d: d["machines"].clear(), "leaves out a machine of the files before it"),
        ("the carry record in its first form, without keys and machines", lambda d: (d.pop("keys"), d.pop("machines")), "carry record of the first form"),
    ]
    for at in range(-1, len(forgeries) + 2):
        with tempfile.TemporaryDirectory() as tmp:
            log, rules_path = os.path.join(tmp, "log.json"), os.path.join(tmp, "rules.json")
            with open(rules_path, "w") as fh:
                json.dump(rules, fh)
            keeper.init(log, limit=4)
            keeper.request(log, rules, "agent:a", "wire 100", "wires", {"amount": 100}, at="2026-12-07T10:00:00Z")
            # two finished requests, each in a file of its own: a tool call asked with a key, and a step of a machine
            asked = [{"tool": "t", "args": 0, "key": "k"}, {"machine": "run", "event": "GO", "payload": None, "key": None}]
            for n in range(2):
                rid = keeper.request(log, rules, "agent:a", "note %d" % n, "notes", asked[n], at="2026-12-07T10:00:0%dZ" % n)
                keeper.act(log, rules, rid, lambda q: {"state": "gone", "context": {}}, at="2026-12-07T10:00:0%dZ" % n)
            # the newest file: the carry record and one request that refers to nothing, so that a
            # forger can rewrite the carry record and seal the file again
            keeper.request(log, rules, "agent:a", "last", "notes", at="2026-12-07T10:00:09Z")
            if at < 0:
                both("a log in three files is accepted, with its records and files counted", log, rules_path, True)
            elif at < len(forgeries):
                forged(log, forgeries[at][1])
                both("a carry record forged and sealed again: " + forgeries[at][0], log, rules_path, False, forgeries[at][2])
            elif at == len(forgeries):
                os.remove(log + ".1")
                both("an older file is missing", log, rules_path, False, "is missing")
            else:
                with open(log + ".2") as fh:
                    stored = json.load(fh)
                stored["rolled"][1]["entry"]["what"] = "wire 999"
                with open(log + ".2", "w") as fh:
                    json.dump(stored, fh)
                both("a record changed inside an older file, seals untouched", log, rules_path, False, "broken link")


go_rolled()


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

    held = {"approval": True, "approvers": ["person:ana"], "stamped": True}

    def make(tmp, stamped=False):
        log = os.path.join(tmp, "log.json")
        keeper.init(log, limit=4)
        if stamped:  # a waiting request under a stamped rule, carried from file to file with its stamp
            rules["held"] = held
            keeper.request(log, rules, "agent:a", "hold 5", "held", {"amount": 5}, at="2026-12-07T10:00:00Z")
        else:
            rules.pop("held", None)
        keeper.request(log, rules, "agent:a", "wire 100", "wires", {"amount": 100}, at="2026-12-07T10:00:00Z")
        # three finished requests, each in a file of its own: tool calls asked with a key (1 and 3) and
        # a step of a machine (2). The newest file holds the carry record, which names the three, and
        # one request that refers to nothing, so that a forger can rewrite the carry record and seal
        # the file again. (7 Dec 2026: before, the newest file held a finished request, and every
        # forgery here was refused because sealing again changed the id that request went by, with
        # "no such request", not for what was forged. The words are now asked for.)
        for n in range(1, 4):
            asked = {"tool": "t", "args": n, "key": "k"} if n % 2 else {"machine": "run", "event": "GO", "payload": None, "key": None}
            rid = keeper.request(log, rules, "agent:a", "note %d" % n, "notes", asked, at="2026-12-07T10:00:0%dZ" % n)
            keeper.act(log, rules, rid, lambda q: {"state": "gone", "context": {}}, at="2026-12-07T10:00:0%dZ" % n)
        keeper.request(log, rules, "agent:a", "last", "notes", at="2026-12-07T10:00:09Z")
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

    def respelled(pattern, to):
        def change(log):
            with open(log) as fh:
                text = fh.read()
            fresh, n = re.subn(pattern, to, text, count=1)
            assert n == 1, pattern
            with open(log, "w") as fh:
                fh.write(fresh)
        return change

    def steps_made_two(d):  # a second machine of the same asker, so that the first is not the only one judged
        d["machines"]["agent:a"]["run"].update(steps=2)

    cases = [
        ("a log in several files is accepted", lambda log: None, True),
        ("the count of a carry record written 8.0, which seals as 8", count_respelled, False, "does not hold a log"),
        ("a finished request claimed in a carry record, seals recomputed", lambda log: forged(log, lambda d: d["finished"]["notes"]["done"].append("f" * 64)), False, "claims a finished request"),
        ("an open request dropped from a carry record, seals recomputed", lambda log: forged(log, lambda d: d["open"].clear()), False, "drops an open request"),
        ("the amount of an open request changed in a carry record, seals recomputed", lambda log: forged(log, lambda d: d["open"][0]["data"].update(amount=9)), False, "alters an open request"),
        ("an older file removed", lambda log: os.remove(log + ".2"), False, "is missing"),
        ("an amount changed in an older file", old_file_changed, False, "broken link"),
        # the keys and the machines of the carry record (7 Dec 2026)
        ("a call of a key moved to another file", lambda log: forged(log, lambda d: d["keys"]["agent:a"]["k"][0].__setitem__(1, 2)), False, "names another file than the one a request ended in"),
        ("a key dropped", lambda log: forged(log, lambda d: d["keys"].clear()), False, "leaves out a request asked with a key"),
        ("a call added under a key", lambda log: forged(log, lambda d: d["keys"]["agent:a"]["k"].append(["f" * 64, 3])), False, "names under a key a request the files before it do not show"),
        ("the calls of a key in another order", lambda log: forged(log, lambda d: d["keys"]["agent:a"]["k"].append(d["keys"]["agent:a"]["k"].pop(0)[:1] + [3])), False, "names another file than the one a request ended in"),
        ("the calls of a key under another asker", lambda log: forged(log, lambda d: d["keys"].update({"agent:z": d["keys"].pop("agent:a")})), False, "does not hold the keys of the files before it"),
        ("the steps of a machine counted wrongly", lambda log: forged(log, steps_made_two), False, "does not count the steps of a machine rightly"),
        ("another request named as the last step of a machine", lambda log: forged(log, lambda d: d["machines"]["agent:a"]["run"].update(last=d["keys"]["agent:a"]["k"][0][0])), False, "names a last step of a machine that is not its last"),
        ("the last step of a machine put in another file", lambda log: forged(log, lambda d: d["machines"]["agent:a"]["run"].update(file=1)), False, "names another file than the one the last step of a machine is in"),
        ("a machine dropped", lambda log: forged(log, lambda d: d["machines"].clear()), False, "leaves out a machine of the files before it"),
        ("a machine added", lambda log: forged(log, lambda d: d["machines"]["agent:a"].update(ghost=dict(d["machines"]["agent:a"]["run"]))), False, "holds a machine the files before it do not"),
        ("the carry record in its first form, without keys and machines", lambda log: forged(log, lambda d: (d.pop("keys"), d.pop("machines"))), False, "carry record of the first form"),
        ("the keys without the machines", lambda log: forged(log, lambda d: d.pop("machines")), False, "does not hold a log"),
        ("a file under a key that the log does not have yet", lambda log: forged(log, lambda d: d["keys"]["agent:a"]["k"][1].__setitem__(1, 4)), False, "does not hold a log"),
        ("the file of a call under a key written 1.0, which seals as 1", respelled(r'(\n\s+"[0-9a-f]{64}",\s+)1(\s+\])', r'\g<1>1.0\2'), False, "does not hold a log"),
        ("the steps of a machine written 1e0, which seals as 1", respelled(r'"steps": 1\b', '"steps": 1e0'), False, "does not hold a log"),
        ("the file of a machine written 2.0, which seals as 2", respelled(r'("last": "[0-9a-f]{64}",\s+"file": 2)\b', r'\1.0'), False, "does not hold a log"),
    ]
    # a carried request keeps the stamp of its rule (24 Dec 2026)
    def held_row(d):
        return next(row for row in d["open"] if row["rule"] == "held")

    def rules_changed(log):
        with open(os.path.join(os.path.dirname(log), "rules.json"), "w") as fh:
            json.dump(dict(rules, held=dict(held, approvers=["person:ana", "person:eve"])), fh)

    stamped_cases = [
        ("a log in several files with a stamped request carried is accepted", lambda log: None, True),
        ("the same log against rules with an approver added to the stamped rule", rules_changed, False, "rule does not match its stamp"),
        ("the stamp of a carried request removed, seals recomputed", lambda log: forged(log, lambda d: held_row(d).pop("stamp")), False),
        ("the stamp of a carried request altered, seals recomputed", lambda log: forged(log, lambda d: held_row(d).update(stamp="0" * 64)), False),
    ]
    for lang, (cmd, cwd, there) in ROLLED_CHECKERS.items():
        if not there():
            print(f"skip several files, {lang}: it cannot run here")
            continue
        for name, change, expect_ok, *why in cases + stamped_cases:
            with tempfile.TemporaryDirectory() as tmp:
                log = make(tmp, stamped=(name, change, expect_ok, *why) in stamped_cases)
                change(log)
                got = []
                for one in ([sys.executable, os.path.join(ROOT, "verify", "verify.py")], cmd):
                    r = subprocess.run(one + [log, os.path.join(tmp, "rules.json")], cwd=cwd, capture_output=True, text=True)
                    lines = [l for l in r.stdout.splitlines() if l.startswith("{")]
                    got.append(json.loads(lines[-1]) if lines else {"ok": None, "reason": r.stderr.strip()[-120:]})
            py, other = got
            agree = all(py.get(key) == other.get(key) for key in ("ok", "reason", "records", "head", "files", "at"))
            good = agree and py["ok"] is expect_ok and (not expect_ok or py.get("files", 0) >= 3) and (why[0] if why else "") in py["reason"]
            results.append(good)
            print(("ok   " if good else "FAIL ") + f"several files: {name}  [python, {lang}]" + ("" if good else f"\n     python: {py}\n     {lang}: {other}"))


rolled_cases()

print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
