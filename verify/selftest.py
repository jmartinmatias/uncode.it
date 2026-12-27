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
from concurrent.futures import ThreadPoolExecutor

from forge import LEAN, alike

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


def run(name, stored, rules, expect_ok, head=None, why=None, says=None):
    """why: words that must be in the reason every checker gives for its refusal.
    says: words that must be in the last line, the one a person reads."""
    with tempfile.TemporaryDirectory() as tmp:
        log_path, rules_path = os.path.join(tmp, "log.json"), os.path.join(tmp, "rules.json")
        with open(log_path, "w") as fh:
            fh.write(stored if isinstance(stored, str) else json.dumps(stored))
        with open(rules_path, "w") as fh:
            fh.write(rules if isinstance(rules, str) else json.dumps(rules))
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
        good = good and all((why or "") in v["reason"] for v in verdicts)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[:120]
    good = good and (says or "") in last
    results.append(good)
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

# (25 Dec 2026) words in the file that no stamp covers: the head is the good one, and only the file differs
beside = copy.deepcopy(GOOD)
beside["log"][4]["note"] = "approved up to 5000"
run("a remark put beside a sealed record", beside, RULES, False)
run("a remark put beside the log", {**GOOD, "note": "audited"}, RULES, False)
run("a second entry written in front of the sealed one", json.dumps(GOOD).replace('"entry": ', '"entry": {"who": "person:bob"}, "entry": ', 1), RULES, False)
long = resealed(edited(ENTRIES[:1], 0, lambda e: e.update(what="wire " + "9" * 12_000_000)))
run("a remark put beside a log that holds a text of twelve million characters", {**long, "note": "audited"}, RULES, False)
run("a second name inside a sealed record", json.dumps(GOOD).replace('"who": ', '"who": "person:bob", "who": ', 1), RULES, False)

# (27 Dec 2026) every checker refused these, and no case here held one to it
run("a head that is not the last stamp", {**GOOD, "head": "0" * 63 + "1"}, RULES, False, why="the log was cut or its head changed")
run("a second object after the log", json.dumps(GOOD) + " {}", RULES, False)
run("a limit that no keeper takes", {**GOOD, "limit": 1}, RULES, False, why="cannot read a log")
run("a time with a figure more", resealed(edited(ENTRIES[:1], 0, lambda e: e.update(when=e["when"] + "0"))), RULES, False, why="not a record")
half = json.dumps(resealed(edited(ENTRIES[:1], 0, lambda e: e["detail"].update(data="\ufffd"))))
run("half a character in the place of U+FFFD, which has the same stamp", half.replace("\\ufffd", "\\ud800"), RULES, False)

other_key = copy.deepcopy(RULES)
other_key["wires"]["keys"]["person:ana"] = flip(other_key["wires"]["keys"]["person:ana"])
run("the same log against a different public key", GOOD, other_key, False)

# (27 Dec 2026) Under the key 01 00 .. 00 the signature 01 00 .. 00 fits every text: anyone could sign.
anyone = copy.deepcopy(RULES)
anyone["wires"]["keys"]["person:ana"] = "01" + "00" * 31
run("an approval that nobody signed, under a key that fits every text", resealed(edited(ENTRIES, 4, lambda e: e["detail"].update(sig="01" + "00" * 63))), anyone, False, why="bad signature")

stricter = copy.deepcopy(RULES)
stricter["notes"] = {"approval": True, "approvers": ["person:ana"], "keys": RULES["wires"]["keys"]}
run("the same log against a rule that wanted approval", GOOD, stricter, False)

# (27 Dec 2026) Of two rules of one name, and of two counts in one rule, the last was used and nothing
# was said: whoever read the file from the top saw a rule that asks for two people, and the log was verified.
two = json.dumps({"approval": True, "needs": 2, "approvers": ["person:ana", "person:bob"]})
run("a rules file that gives a rule twice, the stricter one first", GOOD, '{"notes": %s, ' % two + json.dumps(RULES)[1:], False, why="gives a name twice in one object")
run("a rule that says twice how many people it needs", GOOD, json.dumps(RULES).replace('"approvers":', '"needs": 2, "needs": 1, "approvers":', 1), False, why="gives a name twice in one object")

# (25 Dec 2026) null is not "no": the Go checker read both as a rule that needs no approval
run("the same log against a rule whose approval is null", GOOD, dict(RULES, notes={"approval": None}), False)
run("the same log against a rule that is null", GOOD, dict(RULES, notes=None), False)
run("the same log against a rule with approval in capitals", GOOD, dict(RULES, notes={"Approval": False}), False)
# (24 Dec 2026) a remark beside the log, whose name differs from "head" only in its letters
run("a good log with a remark named HEAD, which no stamp covers", dict(GOOD, HEAD="kept by ana", LOG=[]), RULES, False)

cut = resealed(ENTRIES[:4])
run("the newest record cut off and resealed: accepted without a pinned head (the known limit)", cut, RULES, True)
run("the same cut log with the head pinned: refused", cut, RULES, False, head=GOOD["head"])


