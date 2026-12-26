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
have rolled. At the end of each case the carry records are looked at too (7 Dec 2026): the steps
of the machine they count, going back from the newest one (26 Dec 2026: each names what ended in the
file before it), with the steps done in the newest file, must be the steps the
definition accepted; the last step they name must be a step done in the file named; and a kept machine
loaded afresh, which knows nothing but the files, must stand in the same state with the same
context. Python, TypeScript and Go are compared here (Go through scripts/machine_diff_go, which
checks the carry records itself; TypeScript through scripts/machine_diff_ts.ts). The Rust and
lunna models know no log in several files.

Go runs the entry step of the starting state when a machine is made; TypeScript and Python do not
(SPEC: "still different between languages"). So Go is compared with the definition started after
that step (n = 3, not 1); everything after it must agree all the same.
"""
import os
import shutil
import sys
import tempfile

from diff_common import arguments, lean_rows, load_file, lunna_model, other_languages, python_brick, rust_rows

EVENTS = ["START", "PING", "STEP", "FINISH", "CANCEL", "NOPE"]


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
    sm, km = python_brick(3, "state-machine"), python_brick(5, "kept-machine")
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
    """Whether the walk back through the carry records counts the steps of the machine m of agent:a
    rightly and finds a last step that is done in the file named; and whether a kept machine
    loaded afresh stands where this one stands."""
    cold = load_file(km.__file__)
    again = cold.kept_machine(path, rules, "agent:a", "m", "idle", python_states(), {"n": 1})
    if (again.state(), again.context()) != (state, context):
        return False
    gate, parts = km.keeper.gate, km.keeper.parts(path)

    def done(log):
        return [q["id"] for q in gate.requests(rules, log)
                if q["who"] == "agent:a" and q["status"] == "done" and isinstance(q["data"], dict) and q["data"].get("machine") == "m"]
    past = km.keeper._Past(path)
    last, before = past.last_step(parts[-1], "agent:a", "m"), past.steps(parts[-1], "agent:a", "m")
    if last is None:
        return before == 0 and len(done(parts[-1])) == steps and not any(done(log) for log in parts[:-1])
    return before + len(done(parts[-1])) == steps and last[0] in done(parts[last[1] - 1]) \
        and not any(done(log) for log in parts[last[1]:-1])


def run_python_roll(cases, limits, work):
    """The kept machine on a log that rolls over. Before every event another writer adds a finished
    request (three records), and the machine is made again from the files, as after a restart."""
    km = python_brick(5, "kept-machine")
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
    rows = [l.split(" | ") for l in rust_rows(5, "machine", [" ".join(c) for c in cases])]
    return [r[0].split(" ") for r in rows], [r[1].split(" ") for r in rows]


def run_lunna(cases):
    """The lunna state machine and kept-machine model on the same table, written in lunna."""
    fn = lunna_model(5, "kept_machine")
    lunna = fn.lunna
    table = lunna.ev(lunna.Parser(lunna.tokenize(LUNNA_TABLE, "<table>"), "<table>").expr(), fn.env)
    start = {"ctx": 1, "state": "idle"}
    plain, kept = [], []
    for c in cases:
        m, log, row, krow = start, (), [], []
        for e in c:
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


def main():
    n, rng = arguments(400, 20261129)
    cases = [[rng.choice(EVENTS) for _ in range(rng.randint(1, 12))] for _ in range(n)]
    by_lean = lambda start, cs: [r.split(" ") for r in lean_rows("MachineDiff", ["%d ; %s" % (start, " ".join(c)) for c in cs])]
    lean = {1: by_lean(1, cases), 3: by_lean(3, cases)}
    work = tempfile.mkdtemp(prefix="machine-diff-")
    try:
        got = {}
        got["python"] = run_python(cases, work)
        for lang, answer in other_languages("machine", {"work": work, "cases": cases}).items():
            got[lang] = answer["plain"], answer["kept"]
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
    for start in sorted({ROLL_START.get(lang, 1) for lang in ("python", "go")}):
        wants[start] = [[a + ":%d" % sum(x.startswith("y") for x in row[:j + 1]) for j, a in enumerate(row)] for row in by_lean(start, rolls)]
    work = tempfile.mkdtemp(prefix="machine-diff-roll-")
    try:
        rolled = other_languages("machine", {"work": work, "cases": rolls, "limits": limits})
        if "typescript" in rolled:
            rolled["typescript"] = rolled["typescript"]["kept"]
        for lang, got in {"python": run_python_roll(rolls, limits, work), **rolled}.items():
            want = wants[ROLL_START.get(lang, 1)]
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
