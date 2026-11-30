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


def run_python(cases, work):
    import importlib.util
    spec = importlib.util.spec_from_file_location("keeper_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "keeper", "__init__.py"))
    k = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k)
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
    rust = os.path.join(ROOT, "implementations", "rust")
    build = subprocess.run(["cargo", "build", "-q", "--example", "keeper_diff", "-p", "uncode-level4"], cwd=rust,
                           capture_output=True, text=True, timeout=1800)
    if build.returncode != 0:
        sys.exit("the Rust driver did not build:\n" + build.stderr[-2000:])
    out = subprocess.run([os.path.join(rust, "target", "debug", "examples", "keeper_diff")], input="".join(lean_line(c) + "\n" for c in cases),
                         capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("the Rust driver failed:\n" + out.stderr[-2000:])
    return [l.split(" ") for l in out.stdout.split("\n")[:len(cases)]]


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
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
