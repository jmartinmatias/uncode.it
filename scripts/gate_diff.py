"""Compare the gate's code with its Lean definition, on random cases.

The theorems about the gate (proofs/lean/Uncode/Level3.lean) are about `Uncode.L3.step`, and since
27 Dec 2026, when an approval may have an end, about `stepHeld`, that step after the approvals that are over
were taken out. This runs
that very definition, through Lean's interpreter (proofs/lean/diff/GateDiff.lean), and the gate in
Python, TypeScript, Go, Rust and lunna (the first 1000 cases: its interpreter is slow) on the same cases, and checks that every event is accepted or refused
alike and leaves the request in the same state. Not a proof that the code is right: a check that
the code and the definition the proofs are about agree, on every case tried.

    python3 scripts/gate_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present
    python3 scripts/gate_diff.py [cases] [seed] --keys the same with keys (13 Dec 2026, signed requests)

A case: a rule (whether it needs approval, from how many, who may approve, whether it needs a
passing check, who may check) and up to 10 events by actors 0 to 3, a second apart; actor 0 asked.
About half of the approvals have an end, which comes from none to three seconds later. After the events the
request is told as it stands a second later, with the approvals that still count and their ends.

With --keys the rule also lists a key for the asker (`askers`) and for every actor (`keys`); one of
three keys each, so some actors hold the asker's key. The request and every approval, denial and
check carry the signature of their author, made here once and handed to every language. The Lean
side then compares keys too (`Uncode.L3.stepKeyed`), as the nine theorems of 13 Dec 2026 have it: a
decision made with the asker's key is refused whatever name it comes under, and since 25 Dec 2026
so is an approval made with a key that has approved already. What this does not
try: a wrong or missing signature (the model has no signatures to be wrong; the tests of each
language and verify/selftest.py do that). Nor stamped rules, so not a rule that names its log
(`stamped`, 24 Dec 2026; `log`, 25 Dec 2026): the definition run here knows no stamp, and those
fields are compared by the fixed values in the tests of each language and by verify/selftest.py.
"""
import os
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, rust_rows

ACTORS = [0, 1, 2, 3]
LUNNA_CASES = int(os.environ.get("GATE_DIFF_LUNNA", "1000"))
LUNNA_KEYED = int(os.environ.get("GATE_DIFF_LUNNA_KEYED", "8"))  # it checks each signature in its interpreter
SECRETS = ["%02x" % n * 32 for n in (0x41, 0x42, 0x43)]  # test keys, used nowhere else
KINDS = {"a": "approval", "d": "denial", "c": "check", "s": "start", "o": "done", "f": "failure"}
WORDS = {"a": "approve", "d": "deny", "c": "check", "s": "start", "o": "done", "f": "fail"}  # what such a record says it is
GENESIS = "0" * 64