# ---- a stamp that does not reach the checker (25 Dec 2026) ----
# A cut log, and the stamp that would show it, handed over in a way verify.sh cannot read. It must
# never answer "verified": the caller believes the stamp was compared.
def unread_stamps():
    head = GOOD["head"]
    with tempfile.TemporaryDirectory() as tmp:
        log_path, rules_path = os.path.join(tmp, "log.json"), os.path.join(tmp, "rules.json")
        for path, value in ((log_path, cut), (rules_path, RULES)):
            with open(path, "w") as fh:
                json.dump(value, fh)
        for name, options in [("empty, as from a file that is not there", ["--head", ""]), ("missing", ["--head"]), ("empty behind an equals sign", ["--head="]),
                              ("behind a misspelled option", ["--haed", head]), ("without the option", [head]), ("cut short", ["--head", head[:16]]),
                              ("followed by something else", ["--head", head, "x"]), ("in a file that is not there", ["--kept", os.path.join(tmp, "none")]),
                              ("in a file that is not named", ["--kept"])]:
            r = subprocess.run([os.path.join(ROOT, "verify", "verify.sh"), log_path, rules_path] + options, capture_output=True, text=True)
            good = r.returncode == 2 and "RESULT not verified" in r.stdout
            results.append(good)
            print(("ok   " if good else "FAIL ") + f"a cut log, and the expected stamp {name}: not verified" + ("" if good else f"\n     exit {r.returncode}: {r.stdout.strip().splitlines()[-1:]}"))
        for name, args in [("behind an equals sign", [log_path, rules_path, "--head=" + head]), ("before the files", ["--head", head, log_path, rules_path])]:
            r = subprocess.run([os.path.join(ROOT, "verify", "verify.sh")] + args, capture_output=True, text=True)
            good = r.returncode == 1 and "RESULT refused" in r.stdout
            results.append(good)
            print(("ok   " if good else "FAIL ") + f"a cut log, and the expected stamp {name}: read, and refused" + ("" if good else f"\n     exit {r.returncode}: {r.stdout.strip().splitlines()[-1:]}"))
        r = subprocess.run([os.path.join(ROOT, "verify", "verify.sh"), log_path, rules_path + ".none"], capture_output=True, text=True)
        results.append(r.returncode == 2 and "there is no file" in r.stdout)
        print(("ok   " if results[-1] else "FAIL ") + "a rules file that is not there: not verified")


unread_stamps()


# ---- a checker that was started and says nothing (24 Dec 2026) ----
# It is not one that agreed. A `go` that stops at once stands in for one that was killed or cannot build.
def silent_checker():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "go"), "w") as fh:
            fh.write("#!/bin/sh\nexit 2\n")
        os.chmod(os.path.join(tmp, "go"), 0o755)
        r = subprocess.run([os.path.join(ROOT, "verify", "verify.sh"), os.path.join(FIX, "fixture-log.json"), os.path.join(FIX, "fixture-rules.json")],
                           capture_output=True, text=True, env=dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"]))
    last = r.stdout.strip().splitlines()[-1]
    results.append(r.returncode == 2 and last.startswith("RESULT not verified"))
    print(("ok   " if results[-1] else "FAIL ") + "a good log is not verified when one checker was started and gave no verdict" + ("" if results[-1] else "\n     " + last))


silent_checker()


# ---- what agree.py makes of the verdicts, handed to it as text (25 Dec 2026) ----
def decided(name, lines, expect_ok, says, head="", started=None):
    text = "".join((line if isinstance(line, str) else json.dumps(line)) + "\n" for line in lines)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "verify", "agree.py"), head, str(started or len(lines))],
                       input=text, capture_output=True, text=True)
    # Row 882 of BUGS.md: 2 for "nothing was shown": until then a good log that one checker had read ended as a forged one did, with 1
    good = r.returncode == (2 if expect_ok is None else 0 if expect_ok else 1) and says in r.stdout
    results.append(good)
    print(("ok   " if good else "FAIL ") + name + ("" if good else f"\n     exit {r.returncode}: {r.stdout.strip()}{r.stderr.strip()[-120:]}"))


def decisions():
    py = {"checker": "python", "ok": True, "head": GOOD["head"], "records": 5, "reason": ""}
    ts, go = dict(py, checker="typescript"), dict(py, checker="go")
    no = {"ok": False, "reason": "broken link"}
    decided("three verdicts that agree", [py, ts, go], True, "verified by 3 independent checkers")
    decided("two verdicts that agree, where only two could run", [py, ts], True, "verified by 2 independent checkers")
    decided("one verdict is not enough, and says what is missing", [py], None, "not verified: only 1 checker ran (python), and two are the minimum. It found nothing wrong. Install Go")
    decided("one refusal is enough, also when only one could run", [dict(py, **no)], False, "refused by python: broken link")
    decided("a refusal names the record, where the checker does", [py, dict(ts, at=3, **no), go], False, "refused by typescript: broken link (record 3, counted from 0)")
    for i, lang in enumerate(("python", "typescript", "go")):
        verdicts = [py, ts, go]
        verdicts[i] = dict(verdicts[i], **no)
        decided(f"one refusal is enough: {lang}", verdicts, False, f"refused by {lang}: broken link")
        verdicts[i] = ""  # it was started and stopped without a word
        decided(f"a checker that gave no verdict: {lang}", verdicts, None, "3 checkers were started and 2 gave a verdict")
    decided("a refusal is said even when another gave no verdict", [dict(py, **no), ts, ""], False, "refused by python: broken link")
    decided("a line that is no verdict", [py, ts, "panic: out of memory"], None, "3 checkers were started and 2 gave a verdict (python, typescript); one said: panic: out of memory")
    decided("another last stamp read by one", [py, ts, dict(go, head="0" * 64)], False, "disagree on what they read")
    decided("another number of records read by one", [py, dict(ts, records=4), go], False, "disagree on what they read")
    decided("the head that was expected", [py, ts, go], True, "verified by 3", head=GOOD["head"])
    decided("another head than the one that was expected", [py, ts, go], False, "records are missing or added", head="0" * 64)


decisions()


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


