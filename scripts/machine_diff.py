"""Compare the state machine and the kept machine with their Lean definition, on random cases.

The state machine's theorems (proofs/lean/Uncode/Level3.lean) are about `Uncode.L3.mSend`, and the
kept machine's (Level5.lean) about the records that same definition leaves. This runs the
definition on one fixed table, through Lean's interpreter (proofs/lean/diff/MachineDiff.lean), and
the same table in Python, TypeScript and Go, twice in each: as a plain state machine, and as a kept
machine on a real log file, read again from the file before every event as after a restart. Every
event must be accepted or refused alike and leave the same state and the same context; the kept
machine's log must also hold exactly one record per accepted event.
Rust and lunna run the same table too: their state machine is the brick itself, and their kept
machine is the model its rules are proved on (the log is a list in memory, read again before every
event; no file is written, which is the part left out for them).
Not a proof that the code is right: a check that the code and the definition agree, on every case tried.

    python3 scripts/machine_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A log in several files (7 Dec 2026). A third as many event lists again are run by the kept
machine on a log that goes on in a new file after 2 to 6 records, with another writer's records
between the events, so that the machine's last step is often one or more files back.
`kept_roll_step_is_the_step_on_the_whole_log` (Level5.lean) says a step on a rolled log is the
step on the whole log, so the answers wanted are the same; the log must also check out and must
have rolled. At the end of each case the carry record is looked at too (7 Dec 2026): the steps
it counts for the machine, with the steps done in the newest file, must be the steps the
definition accepted; its last step must be a step done in the file it names; and a kept machine
loaded afresh, which knows nothing but the files, must stand in the same state with the same
context. Python, TypeScript and Go are compared here (Go through scripts/machine_diff_go, which
checks its carry record itself; TypeScript through scripts/machine_diff_ts.ts). The Rust and
lunna models know no log in several files.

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

from diff_common import rust_example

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


def carry_holds(km, path, rules, state, context, steps):
    """Whether the carry record of the newest file counts the steps of the machine m of agent:a
    rightly and names a last step that is done in the file it names; and whether a kept machine
    loaded afresh stands where this one stands."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("km_cold_for_roll_diff", km.__file__)
    cold = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cold)
    again = cold.kept_machine(path, rules, "agent:a", "m", "idle", python_states(), {"n": 1})
    if (again.state(), again.context()) != (state, context):
        return False
    gate, parts = km.keeper.gate, km.keeper.parts(path)

    def done(log):
        return [q["id"] for q in gate.requests(rules, log)
                if q["who"] == "agent:a" and q["status"] == "done" and isinstance(q["data"], dict) and q["data"].get("machine") == "m"]
    carry = gate.carried(parts[-1]) or {"machines": {}}
    m = carry["machines"].get("agent:a", {}).get("m")
    if m is None:
        return len(done(parts[-1])) == steps and not any(done(log) for log in parts[:-1])
    return m["steps"] + len(done(parts[-1])) == steps and m["last"] in done(parts[m["file"] - 1]) \
        and not any(done(log) for log in parts[m["file"]:-1])


def run_python_roll(cases, limits, work):
    """The kept machine on a log that rolls over. Before every event another writer adds a finished
    request (three records), and the machine is made again from the files, as after a restart."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("km_for_roll_diff", os.path.join(ROOT, "implementations", "python", "level-5", "kept-machine", "__init__.py"))
    km = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(km)
    rules = {"free": {"approval": False}}
    kept = []
    for i, c in enumerate(cases):
        path = os.path.join(work, "py-roll-%d.json" % i)
        km.keeper.init(path, limit=limits[i])
        out = []
        for j, e in enumerate(c):
            if j % 2:
                rid = km.keeper.request(path, rules, "agent:b", "note", "free")
                km.keeper.act(path, rules, rid, lambda q: None)
            k = km.kept_machine(path, rules, "agent:a", "m", "idle", python_states(), {"n": 1})
            ok = bool(k.send(e, key="e%d" % j if j % 3 == 0 else None))
            if j % 3 == 0:  # the same event again under its key: not sent twice
                k.send(e, key="e%d" % j)
            out.append("%s:%s:%d:%d" % ("y" if ok else "n", k.state(), k.context()["n"], len(k.events())))
        good = km.keeper.audit(path, rules)["ok"] and carry_holds(km, path, rules, k.state(), k.context(), len(k.events()))
        out.append("|%s/%d" % ("ok" if good else "BAD", len(km.keeper.parts(path)) - 1))
        kept.append(out)
    return kept


ROLLERS = {"python": run_python_roll}  # TypeScript and Go are added below when they are there


def run_go_roll(cases, limits, work):
    """The same cases for the Go kept machine (scripts/machine_diff_go, with "limits")."""
    out = subprocess.run(["go", "run", "."], cwd=os.path.join(ROOT, "scripts", "machine_diff_go"),
                         input=json.dumps({"work": work, "cases": cases, "limits": limits}), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("go run . (rolled) failed:\n%s" % (out.stdout + out.stderr)[-2000:])
    return json.loads(out.stdout)


if shutil.which("go"):
    ROLLERS["go"] = run_go_roll
ROLL_START = {"go": 3}  # Go runs the entry step of the starting state when a machine is made (see the top of this file)


LUNNA_TABLE = """{arrows: [
  arrow("idle", "START", "busy", n => n % 3 != 0, n => (n + 3) % 1000),
  arrow("idle", "PING", "idle", n => true, n => (n + 1) % 1000),
  arrow("busy", "STEP", "busy", n => n < 500, n => (n + 7) % 1000),
  arrow("busy", "FINISH", "done", n => n % 2 == 0, n => (n + 1) % 1000),
  arrow("busy", "CANCEL", "idle", n => true, n => n)],
 entry: (s, n) => if s == "idle" then (n + 2) % 1000 else if s == "busy" then (n + 5) % 1000 else (n + 11) % 1000,
 exit: (s, n) => if s == "idle" then n * 2 % 1000 else if s == "busy" then n * 3 % 1000 else n}"""


def run_rust(cases):
    printed = rust_example("uncode-level5", "machine_diff", "".join(" ".join(c) + "\n" for c in cases))
    rows = [l.split(" | ") for l in printed.split("\n")[:len(cases)]]
    return [r[0].split(" ") for r in rows], [r[1].split(" ") for r in rows]


def run_lunna(cases):
    """The lunna state machine and kept-machine model on the same table, written in lunna."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_mad", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-5", "kept_machine.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    table = lunna.ev(lunna.Parser(lunna.tokenize(LUNNA_TABLE, "<table>"), "<table>").expr(), env)
    start = {"ctx": 1, "state": "idle"}
    plain, kept = [], []
    for c in cases:
        m, log, row, krow = start, (), [], []
        for e in c:
            lunna.STEPS[0] = 0
            r = fn("send")(table, m, e)
            m = m if r is None else r
            row.append("%s:%s:%d" % ("n" if r is None else "y", m["state"], m["ctx"]))
            at = fn("last_or")(log, start)  # as after a restart: where the log says it is
            more = fn("km_log")(table, at, (e,))
            log = log + more
            now = fn("last_or")(log, start)
            krow.append("%s:%s:%d:%d" % ("y" if more else "n", now["state"], now["ctx"], len(log)))
        plain.append(row)
        kept.append(krow)
    return plain, kept


