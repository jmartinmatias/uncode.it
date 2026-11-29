"""Compare the state machine and the kept machine with their Lean definition, on random cases.

The state machine's theorems (proofs/lean/Uncode/Level3.lean) are about `Uncode.L3.mSend`, and the
kept machine's (Level5.lean) about the records that same definition leaves. This runs the
definition on one fixed table, through Lean's interpreter (proofs/lean/diff/MachineDiff.lean), and
the same table in Python, TypeScript and Go, twice in each: as a plain state machine, and as a kept
machine on a real log file, read again from the file before every event as after a restart. Every
event must be accepted or refused alike and leave the same state and the same context; the kept
machine's log must also hold exactly one record per accepted event.
Not a proof that the code is right: a check that the code and the definition agree, on every case tried.

    python3 scripts/machine_diff.py [cases] [seed]        needs lean on PATH; node and go when present

Go runs the entry step of the starting state when a machine is made; TypeScript and Python do not
(SPEC: "still different between languages"). So Go is compared with the definition started after
that step (n = 3, not 1); everything after it must agree all the same.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
EVENTS = ["START", "PING", "STEP", "FINISH", "CANCEL", "NOPE"]


def run_lean(cases, start):
    text = "".join("%d ; %s\n" % (start, " ".join(c)) for c in cases)
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/MachineDiff.lean"], cwd=LEAN, input=text,
                         capture_output=True, text=True, timeout=1800)
    lines = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(lines) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [l.split(" ") for l in lines]


def python_states():
    m = lambda n: n % 1000
    def put(f):
        return lambda c, *_: c.update(n=m(f(c["n"])))
    return {
        "idle": {"entry": put(lambda n: n + 2), "exit": put(lambda n: n * 2), "on": {
            "START": {"target": "busy", "guard": lambda c, p: c["n"] % 3 != 0, "action": put(lambda n: n + 3)},
            "PING": {"target": "idle", "action": put(lambda n: n + 1)}}},
        "busy": {"entry": put(lambda n: n + 5), "exit": put(lambda n: n * 3), "on": {
            "STEP": {"target": "busy", "guard": lambda c, p: c["n"] < 500, "action": put(lambda n: n + 7)},
            "FINISH": {"target": "done", "guard": lambda c, p: c["n"] % 2 == 0, "action": put(lambda n: n + 1)},
            "CANCEL": {"target": "idle"}}},
        "done": {"entry": put(lambda n: n + 11)},
    }


def run_python(cases, work):
    import importlib.util
    def load(name, rel):
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "implementations", "python", rel, "__init__.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    sm = load("sm_for_diff", "level-3/state-machine")
    km = load("km_for_diff", "level-5/kept-machine")
    plain, kept = [], []
    for i, c in enumerate(cases):
        m = sm.state_machine("idle", python_states(), {"n": 1})
        out = []
        for e in c:
            ok = bool(m.send(e))
            out.append("%s:%s:%d" % ("y" if ok else "n", m.state(), m.context()["n"]))
        plain.append(out)
        path = os.path.join(work, "py-%d.json" % i)
        km.keeper.init(path)
        out = []
        for e in c:
            k = km.kept_machine(path, {"free": {"approval": False}}, "agent:a", "m", "idle", python_states(), {"n": 1})
            ok = bool(k.send(e))
            out.append("%s:%s:%d:%d" % ("y" if ok else "n", k.state(), k.context()["n"], len(k.events())))
        kept.append(out)
    return plain, kept


def run_other(cases, cmd, cwd, work):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps({"work": work, "cases": cases}), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    got = json.loads(out.stdout)
    return got["plain"], got["kept"]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261129
    rng = random.Random(seed)
    cases = [[rng.choice(EVENTS) for _ in range(rng.randint(1, 12))] for _ in range(n)]
    lean = {1: run_lean(cases, 1), 3: run_lean(cases, 3)}
    work = tempfile.mkdtemp(prefix="machine-diff-")
    try:
        got = {}
        got["python"] = run_python(cases, work)
        if shutil.which("node"):
            got["typescript"] = run_other(cases, ["npx", "tsx", os.path.join(ROOT, "scripts", "machine_diff_ts.ts")], ROOT, work)
        if shutil.which("go"):
            got["go"] = run_other(cases, ["go", "run", "."], os.path.join(ROOT, "scripts", "machine_diff_go"), work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    events = sum(len(c) for c in cases)
    bad = 0
    for lang, (plain, kept) in got.items():
        want = lean[3 if lang == "go" else 1]
        # the kept machine also says how many records its log holds: one per accepted event (kmLog)
        want_kept = [[a + ":%d" % sum(x.startswith("y") for x in row[:j + 1]) for j, a in enumerate(row)] for row in want]
        for kind, answers, expect in (("state machine", plain, want), ("kept machine", kept, want_kept)):
            diffs = [i for i in range(n) if answers[i] != expect[i]]
            bad += len(diffs)
            print("%-10s %-13s %d of %d cases agree with the Lean definition (%d events)" % (lang, kind, n - len(diffs), n, events))
            for i in diffs[:4]:
                print("   events:", " ".join(cases[i]))
                print("   lean:  ", " ".join(expect[i]))
                print("   %s:" % lang, " ".join(answers[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
