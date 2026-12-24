"""Compare the gate's code with its Lean definition, on random cases.

The theorems about the gate (proofs/lean/Uncode/Level3.lean) are about `Uncode.L3.step`. This runs
that very definition, through Lean's interpreter (proofs/lean/diff/GateDiff.lean), and the gate in
Python, TypeScript, Go, Rust and lunna (the first 1000 cases: its interpreter is slow) on the same cases, and checks that every event is accepted or refused
alike and leaves the request in the same state. Not a proof that the code is right: a check that
the code and the definition the proofs are about agree, on every case tried.

    python3 scripts/gate_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present
    python3 scripts/gate_diff.py [cases] [seed] --keys the same with keys (13 Dec 2026, signed requests)

A case: a rule (whether it needs approval, from how many, who may approve, whether it needs a
passing check, who may check) and up to 10 events by actors 0 to 3; actor 0 asked.

With --keys the rule also lists a key for the asker (`askers`) and for every actor (`keys`); one of
three keys each, so some actors hold the asker's key. The request and every approval, denial and
check carry the signature of their author, made here once and handed to every language. The Lean
side is then `Uncode.L3.stepKeyed`, the definition the nine theorems of 13 Dec 2026 are about: a
decision made with the asker's key is refused whatever name it comes under. What this does not
try: a wrong or missing signature (the model has no signatures to be wrong; the tests of each
language and verify/selftest.py do that).
"""
import json
import os
import random
import shutil
import subprocess
import sys

from diff_common import rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
ACTORS = [0, 1, 2, 3]
LUNNA_CASES = int(os.environ.get("GATE_DIFF_LUNNA", "1000"))
LUNNA_KEYED = int(os.environ.get("GATE_DIFF_LUNNA_KEYED", "8"))  # it checks each signature in its interpreter
SECRETS = ["%02x" % n * 32 for n in (0x41, 0x42, 0x43)]  # test keys, used nowhere else
KINDS = {"a": "approval", "d": "denial", "c": "check", "s": "start", "o": "done", "f": "failure"}
GENESIS = "0" * 64


def when(i):
    return "2026-11-28T10:%02d:%02dZ" % (i // 60, i % 60)


def python_brick(level, name):
    import importlib.util
    sys.path.insert(0, os.path.join(ROOT, "implementations", "python"))
    spec = importlib.util.spec_from_file_location(name + "_for_gate_diff", os.path.join(ROOT, "implementations", "python", "level-%d" % level, name, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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
        a = int(e[1:].rstrip("+-"))
        if e[0] in "ad":
            c["sigs"].append(sign.sign(gate.approval_message(KINDS[e[0]], rid, "p%d" % a, when(i)), secret(a)))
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
    for _ in range(rng.randint(1, 10)):
        k, a = rng.choice(kinds), rng.choice(ACTORS)
        events.append(("c%d%s" % (a, rng.choice("+-"))) if k == "c" else "%s%d" % (k, a))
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


def run_lean(cases):
    text = "".join(lean_line(c) + "\n" for c in cases)
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/GateDiff.lean"], cwd=LEAN, input=text,
                         capture_output=True, text=True, timeout=1800)
    lines = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(lines) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [l.split(" ") for l in lines]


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
            actor = int(e[1:].rstrip("+-"))
            if e[0] == "c":
                detail["passed"], detail["evidence"] = e.endswith("+"), None
            if c.get("sigs") and c["sigs"][i - 1]:
                detail["sig"] = c["sigs"][i - 1]
            try:
                log = gate._put(rules, log, gate._record.make("p%d" % actor, e[0], "r", when(i), detail))
                out.append("y:" + gate.status(rules, log, rid))
            except ValueError:
                out.append("n")
        answers.append(out)
    return answers


def run_rust(cases):
    printed = rust_example("uncode-level3", "gate_diff", "".join(rust_line(c) + "\n" for c in cases), release=any("public" in c for c in cases))
    return [l.split(" ") if l else [] for l in printed.split("\n")[:len(cases)]]


def run_lunna(cases):
    """The lunna gate, run by the lunna interpreter, the way the TypeScript driver runs its gate."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_gd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    sys.setrecursionlimit(100000)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-3", "gate.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    kinds = KINDS
    answers = []
    for c in cases:
        rules = {"r": {k: (tuple(v) if isinstance(v, list) else v) for k, v in rules_of(c)["r"].items()}}
        lunna.STEPS[0] = 0
        if "sig" in c:
            log = fn("request_signed")(rules, (), "p0", "act", "r", when(0), None, c["sig"])
        else:
            log = fn("request")(rules, (), "p0", "act", "r", when(0), None)
        rid = fn("head")(log)
        out = []
        for i, e in enumerate(c["events"], 1):
            detail = {"kind": kinds[e[0]], "ref": rid}
            if e[0] == "c":
                detail["passed"], detail["evidence"] = e.endswith("+"), None
            if c.get("sigs") and c["sigs"][i - 1]:
                detail["sig"] = c["sigs"][i - 1]
            lunna.STEPS[0] = 0
            try:
                nxt = fn("add")(log, fn("make")("p" + e[1:].rstrip("+-"), e[0], "r", when(i), detail))
                if fn("audit")(rules, nxt)["ok"] is not True:
                    out.append("n")
                    continue
                log = nxt
                out.append("y:" + fn("status")(rules, log, rid))
            except lunna.LunnaError:
                out.append("n")
        answers.append(out)
    return answers


def run_other(cases, cmd, cwd):
    data = json.dumps([{"rules": rules_of(c), "events": c["events"], "sig": c.get("sig"), "sigs": c.get("sigs")} for c in cases])
    out = subprocess.run(cmd, cwd=cwd, input=data, capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    keyed = "--keys" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--keys"]
    n = int(args[0]) if args else 3000
    seed = int(args[1]) if len(args) > 1 else 20261128
    rng = random.Random(seed)
    gate = python_brick(3, "gate")
    cases = [some_case(rng) for _ in range(n)]
    if keyed:
        cases = [with_keys(c, rng, gate) for c in cases]
    lean = run_lean(cases)
    langs = {"python": run_python(cases, gate)}
    if shutil.which("node"):
        langs["typescript"] = run_other(cases, ["npx", "tsx", os.path.join(ROOT, "scripts", "gate_diff_ts.ts")], ROOT)
    if shutil.which("go"):
        langs["go"] = run_other(cases, ["go", "run", "."], os.path.join(ROOT, "scripts", "gate_diff_go"))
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