def run_other(cases, cmd, cwd, work):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps({"work": work, "cases": cases}), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    got = json.loads(out.stdout)
    return got["plain"], got["kept"]


def run_typescript_roll(cases, limits, work):
    """TypeScript on a log in several files (7 Dec 2026): scripts/machine_diff_ts.ts, given the limits,
    runs the cases as run_python_roll does and ends each as it does."""
    cmd = ["npx", "tsx", os.path.join(ROOT, "scripts", "machine_diff_ts.ts")]
    out = subprocess.run(cmd, cwd=ROOT, input=json.dumps({"work": work, "cases": cases, "limits": limits}), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)["kept"]


if shutil.which("node"):
    ROLLERS["typescript"] = run_typescript_roll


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
    if shutil.which("cargo"):
        got["rust"] = run_rust(cases)
    got["lunna"] = run_lunna(cases)
    events = sum(len(c) for c in cases)
    bad = 0
    for lang, (plain, kept) in got.items():
        want = lean[3 if lang == "go" else 1]
        # the kept machine also says how many records its log holds: one per accepted event (kmLog)
        want_kept = [[a + ":%d" % sum(x.startswith("y") for x in row[:j + 1]) for j, a in enumerate(row)] for row in want]
        model = lang in ("rust", "lunna")  # their kept machine is the model: a log in memory, no file
        for kind, answers, expect in (("state machine", plain, want), ("kept machine", kept, want_kept)):
            diffs = [i for i in range(n) if answers[i] != expect[i]]
            bad += len(diffs)
            name = lang + " (model)" if model and kind == "kept machine" else lang
            print("%-14s %-13s %d of %d cases agree with the Lean definition (%d events%s)" % (name, kind, n - len(diffs), n, events, "; the log is a list in memory, no file" if name != lang else ""))
            for i in diffs[:4]:
                print("   events:", " ".join(cases[i]))
                print("   lean:  ", " ".join(expect[i]))
                print("   %s:" % lang, " ".join(answers[i]))
    # ---- a log in several files ----
    m = max(n // 3, 1)
    rolls = [[rng.choice(EVENTS) for _ in range(rng.randint(1, 12))] for _ in range(m)]
    limits = [rng.randint(2, 6) for _ in range(m)]
    wants = {}
    for start in sorted({ROLL_START.get(lang, 1) for lang in ROLLERS}):
        wants[start] = [[a + ":%d" % sum(x.startswith("y") for x in row[:j + 1]) for j, a in enumerate(row)] for row in run_lean(rolls, start)]
    work = tempfile.mkdtemp(prefix="machine-diff-roll-")
    try:
        for lang, runner in ROLLERS.items():
            got, want = runner(rolls, limits, work), wants[ROLL_START.get(lang, 1)]
            tails = [row[-1] for row in got]
            diffs = [i for i in range(m) if got[i][:-1] != want[i] or not tails[i].startswith("|ok/")]
            bad += len(diffs)
            files = sum(int(t.split("/")[1]) for t in tails)
            if not files:
                bad += 1
            print("%-14s %-13s %d of %d cases on a log in several files agree with the Lean definition (%d events, %d roll-overs)"
                  % (lang, "kept machine", m - len(diffs), m, sum(len(c) for c in rolls), files))
            for i in diffs[:4]:
                print("   events:", " ".join(rolls[i]), "limit", limits[i])
                print("   lean:  ", " ".join(want[i]))
                print("   %s:" % lang, " ".join(got[i]))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
