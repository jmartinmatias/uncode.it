"""Compare the keeper's acting with its Lean definition, on random cases.

The keeper's theorems about acting at most once, with tries (proofs/lean/Uncode/Level4.lean), are
about `Uncode.L4.kStepTry`. This runs that very definition, through Lean's interpreter
(proofs/lean/diff/KeeperDiff.lean), and the keeper in Python, TypeScript and Go on the same cases,
each on a real log file (and the models the Rust and lunna keepers are, which touch no file, with
every event compared), and checks that every event leaves the request in the same state and
makes the same number of attempts. Not a proof that the code is right: a check that the code and
the definition the proofs are about agree, on every case tried.

    python3 scripts/keeper_diff.py [cases] [seed]        needs lean on PATH; node and go when present

A case: a request that is allowed (a free rule) or waiting (a rule that needs an approval nobody
gives), then up to eight events: act with a limit of tries and which attempts succeed; the same
act during which the process dies; a person resolving a request left started, as done or failed.
How a death is made: in Python the effect raises KeyboardInterrupt, which the keeper does not
catch, as a real death; in TypeScript and Go, which record every throw or panic as a failure, the
start is written and nothing after it, which is what a death leaves. The attempts made by a dying
act are not compared: what a dead process tried is not in the log.

A log in several files (7 Dec 2026). A second set of cases, a third as many, crosses file
boundaries: a log with a small limit (2, 3, 5 or 7 records a file, or 0 for a log that never
rolls) and up to 40 records on up to 8 requests: asked under a rule that wants 0, 1 or 2
approvals, approved, denied, started, done, failed, also by the wrong people, twice, and on
requests that finished some files back. The definition is `Uncode.L4.rWrite`, the keeper that
rolls, which the `keeper_roll_*` theorems are about. After every record the Python keeper, on a
real log, must have given the same answer (written, or refused for the same reason), stand in
the same number of files and hold the same number of records in the newest; at the end every
request must stand where the definition says, read from all the files, and the files must check
out. Python, TypeScript (scripts/keeper_diff_roll_ts.ts) and Go (scripts/keeper_diff_go, `roll`)
are compared here on real logs.

The Rust and lunna keepers are models that touch no file. Their `r_write` is the model of the
keeper that rolls, and it runs on the same rolled cases: every answer, every count of files and
of records and every final status compared with Lean's. So is what the last carry record names:
their `r_facts` with `r_key_step` over the files before the newest, beside Lean's `rFacts
rKeyStep` (see run_rust_roll and run_lunna_roll for what the last part of the line is there).

The keys and the machines of the carry record (7 Dec 2026). Every request of these cases is asked
with a key (`k0`, `k1` or `k2`) and as a step of the machine `m` of whoever asks. At the end the
last carry record must name, under `keys`, exactly the requests that ended in the files before
the newest, each with the number of the file the definition says (`Uncode.L4.rFacts rKeyStep`);
and under `machines`, for each asker, the number of the file of its last request done and how
many are done, as counted from the records of the definition. The id of the last step is checked
on the spot: it must be a request of that asker that the carry record names with that file. It
is not compared with a last step of the definition, because the keeper takes the requests done
in one file in the order they were asked (see the SPEC).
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
RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}


def some_case(rng):
    events = []
    for _ in range(rng.randint(1, 8)):
        k = rng.choice("ttttxrr")
        if k == "r":
            events.append("r" + rng.choice("+-"))
        else:
            events.append("%s%d:%s" % (k, rng.randint(0, 4), "".join(rng.choice("+--") for _ in range(rng.randint(0, 4)))))
    return {"start": "waiting" if rng.random() < 0.15 else "allowed", "events": events}


def lean_line(c):
    return "%s ; %s" % (c["start"], " ".join(c["events"]))


def blind_deaths(c, answer):
    """What a dying act tried is not in the log: its attempts are not compared."""
    return [a.split("/")[0] + "/?" if e[0] == "x" else a for e, a in zip(c["events"], answer)]


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/KeeperDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    lines = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(lines) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [l.split(" ") for l in lines]


def python_keeper():
    import importlib.util
    spec = importlib.util.spec_from_file_location("keeper_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "keeper", "__init__.py"))
    k = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k)
    return k


# ---- a log in several files ----
ROLL_RULES = {"free": {"approval": False}, "one": {"approval": True}, "two": {"approval": True, "needs": 2}}
ROLL_RULE = {0: "free", 1: "one", 2: "two"}
REASONS = {"no such request": "unknown", "not allowed": "notAllowed", "not started": "notStarted", "wrong actor": "wrongActor",
           "no approval needed": "noApprovalNeeded", "already decided": "alreadyDecided", "self approval": "selfApproval",
           "already approved by this person": "twice"}


def some_roll_case(rng):
    """Records on requests 0, 1, ...: mostly sensible ones, so that requests finish and files
    fill, with enough wrong ones to reach every refusal."""
    recs, who = [], []
    for _ in range(rng.randint(4, 40)):
        if not who or (len(who) < 8 and rng.random() < 0.3):
            who.append(rng.randint(1, 3))
            recs.append("a%d:%d:%d" % (len(who) - 1, who[-1], rng.choice((0, 0, 1, 1, 2))))
            continue
        rid = rng.randrange(len(who)) if rng.random() < 0.95 else len(who) + 3  # now and then a request nobody asked
        kind = rng.choice("ppnssddff")
        # the gate itself writes a start, a done and a failure in the name of whoever asked
        actor = rng.randint(1, 4) if kind in "pn" else (who[rid] if rid < len(who) else 1)
        recs.append("%s%d:%d" % (kind, rid, actor))
    return {"limit": rng.choice((0, 2, 2, 3, 3, 5, 7)), "recs": recs}


def roll_line(c):
    return "roll %d ; %s" % (c["limit"], " ".join(c["recs"]))


def run_lean_roll(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/KeeperDiff.lean"], cwd=LEAN,
                         input="".join(roll_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    lines = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(lines) != len(cases):
        sys.exit("lean did not answer every roll case:\n" + out.stderr[-2000:])
    return [l.split(" ") for l in lines]


def run_python_roll(cases, work):
    k = python_keeper()
    gate, answers = k.gate, []
    for n, c in enumerate(cases):
        path = os.path.join(work, "py-roll-%d.json" % n)
        k.init(path, limit=c["limit"])
        ids, out = [], []
        for step, rec in enumerate(c["recs"]):
            kind, fields = rec[0], [int(x) for x in rec[1:].split(":")]
            at = "2026-12-07T%02d:%02d:%02dZ" % (10 + step // 3600, step // 60 % 60, step % 60)
            rid = ids[fields[0]] if kind != "a" and fields[0] < len(ids) else "f" * 64
            try:
                if kind == "a":
                    data = {"key": "k%d" % (fields[0] % 3), "machine": "m"}
                    ids.append(k.request(path, ROLL_RULES, "x%d" % fields[1], "request %d" % fields[0], ROLL_RULE[fields[2]], data, at=at))
                elif kind in "pn":
                    k.answer(path, ROLL_RULES, "approve" if kind == "p" else "deny", rid, "x%d" % fields[1], at=at)
                else:
                    write = {"s": lambda log: gate.start(ROLL_RULES, log, rid, at), "d": lambda log: gate.done(ROLL_RULES, log, rid, at),
                             "f": lambda log: gate.fail(ROLL_RULES, log, rid, at, "it failed")}[kind]
                    k.update(path, write, rules=ROLL_RULES)
                answer = "ok"
            except (k.KeeperError, ValueError) as err:
                text = str(err)
                answer = "unknown" if "no request starts with" in text else REASONS.get(text.replace("gate: ", "", 1), text)
            newest = k.load(path, rolled=True)
            carry = gate.carried(newest)
            out.append("%s/%d/%d" % (answer, carry["file"] if carry else 0, len(newest)))
        ends = {q["id"]: q["status"] for q in k.requests(path, ROLL_RULES)}
        if not k.audit(path, ROLL_RULES)["ok"] or len(ends) != len(ids):
            out.append("the files do not check out")
        out += ["|"] + [ends.get(rid, "none") for rid in ids]
        # what the last carry record names: each request under a key with its file, each machine
        carry = gate.carried(k.load(path, rolled=True)) or {"keys": {}, "machines": {}}
        named, asker = {}, {}
        for who, by in carry["keys"].items():
            for key, ended in by.items():
                for rid, number in ended:
                    if rid in named or rid not in ids or key != "k%d" % (ids.index(rid) % 3):
                        out.append("a wrong key")
                    named[rid], asker[rid] = number, who
        out += ["|"] + ["%d:%d" % (i, named[rid]) for i, rid in enumerate(ids) if rid in named] + ["|"]
        for who in sorted(carry["machines"]):
            m = carry["machines"][who].get("m") or {}
            if list(carry["machines"][who]) != ["m"] or asker.get(m["last"]) != who or named.get(m["last"]) != m["file"] or ends.get(m["last"]) != "done":
                out.append("a wrong last step")
            out.append("%s:%d:%d" % (who[1:], m["file"], m["steps"]))
        answers.append(out)
    return answers


def run_typescript_roll(cases, work):
    data = json.dumps({"work": work, "rules": ROLL_RULES, "rule": ROLL_RULE, "reasons": REASONS, "cases": cases})
    cmd = ["npx", "tsx", os.path.join(ROOT, "scripts", "keeper_diff_roll_ts.ts")]
    out = subprocess.run(cmd, cwd=ROOT, input=data, capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


ROLLERS = {"python": run_python_roll}
# These do not write the keys and the machines of the carry record yet (7 Dec 2026): they are compared
# on the answers, the counts and the final statuses only. Take a name out when its runner reports them.
WITHOUT_KEYS = {"typescript"}
if shutil.which("node"):
    ROLLERS["typescript"] = run_typescript_roll


def run_go_roll(cases, work):
    """The Go keeper on the same cases (scripts/keeper_diff_go, `go run . roll`): it says what each
    call answered in the keeper's own words, and where the log stands; the words are read here."""
    data = json.dumps({"work": work, "roll": cases})
    out = subprocess.run(["go", "run", ".", "roll"], cwd=os.path.join(ROOT, "scripts", "keeper_diff_go"), input=data,
                         capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("the Go keeper failed on the cases of a log in several files:\n%s" % (out.stdout + out.stderr)[-2000:])

    def read(said):
        text, _, stands = said.partition("\t")
        if not stands:
            return said
        answer = "unknown" if "no request starts with" in text else REASONS.get(text.replace("gate: ", "", 1), text)
        return "%s/%s" % (answer, stands)

    return [[read(said) for said in case] for case in json.loads(out.stdout)]


if shutil.which("go"):
    ROLLERS["go"] = run_go_roll

def run_rust_roll(cases, work):
    """The Rust keeper is the model (r_write), which touches no file: every answer and every
    count of files and records compared, and where each request stands at the end.

    The keys part of the line (request and file) is the model's own definition: `r_facts` with
    `r_key_step` over the records of the files before the newest, as Lean's is `rFacts rKeyStep`.
    The model has no keys as texts and no askers under them: every request counts as asked with
    a key, in Lean as here, so that a request is filed under its own asker and key is not
    compared for a model (it is for Python, TypeScript and Go, on real logs).

    The machines part (asker, file of its last request done, how many are done) is no definition
    of the model, in Lean or in Rust: the model has no machines. Lean's driver counts it from the
    records its `rWrite` accepted, file by file, and the Rust driver
    (implementations/rust/level-4/examples/keeper_diff.rs) counts it in the same way from the
    records this `r_write` accepted. What that part compares is therefore which records each
    model accepted and which file each fell in. It says nothing of a carry record that holds
    machines: only the keepers on real logs are compared on that."""
    printed = rust_example("uncode-level4", "keeper_diff", "".join(roll_line(c) + "\n" for c in cases))
    return [l.split(" ") for l in printed.split("\n")[:len(cases)]]


def run_lunna_roll(cases, work):
    """The lunna keeper is the model too (r_write in keeper.lunna), compared in the same way.

    The keys part is lunna's `r_facts` with `r_key_step`, run by the lunna interpreter on the
    records of the files before the newest. The machines part is counted here, in Python, from
    the records lunna's `r_write` accepted and the file each fell in, as the Lean driver counts
    it from its own: see run_rust_roll for what that does and does not compare."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_kr", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-4", "keeper.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    kinds = {"p": "approve", "n": "deny", "s": "start", "d": "done", "f": "fail"}
    key_step = lunna.lookup(env, "r_key_step", 0)
    answers = []
    for c in cases:
        k, out, asked = {"count": 0, "older": 0, "state": ()}, [], 0
        files, asker = [[]], {}  # the records of each file, as the keeper wrote them: a record that is refused is in none
        for rec in c["recs"]:
            f = [int(x) for x in rec[1:].split(":")]
            asked += rec[0] == "a"
            r = {"id": f[0], "kind": "ask", "needs": f[2], "who": f[1]} if rec[0] == "a" else {"a": f[1], "id": f[0], "kind": kinds[rec[0]]}
            answer = fn("r_answer", fn("r_rolled", c["limit"], k)["state"], r)
            nxt = fn("r_write", c["limit"], k, r)
            if answer == "ok":
                if nxt["older"] > k["older"]:
                    files.append([])
                files[-1].append(r)
                if rec[0] == "a":
                    asker[f[0]] = f[1]
            k = nxt
            out.append("%s/%d/%d" % (answer, k["older"], k["count"]))
        ends = [fn("r_find", k["state"], rid) for rid in range(asked)]
        out += ["|"] + [q["status"] if q else "none" for q in ends]
        before = files[:-1]
        facts = fn("r_facts", key_step, (), 1, tuple(tuple(recs) for recs in before))
        named = {}
        for fact in facts:
            named.setdefault(fact["id"], fact["file"])
        out += ["|"] + ["%d:%d" % (rid, named[rid]) for rid in range(asked) if rid in named] + ["|"]
        for who in (1, 2, 3):
            done = [n + 1 for n, recs in enumerate(before) for r in recs if r["kind"] == "done" and asker.get(r["id"]) == who]
            if done:
                out.append("%d:%d:%d" % (who, done[-1], len(done)))
        answers.append(out)
    return answers


if shutil.which("cargo"):
    ROLLERS["rust (model)"] = run_rust_roll
ROLLERS["lunna (model)"] = run_lunna_roll


def run_python(cases, work):
    k = python_keeper()
    answers = []
    for n, c in enumerate(cases):
        path = os.path.join(work, "py-%d.json" % n)
        k.init(path)
        rid = k.request(path, RULES, "agent:a", "act", "money" if c["start"] == "waiting" else "free")
        out = []
        for e in c["events"]:
            made = [0]
            if e[0] == "r":
                try:
                    if e == "r+":
                        k.resolve(path, RULES, rid, "person:ops", done="it is there")
                    else:
                        k.resolve(path, RULES, rid, "person:ops", failed="it is not")
                except k.KeeperError:
                    pass
            else:
                limit, outs = e[1:].split(":")
                dies = e[0] == "x"

                def effect(q):
                    made[0] += 1
                    if dies:
                        raise KeyboardInterrupt  # the process dies while the effect runs
                    if outs[made[0] - 1:made[0]] != "+":
                        raise RuntimeError("attempt %d failed" % made[0])
                    return made[0]
                try:
                    k.act(path, RULES, rid, effect, attempts=int(limit))
                except (k.KeeperError, KeyboardInterrupt):
                    pass
            status = k.find(path, RULES, rid)["status"]
            out.append(status + "/" + ("?" if e[0] == "x" else str(made[0])))
        answers.append(out)
    return answers


def run_rust_model(cases):
    """The Rust keeper is the model, not a file keeper: its step_try, every event compared."""
    printed = rust_example("uncode-level4", "keeper_diff", "".join(lean_line(c) + "\n" for c in cases))
    return [l.split(" ") for l in printed.split("\n")[:len(cases)]]


def run_lunna_model(cases):
    """lunna cannot touch files either: its keeper is the model too (k_step_try), every event compared."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_kd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-4", "keeper.lunna")).env
    step = lunna.lookup(env, "k_step_try", 0)
    answers = []
    for c in cases:
        r, out = {"runs": 0, "state": c["start"]}, []
        for e in c["events"]:
            if e[0] == "r":
                ev = {"kind": "resolve", "ok": e == "r+"}
            else:
                limit, outs = e[1:].split(":")
                ev = {"dies": e[0] == "x", "kind": "act", "limit": int(limit), "outs": tuple("ok" if ch == "+" else 0 for ch in outs)}
            lunna.STEPS[0] = 0
            nxt = lunna.call(step, [r, ev])
            out.append("%s/%d" % (nxt["state"], nxt["runs"] - r["runs"]))
            r = nxt
        answers.append(out)
    return answers