# ---- one key under two names (27 Dec 2026) ----
# These are signed and sealed by one who holds the keys, so nothing but the rule that a key is one person can object.
# The last two are a denial and a check that nobody signed.
def one_key():
    gate = brick(4, "keeper").gate
    sign = gate._signature
    sa, sb = "11" * 32, "22" * 32  # test keys, used nowhere else
    pa, pb = sign.public_key(sa), sign.public_key(sb)
    rules = {"money": {"approval": True, "needs": 2, "keys": {"person:ana": pb, "person:ben": pb, "person:cho": pa}, "askers": {"agent:a": pa}},
             "parts": {"check": True, "keys": {"person:ana": pb}}}
    when = "2026-12-27T10:00:00Z"

    def record(who, what, rule, **detail):
        return {"who": who, "what": what, "rule": rule, "when": when, "detail": detail}

    def about(asked, who, what, **detail):
        return record(who, what, asked["rule"], ref=resealed([asked])["head"], **detail)

    pay = record("agent:a", "pay", "money", kind="request", sig=sign.sign(gate.request_message("0" * 64, "agent:a", "pay", "money", when, None), sa))
    order = record("agent:a", "order", "parts", kind="request")

    def approval(who, secret):
        return about(pay, who, "approve", kind="approval", sig=sign.sign(gate.approval_message("approval", resealed([pay])["head"], who, when), secret))

    run("one key: it approves twice, under two names", resealed([pay, approval("person:ana", sb), approval("person:ben", sb)]), rules, False, why="already approved with this key")
    run("one key: the asker approves under a second name", resealed([pay, approval("person:cho", sa)]), rules, False, why="self approval")
    run("a denial that nobody signed", resealed([pay, about(pay, "person:ana", "deny", kind="denial")]), rules, False, why="bad signature")
    run("a check that passed, and that nobody signed", resealed([order, about(order, "person:ana", "check", kind="check", passed=True)]), rules, False, why="bad signature")


one_key()


# ---- a yes that ends, and a no after a yes (27 Dec 2026; specs/level-3/gate/SPEC.md) ----
# Signed and sealed by those who hold the keys, so nothing but the rule can object, except where the signature must.
def yes_that_ends():
    keeper = brick(4, "keeper")
    gate = keeper.gate
    sign = gate._signature
    secrets = {"person:ana": "11" * 32, "person:ben": "22" * 32}  # test keys, used nowhere else
    keys = {who: sign.public_key(secret) for who, secret in secrets.items()}
    rules = {"one": {"approval": True, "keys": keys}, "two": {"approval": True, "needs": 2, "keys": keys}}
    at = "2026-12-27T10:00:%02dZ".__mod__

    def story(rule, *steps):
        """A request at second 0, and after it each step: (second, who, kind, end of a yes or None)."""
        asked = {"who": "agent:a", "what": "pay", "rule": rule, "when": at(0), "detail": {"kind": "request"}}
        rid, out = resealed([asked])["head"], [asked]
        for second, who, kind, *until in steps:
            word = {"approval": "approve", "denial": "deny"}.get(kind, kind)
            detail = {"kind": kind, "ref": rid, **({"until": until[0]} if until and until[0] is not None else {})}
            if who in secrets:
                detail["sig"] = sign.sign(gate.approval_message(kind, rid, who, at(second), detail.get("until")), secrets[who])
            out.append({"who": who, "what": word, "rule": rule, "when": at(second), "detail": detail})
        return out

    def changed(entries, i, **detail):
        out = copy.deepcopy(entries)
        for name, value in detail.items():
            out[i]["detail"].pop(name) if value is None else out[i]["detail"].update({name: value})
        return resealed(out)

    ana, ben, bot = "person:ana", "person:ben", "agent:a"
    good = story("one", (1, ana, "approval", at(5)), (5, bot, "start"), (9, bot, "done"))
    late = story("one", (1, ana, "approval", at(5)), (6, bot, "start"))
    run("a yes is good up to its end, and what started by then may end later", resealed(good), rules, True)
    run("a start a second after the end of the yes", resealed(late), rules, False, why="not allowed")
    run("the end of that yes moved, seals recomputed", changed(late, 1, until=at(9)), rules, False, why="bad signature")
    run("the end of that yes taken away, seals recomputed", changed(late, 1, until=None), rules, False, why="bad signature")
    run("an end put on a yes that has none", changed(story("one", (1, ana, "approval")), 1, until=at(9)), rules, False, why="bad signature")
    run("a yes whose end is no time, signed as it stands", resealed(story("one", (1, ana, "approval", "tomorrow"))), rules, False, why="not a gate record")
    run("a done without a start, after the end of the yes", resealed(story("one", (1, ana, "approval", at(5)), (6, bot, "done"))), rules, False, why="not allowed")
    run("the same person says yes again after the end", resealed(story("one", (1, ana, "approval", at(5)), (6, ana, "approval", at(9)), (9, bot, "start"))), rules, True)
    run("and again before it, while the request waits for a second person", resealed(story("two", (1, ana, "approval", at(5)), (5, ana, "approval", at(9)))), rules, False, why="already approved by this person")
    run("one of two yeses is over at the start", resealed(story("two", (1, ana, "approval", at(5)), (2, ben, "approval", at(9)), (6, bot, "start"))), rules, False, why="not allowed")
    run("both yeses are good at one time, the first given anew", resealed(story("two", (1, ana, "approval", at(5)), (2, ben, "approval", at(9)), (6, ana, "approval"), (9, bot, "start"))), rules, True)
    run("a no takes a yes back", resealed(story("one", (1, ana, "approval"), (2, ben, "denial"))), rules, True)
    run("a start after that no", resealed(story("one", (1, ana, "approval"), (2, ben, "denial"), (3, bot, "start"))), rules, False, why="not allowed")
    run("a no after the start", resealed(story("one", (1, ana, "approval"), (2, bot, "start"), (3, ben, "denial"))), rules, False, why="already decided")

    # the same in a log of two files: the carry record holds the ends
    checkers = {"python": ([sys.executable, os.path.join(ROOT, "verify", "verify.py")], ROOT)}
    checkers.update({lang: (cmd, cwd) for lang, (cmd, cwd, there) in ROLLED_CHECKERS.items() if there()})

    def ends(change):
        return lambda detail: detail["open"][0].update(until=change(detail["open"][0]["until"]))

    for name, change, later, says in [
            ("carried to a new file, it is good up to its end", None, 0, ""),
            ("carried to a new file, it is over after it", None, 1, "not allowed"),
            ("its end moved in the carry record", ends(lambda until: [None, at(50)]), 0, "alters an open request"),
            ("its end taken out of the carry record", lambda detail: detail["open"][0].pop("until"), 0, "alters an open request"),
            ("its end put on the other yes", ends(lambda until: until[::-1]), 0, "alters an open request"),
            ("an end too few in the carry record", ends(lambda until: until[1:]), 0, None),
            ("ends that are all missing", ends(lambda until: [None, None]), 0, None),
            ("an end that is no time in the carry record", ends(lambda until: [None, "tomorrow"]), 0, None)]:
        with tempfile.TemporaryDirectory() as tmp:
            log, rules_path = os.path.join(tmp, "log.json"), os.path.join(tmp, "rules.json")
            keeper.init(log, limit=3)
            rid = keeper.request(log, rules, bot, "pay", "two", at=at(0))
            keeper.answer(log, rules, "approve", rid, ana, secret=secrets[ana], at=at(1))
            keeper.answer(log, rules, "approve", rid, ben, secret=secrets[ben], at=at(2), until=at(40))
            keeper.act(log, rules, rid, lambda q: "paid", at=at(40))
            with open(log) as fh:
                entries = [link["entry"] for link in json.load(fh)["goes_on"]]
            if later:
                for entry in entries[1:]:
                    entry["when"] = at(40 + later)
            if change:
                change(entries[0]["detail"])
            links = chain.build(entries)
            with open(log, "w") as fh:
                json.dump({"goes_on": list(links), "head": chain.head(links)}, fh)
            with open(rules_path, "w") as fh:
                json.dump(rules, fh)
            got = {}
            for lang, (cmd, cwd) in checkers.items():
                r = subprocess.run(cmd + [log, rules_path], cwd=cwd, capture_output=True, text=True)
                lines = [line for line in r.stdout.splitlines() if line.startswith("{")]
                got[lang] = dict(json.loads(lines[-1]) if lines else {"ok": None, "reason": r.stderr.strip()[-200:]}, exit=r.returncode)
        first = got["python"]
        good = (first["ok"] is (says == "") and (says or "") in first["reason"] and first["exit"] == (0 if says == "" else 1)
                and all(alike(first, one) for one in got.values()))
        results.append(good)
        print(("ok   " if good else "FAIL ") + f"a yes that ends, in two files: {name}  [{', '.join(got)}]" + ("" if good else f"\n     {got}"))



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
    wants = changed(lambda r: r["notes"].update(check=False, checkers=["person:ana"]))
    restamped = resealed(edited(entries[:note + 1], note, lambda e: e["detail"].update(stamp=gate.rule_stamp(wants["notes"]))))
    run("stamped rules: an unsigned request restamped and resealed: accepted without a pinned head (the known limit)", restamped, wants, True)
    run("stamped rules: the same with the head pinned: refused", restamped, wants, False, head=good["head"])


