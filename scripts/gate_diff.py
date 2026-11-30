"""Compare the gate's code with its Lean definition, on random cases.

The theorems about the gate (proofs/lean/Uncode/Level3.lean) are about `Uncode.L3.step`. This runs
that very definition, through Lean's interpreter (proofs/lean/diff/GateDiff.lean), and the gate in
Python, TypeScript, Go, Rust and lunna (the first 1000 cases: its interpreter is slow) on the same cases, and checks that every event is accepted or refused
alike and leaves the request in the same state. Not a proof that the code is right: a check that
the code and the definition the proofs are about agree, on every case tried.

    python3 scripts/gate_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case: a rule (whether it needs approval, from how many, who may approve, whether it needs a
passing check, who may check) and up to 10 events by actors 0 to 3; actor 0 asked.
"""
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
ACTORS = [0, 1, 2, 3]
LUNNA_CASES = int(os.environ.get("GATE_DIFF_LUNNA", "1000"))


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
    return "%d %d %d %s %s ; %s" % (c["needs"], c["need"], c["check"], fmt(c["may"]), fmt(c["may_check"]), " ".join(c["events"]))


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
    return {"r": rule}


def run_python(cases):
    sys.path.insert(0, os.path.join(ROOT, "implementations", "python"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate_for_diff", os.path.join(ROOT, "implementations", "python", "level-3", "gate", "__init__.py"))
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    kinds = {"a": "approval", "d": "denial", "c": "check", "s": "start", "o": "done", "f": "failure"}
    answers = []
    for c in cases:
        rules = rules_of(c)
        when = lambda i: "2026-11-28T10:%02d:%02dZ" % (i // 60, i % 60)
        log = gate.request(rules, (), "p0", "act", "r", when(0))
        rid = gate._chain.head(log)
        out = []
        for i, e in enumerate(c["events"], 1):
            detail = {"kind": kinds[e[0]], "ref": rid}
            actor = int(e[1:].rstrip("+-"))
            if e[0] == "c":
                detail["passed"], detail["evidence"] = e.endswith("+"), None
            try:
                log = gate._put(rules, log, gate._record.make("p%d" % actor, e[0], "r", when(i), detail))
                out.append("y:" + gate.status(rules, log, rid))
            except ValueError:
                out.append("n")
        answers.append(out)
    return answers


def run_rust(cases):
    rust = os.path.join(ROOT, "implementations", "rust")
    build = subprocess.run(["cargo", "build", "-q", "--example", "gate_diff", "-p", "uncode-level3"], cwd=rust,
                           capture_output=True, text=True, timeout=1800)
    if build.returncode != 0:
        sys.exit("the Rust driver did not build:\n" + build.stderr[-2000:])
    out = subprocess.run([os.path.join(rust, "target", "debug", "examples", "gate_diff")], input="".join(lean_line(c) + "\n" for c in cases),
                         capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("the Rust driver failed:\n" + out.stderr[-2000:])
    return [l.split(" ") if l else [] for l in out.stdout.split("\n")[:len(cases)]]


def run_lunna(cases):
    """The lunna gate, run by the lunna interpreter, the way the TypeScript driver runs its gate."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_gd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    sys.setrecursionlimit(100000)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-3", "gate.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    kinds = {"a": "approval", "d": "denial", "c": "check", "s": "start", "o": "done", "f": "failure"}
    when = lambda i: "2026-11-28T10:%02d:%02dZ" % (i // 60, i % 60)
    answers = []
    for c in cases:
        rules = {"r": {k: (tuple(v) if isinstance(v, list) else v) for k, v in rules_of(c)["r"].items()}}
        lunna.STEPS[0] = 0
        log = fn("request")(rules, (), "p0", "act", "r", when(0), None)
        rid = fn("head")(log)
        out = []
        for i, e in enumerate(c["events"], 1):
            detail = {"kind": kinds[e[0]], "ref": rid}
            if e[0] == "c":
                detail["passed"], detail["evidence"] = e.endswith("+"), None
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
    data = json.dumps([{"rules": rules_of(c), "events": c["events"]} for c in cases])
    out = subprocess.run(cmd, cwd=cwd, input=data, capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261128
    rng = random.Random(seed)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(cases, ["npx", "tsx", os.path.join(ROOT, "scripts", "gate_diff_ts.ts")], ROOT)
    if shutil.which("go"):
        langs["go"] = run_other(cases, ["go", "run", "."], os.path.join(ROOT, "scripts", "gate_diff_go"))
    if shutil.which("cargo"):
        langs["rust"] = run_rust(cases)
    few = min(n, LUNNA_CASES)  # the lunna interpreter is slow: the first cases only
    langs["lunna"] = run_lunna(cases[:few])
    events = sum(len(c["events"]) for c in cases)
    bad = 0
    for lang, got in langs.items():
        m = len(got)
        diffs = [i for i in range(m) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d events)" % (lang, m - len(diffs), m, sum(len(c["events"]) for c in cases[:m])))
        for i in diffs[:5]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
