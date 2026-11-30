"""Compare the time each keeper gives a record with the Lean definition of the clock, on random cases.

The rules (proofs/lean/Uncode/Level4.lean: a record is never dated before the last one, whatever the
clock says; when the clock runs forward its time is kept) are about `Uncode.L4.kStamps`. This runs
that very definition, through Lean's interpreter (proofs/lean/diff/ClockDiff.lean), beside the
keeper in Python, TypeScript and Go (and the clock models of the Rust and lunna keepers, which
touch no file): each files requests on a real log, telling the keeper what
the clock says for each (`at`), forward or back, and the times recorded must be the same.

    python3 scripts/clock_diff.py [cases] [seed]        needs lean on PATH; node and go when present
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
RULES = {"free": {"approval": False}}


def stamp(s):
    """Seconds after 2026-11-29T00:00:00Z, written as the keeper writes times."""
    return "2026-11-29T%02d:%02d:%02dZ" % (s // 3600, s // 60 % 60, s % 60)


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/ClockDiff.lean"], cwd=LEAN,
                         input="".join(" ".join(map(str, c)) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [[stamp(int(x)) for x in r.split(" ")] for r in rows]


def run_python(cases, work):
    import importlib.util
    spec = importlib.util.spec_from_file_location("keeper_clock", os.path.join(ROOT, "implementations", "python", "level-4", "keeper", "__init__.py"))
    k = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k)
    out = []
    for n, c in enumerate(cases):
        path = os.path.join(work, "py-%d.json" % n)
        k.init(path)
        for s in c:
            k.request(path, RULES, "agent:a", "note", "free", at=stamp(s))
        out.append([q["when"] for q in k.requests(path, RULES)])
    return out


def run_models(cases):
    """The Rust and lunna keepers are the model of the clock, not file keepers: stamps from no record."""
    out = {}
    if shutil.which("cargo"):
        rust = os.path.join(ROOT, "implementations", "rust")
        build = subprocess.run(["cargo", "build", "-q", "--example", "clock_diff", "-p", "uncode-level4"], cwd=rust,
                               capture_output=True, text=True, timeout=1800)
        if build.returncode != 0:
            sys.exit("the Rust driver did not build:\n" + build.stderr[-2000:])
        p = subprocess.run([os.path.join(rust, "target", "debug", "examples", "clock_diff")], input="".join(" ".join(map(str, c)) + "\n" for c in cases),
                           capture_output=True, text=True, timeout=1800)
        if p.returncode != 0:
            sys.exit("the Rust driver failed:\n" + p.stderr[-2000:])
        out["rust (model)"] = [[stamp(int(x)) for x in l.split()] for l in p.stdout.split("\n")[:len(cases)]]
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_cd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    k_stamps = lunna.lookup(lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-4", "keeper.lunna")).env, "k_stamps", 0)
    out["lunna (model)"] = [[stamp(int(x)) for x in lunna.call(k_stamps, [0, tuple(c)])] for c in cases]
    return out


def run_other(cmd, cwd, work, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps({"work": work, "cases": [[stamp(s) for s in c] for c in cases]}),
                         capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = []
    for _ in range(n):
        s, c = rng.randint(0, 40000), []
        for _ in range(rng.randint(1, 10)):
            s = max(0, s + rng.choice([rng.randint(0, 120), -rng.randint(1, 600), 0]))  # forward, back, or standing still
            c.append(s)
        cases.append(c)
    lean = run_lean(cases)
    work = tempfile.mkdtemp(prefix="clock-diff-")
    try:
        langs = {"python": run_python(cases, work)}
        if shutil.which("node"):
            langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "clock_diff_ts.ts")], ROOT, work, cases)
        if shutil.which("go"):
            langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "clock_diff_go"), work, cases)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    langs.update(run_models(cases))
    back = sum(any(b < a for a, b in zip(c, c[1:])) for c in cases)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d of them with the clock going back)" % (lang, n - len(diffs), n, back))
        for i in diffs[:4]:
            print("   clock:", " ".join(stamp(s) for s in cases[i]))
            print("   lean: ", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