stamped_rules()


# ---- a rule names the log it is for (25 Dec 2026; specs/level-3/gate/SPEC.md) ----
# The first signed request of a log and its approval, copied into a new empty log, must be refused by
# every checker whose rules name another log. Under the same name it is accepted: the known limit.
def named_logs():
    keeper = brick(4, "keeper")
    gate = keeper.gate
    sign = gate._signature
    sa, sb = "11" * 32, "22" * 32  # test keys, used nowhere else
    pa, pb = sign.public_key(sa), sign.public_key(sb)

    def named(name, **more):
        money = {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": pb}, "askers": {"agent:a": pa}, "stamped": True, "log": name, **more}
        return {"money": {k: v for k, v in money.items() if v is not None}, "free": {"approval": False}}

    def paid(rules, look=False):
        """A log with the payment asked, approved and done; look: an unsigned request stands before it."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "log.json")
            keeper.init(path)
            if look:
                keeper.request(path, rules, "agent:z", "look", "free")
            rid = keeper.request(path, rules, "agent:a", "pay", "money", {"n": 1}, secret=sa)
            keeper.answer(path, rules, "approve", rid, "person:ana", secret=sb)
            keeper.act(path, rules, rid, lambda q: "paid")
            with open(path) as fh:
                return json.load(fh)

    ours, theirs = named("payments-2026"), named("payments-2027")
    good, bare = paid(ours), paid(named(None, stamped=None))
    entries = [link["entry"] for link in good["log"]]
    copied = resealed(entries[:2])
    started = resealed([link["entry"] for link in paid(ours, look=True)["log"]][:3])

    # the approved request written by hand as what an older file left open: no key is needed for it
    row = dict(gate.requests(ours, gate._chain.build(entries[:2]))[0])
    def by_hand(form, row):
        name, nothing_ended = {"new": ("goes_on", {"first": copied["log"][0]["seal"], "ended": []}), "old": ("rolled", {"finished": {}, "slips": [], "keys": {}, "machines": {}})}[form]
        carry = {"kind": "carry", "file": 1, "from": copied["head"], "records": 2, "open": [row], **nothing_ended}
        made = resealed([{"who": "keeper", "what": "carry", "rule": "carry", "when": entries[1]["when"], "detail": carry}])
        return {name: made["log"], "head": made["head"]}

    def moved(d):
        d["detail"].update(stamp=gate.rule_stamp(theirs["money"]))

    run("named logs: a log asked, approved and done under a rule that names it is accepted", good, ours, True, head=good["head"], says='the rules are for the log "payments-2026"')
    run("named logs: the same with the field also written Log on the rule", good, named("payments-2026", Log="payments-2027"), False, why="not well formed")
    run("named logs: a log without a name, and Log on its rule", bare, named(None, stamped=None, Log="payments-2027"), False, why="not well formed")
    run("named logs: a log without a name is accepted, and the last line says that the rules name none", bare, named(None, stamped=None), True, says="the rules name no log")
    run("named logs: the first request alone in a new log of another name", resealed(entries[:1]), theirs, False, why="rule does not match its stamp")
    run("named logs: the first request and its approval in a new log of another name", copied, theirs, False, why="rule does not match its stamp")
    run("named logs: the start of a log whose first record is unsigned, up to the approval, in a new log of another name", started, theirs, False, why="rule does not match its stamp")
    run("named logs: the whole log handed over with the rules of another", good, theirs, False, why="rule does not match its stamp")
    run("named logs: the copied request restamped for the other log, seals recomputed", resealed(edited(entries[:1], 0, moved)), theirs, False, why="bad signature")
    run("named logs: a log with a name against the same rules without one", good, named(None), False, why="rule does not match its stamp")
    run("named logs: one table of rules that names both logs", good, {**ours, "other": theirs["money"]}, False, why="rules name more than one log")
    run("named logs: a log without stamps against a rule with a name that is not stamped", bare, named("payments-2026", stamped=None), False, why="not well formed")
    run("named logs: a name that is an empty text", good, named(""), False, why="not well formed")
    run("named logs: a name that is not valid text", good, named("payments-2026\ud800"), False, why="not well formed")
    run("named logs: the copy under the other log's rules, with the first log's name in Log", copied, named("payments-2027", Log="payments-2026"), False, why="not well formed")
    for form in ("new", "old"):
        run(f"named logs: the approved request in a new log of another name as a carry record of the {form} form written by hand", by_hand(form, row), theirs, False, why="is missing: the log goes on from it")
        run(f"named logs: the same with the other log's stamp written in, {form} form", by_hand(form, {**row, "stamp": gate.rule_stamp(theirs["money"])}), theirs, False, why="is missing: the log goes on from it")
    # the known limit: under the same name a copy of the start of a log is that log cut short, and only a
    # pinned head tells, once the log has gone on past the copy
    run("named logs: the first request and its approval in a new log of the same name: accepted without a pinned head (the known limit)", copied, ours, True, says='the rules are for the log "payments-2026"')
    run("named logs: the same with the head pinned after the log went on: refused", copied, ours, False, head=good["head"])
    run("named logs: the same with the head pinned before the log went on: accepted (the known limit)", copied, ours, True, head=copied["head"])


named_logs()


# ---- a log in several files (7 Dec 2026) ----
# The checkers of the other languages, one by one, beside the Python one: each must accept the good
# log with the same records, files and last stamp, and refuse each forgery with the reason the
# Python checker gives. To add a checker, add its command here. (26 Dec 2026) A carry record names what
# ended in the file before it ("goes_on"); one from before that day names everything that ever ended
# ("rolled"), and is still read: the cases are asked of a log in each form.
ROLLED_CHECKERS = {
    "typescript": (["npx", "tsx", os.path.join(ROOT, "verify", "verify.ts")], ROOT, lambda: shutil.which("npx") and os.path.isdir(os.path.join(ROOT, "node_modules"))),
    "go": (["go", "run", "."], os.path.join(ROOT, "verify", "go"), lambda: shutil.which("go")),
    "lean": ([LEAN], ROOT, lambda: os.path.exists(LEAN)),  # says of a file under "rolled" that it is not checked, never "ok"
}


def rolled_cases():
    keeper = brick(4, "keeper")
    in_new_form = keeper._carry
    rules = {"notes": {"approval": False}, "wires": RULES["wires"]}

    held = {"approval": True, "approvers": ["person:ana"], "stamped": True}

    def make(tmp, form, stamped=False):
        keeper._carry = in_new_form if form == "new" else lambda rules, old, second=False: in_new_form(rules, old, True)
        log = os.path.join(tmp, "log.json")
        keeper.init(log, limit=4)
        if stamped:  # a waiting request under a stamped rule, carried from file to file with its stamp
            rules["held"] = held
            keeper.request(log, rules, "agent:a", "hold 5", "held", {"amount": 5}, at="2026-12-07T10:00:00Z")
        else:
            rules.pop("held", None)
        keeper.request(log, rules, "agent:a", "wire 100", "wires", {"amount": 100}, at="2026-12-07T10:00:00Z")
        # three finished requests, each in a file of its own: tool calls asked with a key (1 and 3) and
        # a step of a machine (2). The newest file holds the carry record, which names the last of the
        # three, or in the old form all of them, and one request that refers to nothing, so that a
        # forger can rewrite the carry record and seal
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

    def forged(log, change, name=None):
        with open(log) as fh:
            stored = json.load(fh)
        was = "rolled" if "rolled" in stored else "goes_on"
        entries = [link["entry"] for link in stored[was]]
        change(entries[0]["detail"])
        links = chain.build(entries)
        with open(log, "w") as fh:
            json.dump({name or was: list(links), "head": chain.head(links)}, fh)

    def old_file_changed(number, change):
        def edit(log):
            with open(f"{log}.{number}") as fh:
                stored = json.load(fh)
            change(stored.get("log") or stored.get("rolled") or stored["goes_on"])
            with open(f"{log}.{number}", "w") as fh:
                json.dump(stored, fh)
        return edit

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

    def behind_a_link(change, copies=False):
        """The log has another name, and a link to it is handed over; with `copies`, the older files as they were stand beside the link."""
        def edit(log):
            real = os.path.join(os.path.dirname(log), "real.json")
            for part in [""] + [f".{n}" for n in range(1, 9) if os.path.exists(f"{log}.{n}")]:
                (shutil.copyfile if copies and part else os.rename)(log + part, real + part)
            change(real)
            os.symlink("real.json", log)
        return edit

    def older_id(log):  # the request that ended in the first file
        with open(log + ".2") as fh:
            return json.load(fh)["goes_on"][0]["entry"]["detail"]["ended"][0]["id"]

    def steps_made_two(d):  # a second machine of the same asker, so that the first is not the only one judged
        d["machines"]["agent:a"]["run"].update(steps=2)

    def ended_row(d, **more):  # what the new form says of a request that ended in the file before
        return {"id": "f" * 64, "who": "agent:a", "rule": "notes", "how": "done", **more}

    both = [
        ("a log in several files is accepted", lambda log: None, True),
        ("the count of a carry record written 8.0, which seals as 8", count_respelled, False, "does not hold a log"),
        ("the waiting wire made allowed", lambda log: forged(log, lambda d: d["open"][0].update(status="allowed")), False, "alters an open request"),
        ("the count of records changed", lambda log: forged(log, lambda d: d.update(records=d["records"] + 1)), False, "does not count the records"),
        ("another stamp named for the file before", lambda log: forged(log, lambda d: d.update({"from": "c" * 64})), False, "does not end at the stamp"),
        ("an open request dropped from a carry record, seals recomputed", lambda log: forged(log, lambda d: d["open"].clear()), False, "drops an open request"),
        ("the amount of an open request changed in a carry record, seals recomputed", lambda log: forged(log, lambda d: d["open"][0]["data"].update(amount=9)), False, "alters an open request"),
        ("an older file removed", lambda log: os.remove(log + ".2"), False, "is missing"),
        ("the oldest file removed", lambda log: os.remove(log + ".1"), False, "is missing"),
        ("an amount changed in an older file", old_file_changed(1, lambda links: links[0]["entry"]["detail"]["data"].update(amount=9)), False, "broken link"),
        ("a remark put beside a record of an older file", old_file_changed(1, lambda links: links[0].update(note="agreed")), False, "log.json.1: record 0 holds a field that no stamp covers"),
        ("a name changed in an older file that itself starts with a carry record", old_file_changed(2, lambda links: links[1]["entry"].update(what="wire 999")), False, "broken link"),
        # (27 Dec 2026) The words beside the records were looked for beside the link, and all else beside the file it leads to:
        # an honest log was refused, and one whose older file holds such words was verified by three checkers.
        ("a log in several files behind a link is accepted", behind_a_link(lambda log: None), True),
        ("a remark in an older file of a log behind a link, with clean copies beside the link", behind_a_link(old_file_changed(1, lambda links: links[0].update(note="never paid")), copies=True), False, "real.json.1: record 0 holds a field that no stamp covers"),
        ("a count written 8.0 in a log behind a link", behind_a_link(count_respelled), False, "real.json does not hold a log"),
    ]
    of_the_new_form = [
        ("a finished request claimed in a carry record, seals recomputed", lambda log: forged(log, lambda d: d["ended"].append(ended_row(d))), False, "claims a finished request"),
        ("a finished request left out", lambda log: forged(log, lambda d: d["ended"].pop(0)), False, "leaves out a finished request"),
        ("a finished request of an older file named again", lambda log: forged(log, lambda d: d["ended"].insert(0, ended_row(d, id=older_id(log), key="k"))), False, "claims a finished request"),
        ("the waiting wire called done", lambda log: forged(log, lambda d: d["ended"].append(ended_row(d, id=d["open"].pop(0)["id"], rule="wires"))), False, "claims a finished request"),
        ("a finished request called failed", lambda log: forged(log, lambda d: d["ended"][0].update(how="failed")), False, "claims a finished request"),
        ("a finished request under another key", lambda log: forged(log, lambda d: d["ended"][0].update(key="other")), False, "alters a finished request"),
        ("a finished request without its key", lambda log: forged(log, lambda d: d["ended"][0].pop("key")), False, "alters a finished request"),
        ("a finished request of another asker", lambda log: forged(log, lambda d: d["ended"][0].update(who="agent:z")), False, "alters a finished request"),
        ("a finished request made a step of a machine", lambda log: forged(log, lambda d: d["ended"][0].update(machine="run")), False, "alters a finished request"),
        ("a finished request said to have come from a slip", lambda log: forged(log, lambda d: d["ended"][0].update(slip="a" * 64)), False, "alters a finished request"),
        ("the file before skipped", lambda log: forged(log, lambda d: d.update(file=2)), False, "does not end at the stamp"),
        ("no finished requests at all", lambda log: forged(log, lambda d: d.pop("ended")), False, "does not hold a log"),
        ("another first record of the file before named", lambda log: forged(log, lambda d: d.update(first="a" * 64)), False, "does not name the first record of the file before it"),
        ("no first record of the file before named", lambda log: forged(log, lambda d: d.pop("first")), False, "does not hold a log"),
        ("the lists of both forms at once", lambda log: forged(log, lambda d: d.update(finished={}, slips=[], keys={}, machines={})), False, "does not hold a log"),
        ("a finished request with a field more", lambda log: forged(log, lambda d: d["ended"][0].update(what="note 3")), False, "does not hold a log"),
        ("the new form under the name of the old one", lambda log: forged(log, lambda d: None, "rolled"), False, "does not hold a log"),
        ("the old form after a file of the new one: it would name everything, and nobody could tell what it leaves out", lambda log: forged(log, lambda d: d.pop("first") and d.update(
            finished={"notes": {"done": [d.pop("ended")[0]["id"]]}}, slips=[], keys={}, machines={}), "rolled"), False, "names every finished request, and the one of the file before it does not"),
    ]
    of_the_old_form = [
        ("the first record of the file before named, which is of the new form", lambda log: forged(log, lambda d: d.update(first="a" * 64)), False, "does not hold a log"),
        ("a finished request claimed in a carry record, seals recomputed", lambda log: forged(log, lambda d: d["finished"]["notes"]["done"].append("f" * 64)), False, "claims a finished request"),
        ("a finished request left out", lambda log: forged(log, lambda d: d["finished"]["notes"]["done"].pop(0)), False, "leaves out a finished request"),
        ("the waiting wire called done", lambda log: forged(log, lambda d: d["finished"].update(wires={"done": [d["open"].pop(0)["id"]]})), False, "claims a finished request"),
        ("a slip claimed as taken", lambda log: forged(log, lambda d: d["slips"].append("a" * 64)), False, "does not hold the slips"),
        # the number of the file before made one less: the last call of the key is then said to be in a
        # file no carry record can name; with that put right too, the link fails
        ("the file before skipped", lambda log: forged(log, lambda d: d.update(file=2)), False, "does not hold a log"),
        ("the file before skipped, and the file of the key's last call with it", lambda log: forged(log, lambda d: (d.update(file=2), d["keys"]["agent:a"]["k"][1].__setitem__(1, 2))), False, "does not end at the stamp"),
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
        ("the old form under the name of the new one", lambda log: forged(log, lambda d: None, "goes_on"), False, "does not hold a log"),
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
    checkers = {"python": ([sys.executable, os.path.join(ROOT, "verify", "verify.py")], ROOT)}
    for lang, (cmd, cwd, there) in ROLLED_CHECKERS.items():
        if there():
            checkers[lang] = (cmd, cwd)
        else:
            print(f"skip several files, {lang}: it cannot run here")
    def told(folder, lang):
        cmd, cwd = checkers[lang]
        r = subprocess.run(cmd + [os.path.join(folder, "log.json"), os.path.join(folder, "rules.json")], cwd=cwd, capture_output=True, text=True)
        lines = [l for l in r.stdout.splitlines() if l.startswith("{")]
        return dict(json.loads(lines[-1]) if lines else {"ok": None, "reason": r.stderr.strip()[-120:]}, exit=r.returncode)

    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(os.cpu_count()) as pool:
        asked = []
        for form, cases in (("new", both + of_the_new_form), ("old", both + of_the_old_form)):
            for case in cases + stamped_cases:
                folder = os.path.join(tmp, str(len(asked)))
                os.mkdir(folder)
                log = make(folder, form, stamped=case in stamped_cases)
                case[1](log)
                unread = any("rolled" in json.load(open(part)) for part in (log, log + ".2", log + ".3") if os.path.exists(part))
                asked.append((form, case, unread, {lang: pool.submit(told, folder, lang) for lang in checkers}))
        for form, (name, _, expect_ok, *why), unread, got in asked:
            got = {lang: one.result() for lang, one in got.items()}
            py = got.pop("python")
            right = py["ok"] is expect_ok and py["exit"] == (0 if expect_ok else 1) and (not expect_ok or py.get("files", 0) >= 3) and (why[0] if why else "") in py["reason"]
            for lang, other in got.items():
                good = right and py["exit"] == other["exit"] and alike(py, other)
                if lang == "lean" and unread:
                    good = right and not other["ok"] and other["exit"] == 1 and (not expect_ok or other["reason"].startswith("not checked: "))
                results.append(good)
                print(("ok   " if good else "FAIL ") + f"several files, {form} form: {name}  [python, {lang}]" + ("" if good else f"\n     python: {py}\n     {lang}: {other}"))
    keeper._carry = in_new_form


rolled_cases()
yes_that_ends()


# ---- stamps kept earlier (25 Dec 2026; "A stamp kept earlier" in README.md) ----
# Whoever can write the log can write another one, whole and by the rules, in its place. A stamp
# kept out of reach tells the two apart, also when the honest log has gone on since: the honest log
# holds the stamp, the other does not. Every checker, one by one, must say so in the same words.
def kept_stamps():
    keeper = brick(4, "keeper")
    checkers = {"python": ([sys.executable, os.path.join(ROOT, "verify", "verify.py")], ROOT)}
    checkers.update({lang: (cmd, cwd) for lang, (cmd, cwd, there) in ROLLED_CHECKERS.items() if there()})
    rules = {"notes": {"approval": False}}

    def judged(name, log, rules_path, stamps, expect_ok, says="", place=None):
        path = os.path.join(os.path.dirname(rules_path), "stamps.txt")
        with open(path, "wb") as fh:
            fh.write(stamps)
        got = {}
        for lang, (cmd, cwd) in checkers.items():
            r = subprocess.run(cmd + [log, rules_path, path], cwd=cwd, capture_output=True, text=True)
            lines = [line for line in r.stdout.splitlines() if line.startswith("{")]
            got[lang] = dict(json.loads(lines[-1]) if lines else {"reason": r.stderr.strip()[-200:]}, exit=r.returncode)
        first = got["python"]
        good = (first.get("ok") is expect_ok and first["exit"] == (0 if expect_ok else 1) and says in first["reason"] and first.get("kept") == place
                and all({k: v for k, v in g.items() if k != "checker"} == {k: v for k, v in first.items() if k != "checker"} for g in got.values()))
        results.append(good)
        print(("ok   " if good else "FAIL ") + f"stamps kept earlier: {name}  [{', '.join(got)}]" + ("" if good else f"\n     {got}"))

    def keep(name, args, code, says):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "verify", "keep.py")] + args, capture_output=True, text=True, timeout=120)
        good = r.returncode == code and says in (r.stderr if code else r.stdout)
        results.append(good)
        print(("ok   " if good else "FAIL ") + f"keep.py: {name}" + ("" if good else f"\n     exit {r.returncode}: {r.stdout}{r.stderr}"))

    def write(folder, amounts, limit=None):
        """A log a keeper wrote by the rules: one finished request for each amount."""
        os.mkdir(folder)
        log = os.path.join(folder, "log.json")
        keeper.init(log, limit=limit)
        for n, amount in enumerate(amounts):
            rid = keeper.request(log, rules, "agent:a", "pay %d" % amount, "notes", at="2026-12-25T10:00:0%dZ" % n)
            keeper.act(log, rules, rid, lambda q: "paid", at="2026-12-25T10:00:0%dZ" % n)
        return log

    with tempfile.TemporaryDirectory() as tmp:
        rules_path, kept = os.path.join(tmp, "rules.json"), os.path.join(tmp, "kept.txt")
        with open(rules_path, "w") as fh:
            json.dump(rules, fh)
        # the honest log, and one written anew that says another amount was paid the second time
        honest, anew = write(os.path.join(tmp, "a"), [1, 900, 3]), write(os.path.join(tmp, "b"), [1, 9, 3])
        seals = [link["seal"].encode() for link in keeper.load(honest)]
        judged("two of them, the log has gone on since", honest, rules_path, seals[2] + b" 3 records\n\n" + seals[5] + b"\r\n", True, place=6)
        judged("the last stamp itself, with no end of line", honest, rules_path, seals[8], True, place=9)
        judged("the stamp of the empty log says nothing, and is held by every log", anew, rules_path, b"0" * 64, True, place=0)
        judged("a log written anew by the rules", anew, rules_path, seals[2] + b"\n" + seals[5] + b"\n", False, "(line 2): it was cut or written anew since", 0)
        judged("a file that holds none", honest, rules_path, b" \n\n", False, "holds none")
        judged("a stamp cut short", honest, rules_path, seals[2] + b"\n" + seals[5][:40] + b"\n", False, "line 2 of the kept stamps does not start with a stamp")
        judged("a stamp in capitals", honest, rules_path, seals[2].upper(), False, "line 1 of the kept stamps does not start with a stamp")
        judged("a stamp with a character too many", honest, rules_path, seals[2] + b"0", False, "line 1 of the kept stamps does not start with a stamp")
        # the same in several files: the stamps are in the first and the second file, not in the newest
        long, other = write(os.path.join(tmp, "c"), [1, 900, 3, 4], limit=4), write(os.path.join(tmp, "d"), [1, 9, 3, 4], limit=4)
        files = [[link["seal"].encode() for link in part] for part in keeper.parts(long)]
        both = files[0][3] + b"\n" + files[1][1] + b"\n"
        judged("in the older files of a log in several files", long, rules_path, both, True, place=len(files[0]) + 2)
        judged("a log in several files written anew by the rules", other, rules_path, both, False, "(line 1): it was cut or written anew since", 0)

        # verify.sh, and the command that keeps the stamps
        with open(kept, "wb") as fh:
            fh.write(seals[5] + b"\n")
        back = os.path.join(tmp, "back.json")
        with open(back, "w") as fh:
            json.dump(resealed([link["entry"] for link in keeper.load(honest)[:6]]), fh)
        for name, log, options, code, says in [
                ("a log written anew is verified without a stamp (the known limit)", anew, [], 0, "no --head given"),
                ("and refused with one kept earlier", anew, ["--kept", kept], 1, "refused by {}: the log does not hold the stamp"),
                ("the honest log, gone on since, is refused with that stamp as --head", honest, ["--head", seals[5].decode()], 1, "records are missing or added"),
                ("and verified with it as --kept", honest, ["--kept", kept], 0, "the last of them at record 6 (this cannot show whether records after that one, 3 here,"),
                ("the same log cut back to that stamp is verified, and the verdict says what it cannot show", back, ["--kept", kept], 0, "at record 6 (this cannot show whether records after that one, 0 here, were changed or cut off since)"),
                ("and with the last stamp as well", honest, ["--kept", kept, "--head", seals[8].decode()], 0, "the last of them at record 6\n")]:
            r = subprocess.run([os.path.join(ROOT, "verify", "verify.sh"), log, rules_path] + options, capture_output=True, text=True)
            ran = [json.loads(line)["checker"] for line in r.stdout.splitlines() if line.startswith("{")]
            results.append(r.returncode == code and set(checkers) <= set(ran) and says.format(", ".join(ran)) in r.stdout)
            print(("ok   " if results[-1] else "FAIL ") + f"verify.sh: {name}" + ("" if results[-1] else f"\n     exit {r.returncode}: {r.stdout[-300:]}"))
        os.remove(kept)
        live = write(os.path.join(tmp, "live"), [1, 900])
        keep("a file of stamps that is not there is not taken for a first time", [live, rules_path, kept], 1, "there is no")
        keep("the first stamp", [live, rules_path, kept, "--new"], 0, "kept: 6 records")
        keep("--new a second time", [live, rules_path, kept, "--new"], 1, "is there already")
        keep("the same log again", [live, rules_path, kept], 0, "nothing new: 6 records")
        keeper.request(live, rules, "agent:a", "one more", "notes")
        keep("the log has gone on", [live, rules_path, kept], 0, "kept: 7 records")
        with open(kept) as fh:
            held = fh.read()
        shutil.copyfile(anew, live)
        keep("the log was written anew", [live, rules_path, kept], 1, "it was cut or written anew since")
        os.remove(live)
        os.mkfifo(live)
        keep("a pipe put in the place of the log does not hold it up", [live, rules_path, kept], 1, "is not a plain file")
        with open(kept) as fh:
            same = fh.read() == held and [line.split()[1] for line in held.splitlines()] == ["6", "7"]
        results.append(same)
        print(("ok   " if same else "FAIL ") + "keep.py: two stamps are kept, and a refusal adds none")


kept_stamps()

print(f"{sum(results)}/{len(results)} checks passed")
sys.exit(0 if all(results) else 1)