def run_other(cases, cmd, cwd, work):
    data = json.dumps({"work": work, "rules": RULES, "cases": cases})
    out = subprocess.run(cmd, cwd=cwd, input=data, capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261129
    rng = random.Random(seed)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    work = tempfile.mkdtemp(prefix="keeper-diff-")
    try:
        langs = {"python": run_python(cases, work)}
        if shutil.which("node"):
            langs["typescript"] = run_other(cases, ["npx", "tsx", os.path.join(ROOT, "scripts", "keeper_diff_ts.ts")], ROOT, work)
        if shutil.which("go"):
            langs["go"] = run_other(cases, ["go", "run", "."], os.path.join(ROOT, "scripts", "keeper_diff_go"), work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    langs = {lang: [blind_deaths(c, a) for c, a in zip(cases, got)] for lang, got in langs.items()}
    blind = [blind_deaths(c, a) for c, a in zip(cases, lean)]
    models = {}
    if shutil.which("cargo"):
        models["rust (model)"] = run_rust_model(cases)
    models["lunna (model)"] = run_lunna_model(cases)
    events = sum(len(c["events"]) for c in cases)
    bad = 0
    for lang, got in list(langs.items()) + list(models.items()):
        want = lean if lang in models else blind
        diffs = [i for i in range(n) if got[i] != want[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d events)" % (lang, n - len(diffs), n, events))
        for i in diffs[:5]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", " ".join(want[i]))
            print("   %s:" % lang, " ".join(got[i]))
    # a log in several files
    m = max(n // 3, 1)
    rolls = [some_roll_case(rng) for _ in range(m)]
    want = run_lean_roll(rolls)
    records = sum(len(c["recs"]) for c in rolls)
    files = sum(int(w[w.index("|") - 1].split("/")[1]) for w in want)
    work = tempfile.mkdtemp(prefix="keeper-diff-roll-")
    try:
        for lang, runner in ROLLERS.items():
            got = runner(rolls, work)
            wanted = want
            if lang in WITHOUT_KEYS:
                wanted = [w[:[j for j, x in enumerate(w) if x == "|"][1]] for w in want]
            diffs = [i for i in range(m) if got[i] != wanted[i]]
            bad += len(diffs)
            print("%-14s %d of %d cases of a log in several files agree with the Lean definition (%d records, %d roll-overs)"
                  % (lang, m - len(diffs), m, records, files))
            for i in diffs[:5]:
                print("   case:", roll_line(rolls[i]))
                print("   lean:", " ".join(wanted[i]))
                print("   %s:" % lang, " ".join(got[i]))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
