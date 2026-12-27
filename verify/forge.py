#!/usr/bin/env python3
"""Forge at random, and hold the checkers to one another: the three, and the Lean one where it is built.

usage: verify/forge.py [first seed] [how many logs]

Each seed gives one log, written by the Python keeper under rules drawn at random (approvals, checks,
keys, askers, stamps, the name of the log, one file or several); in three of ten two names have one key.
The log as written must be accepted by all. Then it is forged as a tamperer would who can compute every
seal again, and half the time holds every key and signs again: records dropped, doubled, swapped or
changed, a second person made to decide, or the rules changed. The checkers may accept or refuse what
comes out, but they must say the same: the verdict, the reason, the place, the head and the counts. One
difference is allowed: Go refuses a whole rules file it cannot read, where the others refuse the rule
when a record needs it.
And of a carry record that is not right the Lean checker says that and no more, where the others say
what is wrong with it, or name a record after it that does not follow from it.

A pass says that they agree on these logs, not that they are right.
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *path.split("/")))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


checker = load("verify/verify.py", "uncode_forge_verify")
keeper = load("implementations/python/level-4/keeper/__init__.py", "uncode_forge_keeper")
checker.brick = lambda level, name: keeper  # loaded once
gate, chain, sign = keeper.gate, keeper._chain, keeper.gate._signature
WHO = ["agent:a", "agent:b", "person:ana", "person:ben", "person:cho"]
OWN = {who: ("%02x" % (17 + i)) * 32 for i, who in enumerate(WHO)}
PUBLIC = {secret: sign.public_key(secret) for secret in OWN.values()}
SECRET, KEY, PAIR = {}, {}, []  # of one log: see hand_out
ODD = [None, True, False, 0, 1, 2, 2.0, 1.5, -1, 2**53, "", "person:ana", [], ["person:ana"], [None], {}, {"person:ana": None}]
NAMES = ["approval", "approvers", "needs", "keys", "check", "checkers", "askers", "stamped", "log"]
LOGS = ["payments-2026", "payments-2027"]
LEAN = os.path.join(ROOT, "verify", "lean", ".lake", "build", "bin", "uncode-verify")


def alike(python, other):
    """Whether another checker says what the Python one says, word for word but for the Lean one on a carry record."""
    unsaid = {"checker"} | ({"reason", "at"} if other["reason"].startswith("the carry record is not the one the file before it gives (in ") else set())
    return {k: v for k, v in python.items() if k not in unsaid} == {k: v for k, v in other.items() if k not in unsaid}


def hand_out(r):
    """The keys of one log: everyone has one, and in three logs of ten two names have the same."""
    SECRET.update(OWN)
    PAIR[:] = r.sample(WHO, 2) if r.random() < 0.3 else []
    if PAIR:
        SECRET[PAIR[0]] = SECRET[PAIR[1]]
    KEY.update({who: PUBLIC[secret] for who, secret in SECRET.items()})


def at(n):
    return "2026-12-01T10:%02d:%02dZ" % (n // 60, n % 60)


def a_rule(r, log=None):
    if PAIR:  # a rule under which the one key could count for two people
        return {"approval": True, "needs": r.choice([1, 2]), "keys": dict(KEY), "askers": dict(KEY)}
    rule = {"approval": r.random() < 0.6}
    for name, chance, value in (
            ("check", 0.4, lambda: r.random() < 0.8), ("approvers", 0.5, lambda: r.sample(WHO, r.randint(1, 4))),
            ("checkers", 0.3, lambda: r.sample(WHO, r.randint(1, 3))), ("needs", 0.4, lambda: r.choice([1, 2, 2, 3])),
            ("keys", 0.4, lambda: {who: KEY[who] for who in r.sample(WHO, 4)}), ("askers", 0.3, lambda: {who: KEY[who] for who in r.sample(WHO, 3)}),
            ("stamped", 0.35, lambda: True)):
        if r.random() < chance:
            rule[name] = value()
    # who may approve is refused where nothing waits for approval, and who may check where nothing is checked
    for name, of in (("approvers", "approval"), ("needs", "approval"), ("checkers", "check")):
        if not rule.get(of):
            rule.pop(name, None)
    if log and rule.get("stamped"):
        rule["log"] = log
    return rule


def some_data(r):
    any_number = r.uniform(-9, 9) * 10.0 ** r.randint(-320, 14)  # written out and read back by every checker, down to the smallest
    return r.choice([None, 1.5, [any_number, chr(r.randrange(1, 0xD800)), chr(r.randrange(0x10000, 0x110000))], "\ufffd", {"key": "k", "n": r.randint(0, 2)}, {"machine": "m", "event": "go"}, [1, {"__proto__": 2}]])


def a_log(r, path):
    """A log as the keeper writes it: what a rule refuses is not in it."""
    log = r.choice([None] + LOGS)  # the stamped rules of one log name that log, or none
    rules = {name: a_rule(r, log) for name in r.sample(["pay", "note", "__proto__"], r.randint(1, 3))}
    keeper.init(path, r.choice([None, 3, 4, 6]))
    asked, now, ends = {}, 0, {}
    for _ in range(r.randint(2, 11)):
        now, step = now + r.randint(0, 5), r.random()
        with contextlib.suppress(keeper.KeeperError, ValueError):
            if step < 0.35 or not asked:
                who, rule = r.choice(WHO), r.choice(list(rules))
                asked[keeper.request(path, rules, who, "do it", rule, some_data(r), at=at(now), secret=SECRET[who] if rules[rule].get("askers") else None)] = rule
                continue
            rid = r.choice(list(asked))
            who = r.choice(WHO)
            secret = SECRET[who] if rules[asked[rid]].get("keys") else None
            if step < 0.65:
                kind = "approve" if r.random() < 0.85 else "deny"
                end = now + r.randint(0, 6) if kind == "approve" and r.random() < 0.5 else None  # (27 Dec 2026) half of the yeses end
                keeper.answer(path, rules, kind, rid, who, secret=secret, at=at(now), until=None if end is None else at(end))
                ends[rid] = end
            elif step < 0.78:
                keeper.check(path, rules, rid, who, lambda q: (r.random() < 0.8, some_data(r)), secret=secret, at=at(now))
            else:
                if ends.get(rid) is not None:  # just then, or just too late
                    now = max(now, ends[rid] + r.randint(0, 1))
                keeper.act(path, rules, rid, lambda q: some_data(r), at=at(now))
    return rules


def sign_again(entry, after):
    """Sign a changed record as the one it names would, at its new place."""
    who, when, d = entry["who"], entry["when"], entry["detail"]
    if d.get("kind") == "request":
        message = gate.request_message(after, who, entry["what"], entry["rule"], when, d.get("data"), d.get("stamp"))
    elif d.get("kind") == "check":
        message = gate.check_message(d.get("ref"), who, when, d.get("passed"), d.get("evidence"))
    else:
        message = gate.approval_message(d.get("kind"), d.get("ref"), who, when, d.get("until") if d.get("kind") == "approval" else None)
    d["sig"] = sign.sign(message, SECRET[who])


def forge_records(r, path, rules):
    """Change the records of one file and seal it again; a ref follows its request to the new seal."""
    files = [path] + [f"{path}.{n}" for n in range(1, 20) if os.path.exists(f"{path}.{n}")]
    name = r.choice(files)
    with open(name, encoding="utf-8") as fh:
        stored = json.load(fh)
    part = next(name for name in ("log", "rolled", "goes_on") if name in stored)
    entries = [(copy.deepcopy(link["entry"]), link["seal"]) for link in stored[part]]
    for _ in range(r.choice([1, 1, 2])):
        if not entries:
            break
        i, what = r.randrange(len(entries)), r.randrange(15)
        decided = [i for i, (entry, _seal) in enumerate(entries) if entry["detail"].get("kind") in ("approval", "denial", "check")]
        if what == 14 and decided:  # the end of a yes, moved, taken away or put there
            entries[r.choice(decided)][0]["detail"]["until"] = r.choice([at(0), at(r.randint(0, 40)), at(3599), None, "", 7, "2026-12-01T10:00:00z"])
            continue
        if what > 9 and decided:  # someone else decides too, just before or after
            i = r.choice(decided)
            twin = copy.deepcopy(entries[i])
            twin[0]["who"] = r.choice(PAIR or WHO)
            entries.insert(i + r.randrange(2), twin)
            continue
        entry, _seal = entries[i]
        detail = entry["detail"]
        if what == 0:
            entries.pop(i)
        elif what == 1:
            entries.insert(r.randint(0, len(entries)), copy.deepcopy(entries[i]))
        elif what == 2:
            j = r.randrange(len(entries))
            entries[i], entries[j] = entries[j], entries[i]
        elif what == 3:
            entry["who"] = r.choice(WHO + ["agent:z"])
        elif what == 4:
            entry["when"] = r.choice([at(0), at(3599), "2026-12-01T10:00:00z"])
        elif what == 5:
            entry["rule"] = r.choice(list(rules) + ["nope"])
        elif what == 6:
            detail["kind"] = r.choice(["approval", "denial", "check", "start", "done", "failure", "request", "carry"])
        elif what == 7:
            detail.pop(r.choice(list(detail)))
        elif what == 8 and isinstance(detail.get("sig"), str) and len(detail["sig"]) == 128:  # the same signature with its number written a second way
            detail["sig"] = detail["sig"][:64] + (int.from_bytes(bytes.fromhex(detail["sig"][64:]), "little") + sign._L).to_bytes(32, "little").hex()
        else:
            known = r.choice(list(detail))
            detail[known] = r.choice(ODD + ["0" * 64, entries[0][1]])
    log, moved, keys = (), {}, r.random() < 0.5
    for entry, old in entries:
        detail = entry["detail"]
        if isinstance(detail.get("ref"), str):
            detail["ref"] = moved.get(detail["ref"], detail["ref"])
        if keys and "sig" in detail and entry["who"] in SECRET:
            sign_again(entry, chain.head(log))
        log = chain.append(log, entry)
        moved[old] = chain.head(log)
    with open(name, "w", encoding="utf-8") as fh:
        json.dump(dict(stored, **{part: log, "head": chain.head(log)}), fh)


def forge_rules(r, rules):
    rules = copy.deepcopy(rules)
    name, what = r.choice(list(rules)), r.random()
    if what < 0.1:
        rules[name] = r.choice(ODD)
    elif what < 0.6:
        rules[name][r.choice(NAMES)] = r.choice(ODD)
    elif what < 0.7:  # the rules of another log, or of none
        for rule in rules.values():
            if rule.get("stamped"):
                rule["log"] = r.choice(LOGS + [None, "", "payments-2026\ud800"])
    elif what < 0.8:
        known = r.choice(list(rules[name]))
        rules[name][known.capitalize()] = rules[name][known]
    else:
        rules[name] = a_rule(r, r.choice([None] + LOGS))
    return rules


def by_python(path, rules_path):
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        checker.main([path, rules_path])
    return json.loads(said.getvalue())


def main(first=1, count=40):
    cases, bad = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        go = os.path.join(tmp, "go-checker")
        subprocess.run(["go", "build", "-o", go, "."], cwd=os.path.join(ROOT, "verify", "go"), check=True)
        for seed in range(first, first + count):
            hand_out(random.Random(seed))
            r = random.Random(seed)
            for kind in ("as written", "records", "rules"):
                folder = os.path.join(tmp, f"{seed}-{kind[:2]}")
                os.mkdir(folder)
                path, rules_path = os.path.join(folder, "log.json"), os.path.join(folder, "rules.json")
                rules = a_log(random.Random(seed), path)
                if kind == "records":
                    forge_records(r, path, rules)
                with open(rules_path, "w") as fh:
                    json.dump(forge_rules(r, rules) if kind == "rules" else rules, fh)
                cases.append((seed, kind, path, rules_path))
        said = subprocess.run(["npx", "tsx", os.path.join(ROOT, "verify", "verify.ts"), "--each"], cwd=ROOT, capture_output=True, text=True,
                              input="".join(f"{path}\t{rules_path}\n" for _, _, path, rules_path in cases))
        by_typescript = [json.loads(line) for line in said.stdout.splitlines()]
        if len(by_typescript) != len(cases):
            print(f"FAIL the TypeScript checker gave {len(by_typescript)} verdicts on {len(cases)} logs\n{said.stderr[-500:]}")
            return 1
        accepted = 0
        for (seed, kind, path, rules_path), typescript in zip(cases, by_typescript):
            told = [by_python(path, rules_path), typescript] + [
                json.loads(subprocess.run([one, path, rules_path], capture_output=True, text=True).stdout) for one in [go, LEAN] if os.path.exists(one)]
            unread = kind == "rules" and "cannot read rules from" in told[2]["reason"]
            if any(not alike(told[0], one) for one in told if not (unread and one is told[2])) or (kind == "as written" and not told[0]["ok"]):
                bad += 1
                print(f"FAIL seed {seed}, {kind}: " + "; ".join(f"{one['checker']} {'accepts' if one['ok'] else 'refuses'} ({one['reason']})" for one in told)
                      + f" {json.dumps(told)}")
            accepted += told[0]["ok"]
    print(f"{len(cases) - bad}/{len(cases)} logs read alike by {', '.join(one['checker'] for one in told)} ({accepted} accepted, seeds {first} to {first + count - 1})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*(int(n) for n in sys.argv[1:3])))