def when(i):
    return "2026-11-28T10:%02d:%02dZ" % (i // 60, i % 60)


def parts(e):
    """The actor of an event, and the end of an approval that has one."""
    a, _, end = e[1:].rstrip("+-").partition("@")
    return int(a), when(int(end)) if end else None


def told(rows):
    """The request as `requests` gives it, in the words of the Lean side."""
    q = rows[0]
    second = lambda end: str(int(end[14:16]) * 60 + int(end[17:19]))
    ends = q.get("until") or [None] * len(q["approvals"])
    return "=%s:%s" % (q["status"], ",".join(a[1:] + ("@" + second(end) if end else "") for a, end in zip(q["approvals"], ends)))


def with_keys(c, rng, gate):
    """Give every actor one of three keys and sign the request and each decision as its author."""
    sign = gate._signature
    c["key_of"] = [0] + [rng.randrange(3) for _ in ACTORS[1:]]
    c["public"] = [sign.public_key(SECRETS[k]) for k in c["key_of"]]
    secret = lambda a: SECRETS[c["key_of"][a]]
    c["sig"] = sign.sign(gate.request_message(GENESIS, "p0", "act", "r", when(0), None), secret(0))
    rid = gate._chain.head(gate.request(rules_of(c), (), "p0", "act", "r", when(0), None, c["sig"]))
    c["sigs"] = []
    for i, e in enumerate(c["events"], 1):
        a, end = parts(e)
        if e[0] in "ad":
            c["sigs"].append(sign.sign(gate.approval_message(KINDS[e[0]], rid, "p%d" % a, when(i), end), secret(a)))
        elif e[0] == "c":
            c["sigs"].append(sign.sign(gate.check_message(rid, "p%d" % a, when(i), e.endswith("+"), None), secret(a)))
        else:
            c["sigs"].append(None)
    return c


def some_case(rng):
    needs, check = rng.random() < 0.7, rng.random() < 0.35
    def who_may():
        if rng.random() < 0.3:
            return "*"
        return sorted(rng.sample(ACTORS, rng.randint(1, 4)))
    may = who_may()
    others = 3 if may == "*" else len([a for a in may if a != 0])
    if needs and others == 0:
        may, others = [1], 1
    need = rng.randint(1, max(1, min(3, others))) if needs else 1
    may_check = who_may()
    kinds = "a" * 4 + "d" + "c" * (3 if check else 1) + "s" * 2 + "o" * 2 + "f"
    events = []
    for i in range(1, rng.randint(1, 10) + 1):
        k, a = rng.choice(kinds), rng.choice(ACTORS)
        end = "@%d" % (i + rng.randint(0, 3)) if k == "a" and rng.random() < 0.5 else ""
        events.append(("c%d%s" % (a, rng.choice("+-"))) if k == "c" else "%s%d%s" % (k, a, end))
    return {"needs": needs, "need": need, "check": check, "may": may, "may_check": may_check, "events": events}


def lean_line(c):
    fmt = lambda xs: "*" if xs == "*" else ",".join(map(str, xs))
    keys = (" " + ",".join(c["public"])) if "public" in c else ""
    return "%d %d %d %s %s%s ; %s" % (c["needs"], c["need"], c["check"], fmt(c["may"]), fmt(c["may_check"]), keys, " ".join(c["events"]))


def rust_line(c):
    """The Lean line, and for a case with keys the signatures after it: the request's, then one per event, "-" for none."""
    if "public" not in c:
        return lean_line(c)
    return lean_line(c) + " ; " + " ".join([c["sig"]] + [s or "-" for s in c["sigs"]])


def rules_of(c):
    rule = {"approval": c["needs"], "needs": c["need"], "check": c["check"]}
    if c["may"] != "*":
        rule["approvers"] = ["p%d" % a for a in c["may"]]
    if c["may_check"] != "*":
        rule["checkers"] = ["p%d" % a for a in c["may_check"]]
    if "public" in c:
        rule["askers"] = {"p0": c["public"][0]}
        rule["keys"] = {"p%d" % a: c["public"][a] for a in ACTORS}
    return {"r": rule}


def run_python(cases, gate):
    kinds = KINDS
    answers = []
    for c in cases:
        rules = rules_of(c)
        log = gate.request(rules, (), "p0", "act", "r", when(0), None, c.get("sig"))
        rid = gate._chain.head(log)
        out = []
        for i, e in enumerate(c["events"], 1):
            detail = {"kind": kinds[e[0]], "ref": rid}
            actor, end = parts(e)
            if end:
                detail["until"] = end
            if e[0] == "c":
                detail["passed"], detail["evidence"] = e.endswith("+"), None
            if c.get("sigs") and c["sigs"][i - 1]:
                detail["sig"] = c["sigs"][i - 1]
            try:
                log = gate._put(rules, log, gate._state(rules, log), gate._record.make("p%d" % actor, WORDS[e[0]], "r", when(i), detail))
                out.append("y:" + gate.status(rules, log, rid))
            except ValueError:
                out.append("n")
        answers.append(out + [told(gate.requests(rules, log, at=when(len(c["events"]) + 1)))])
    return answers


def run_rust(cases):
    rows = rust_rows(3, "gate", [rust_line(c) for c in cases], release=any("public" in c for c in cases))
    return [l.split(" ") if l else [] for l in rows]


def run_lunna(cases):
    """The lunna gate, run by the lunna interpreter, the way the TypeScript driver runs its gate."""
    fn = lunna_model(3, "gate")
    kinds = KINDS
    answers = []
    for c in cases:
        rules = {"r": {k: (tuple(v) if isinstance(v, list) else v) for k, v in rules_of(c)["r"].items()}}
        if "sig" in c:
            log = fn("request_signed")(rules, (), "p0", "act", "r", when(0), None, c["sig"])
        else:
            log = fn("request")(rules, (), "p0", "act", "r", when(0), None)
        rid = fn("head")(log)
        out = []
        for i, e in enumerate(c["events"], 1):
            detail = {"kind": kinds[e[0]], "ref": rid}
            actor, end = parts(e)
            if end:
                detail["until"] = end
            if e[0] == "c":
                detail["passed"], detail["evidence"] = e.endswith("+"), None
            if c.get("sigs") and c["sigs"][i - 1]:
                detail["sig"] = c["sigs"][i - 1]
            try:
                nxt = fn("add")(log, fn("make")("p%d" % actor, WORDS[e[0]], "r", when(i), detail))
                if fn("audit")(rules, nxt)["ok"] is not True:
                    out.append("n")
                    continue
                log = nxt
                out.append("y:" + fn("status")(rules, log, rid))
            except fn.lunna.LunnaError:
                out.append("n")
        answers.append(out + [told(fn("requests_at")(rules, log, when(len(c["events"]) + 1)))])
    return answers


def main():
    keyed = "--keys" in sys.argv
    n, rng = arguments(3000, 20261128)
    gate = python_brick(3, "gate")
    cases = [some_case(rng) for _ in range(n)]
    if keyed:
        cases = [with_keys(c, rng, gate) for c in cases]
    lean = [r.split(" ") for r in lean_rows("GateDiff", [lean_line(c) for c in cases])]
    payload = [{"rules": rules_of(c), "events": c["events"], "sig": c.get("sig"), "sigs": c.get("sigs")} for c in cases]
    langs = {"python": run_python(cases, gate), **other_languages("gate", payload)}
    if shutil.which("cargo"):
        langs["rust"] = run_rust(cases)
    few = min(n, LUNNA_KEYED if keyed else LUNNA_CASES)  # the lunna interpreter is slow: the first cases only
    langs["lunna"] = run_lunna(cases[:few])
    bad = 0
    for lang, got in langs.items():
        m = len(got)
        diffs = [i for i in range(m) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases%s agree with the Lean definition (%d events)" % (lang, m - len(diffs), m, " with keys" if keyed else "", sum(len(c["events"]) for c in cases[:m])))
        for i in diffs[:5]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
