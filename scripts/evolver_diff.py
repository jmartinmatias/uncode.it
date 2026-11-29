"""Compare the evolver's A/B decisions with their Lean definition, on random cases.

The evolver's rules (proofs/lean/Uncode/Level6.lean: the variant wins only by more than the
threshold, the control likewise, and a gap within it is a tie; the same results on both sides are a
tie; a regression is a brick whose variant score is below its control score by more than the
threshold; a strategy is applied only when the last experiment of its hypothesis was a win of the
variant) are about `Uncode.L6.evWinner`, `evRegressions` and `evApply`. This runs those definitions,
through Lean's interpreter (proofs/lean/diff/EvolverDiff.lean), beside the evolver in Python,
TypeScript and Go, on random series of experiments whose build results are given (scores on the
threshold's edge included), and compares every winner, the improvement (exactly), the regressions,
the order of analyze and what apply gives. Not a proof that the code is right: a check that they
agree.

    python3 scripts/evolver_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import json
import os
import random
import shutil
import subprocess
import sys
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_side(rng, bricks):
    out = []
    for b in bricks:
        if rng.random() < 0.85:
            r = rng.random()
            score = None if r < 0.25 else rng.choice([0, 10, 20, 50, 60, 70, 80, 90, 100]) if r < 0.8 else rng.randint(0, 100)
            out.append({"brick": b, "ok": rng.random() < 0.7, "score": score})
    return out


def some_case(rng):
    exps = []
    for _ in range(rng.randint(1, 6)):
        bricks = list(range(rng.randint(0, 4)))
        exps.append({"name": rng.randrange(3), "control": some_side(rng, bricks), "variant": some_side(rng, bricks)})
    return {"threshold": rng.choice([0, 5, 10, 10, 20]), "experiments": exps}


def lean_line(c):
    side = lambda rs: ",".join("%d:%d:%s" % (r["brick"], int(r["ok"]), "-" if r["score"] is None else r["score"]) for r in rs) or "-"
    return "%d ; %s" % (c["threshold"], " ; ".join("%d/%s/%s" % (e["name"], side(e["control"]), side(e["variant"])) for e in c["experiments"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/EvolverDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def scale(e):
    """The integer that turns an improvement into the gap: |control| × |variant| × 100, with an empty side as 1."""
    nc, nv = len(e["control"]), len(e["variant"])
    return (nc or 1) * (nv or 1)


def said(c, rows, order, applied):
    parts = []
    for e, (winner, improvement, regs) in zip(c["experiments"], rows):
        s = scale(e)
        parts.append("%s %d %d [%s]" % (winner, round(improvement * s * 100), s, ",".join(map(str, regs))))
    return "%s | %s | %s" % (" ".join(parts), " ".join(map(str, order)), " ".join(map(str, applied)))


def names_of(c):
    seen = []
    for e in c["experiments"]:
        if e["name"] not in seen:
            seen.append(e["name"])
    return seen


def run_python(cases, em=None):
    if em is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("evolver_for_diff", os.path.join(ROOT, "implementations", "python", "level-6", "evolver", "__init__.py"))
        em = importlib.util.module_from_spec(spec)
        sys.modules["evolver_for_diff"] = em
        spec.loader.exec_module(em)
    out = []
    for c in cases:
        ev = em.evolver(em.EvolverConfig(regression_threshold=c["threshold"] / 100))
        build = lambda rs: [em.ABBuild(primitive=str(r["brick"]), ok=r["ok"], score=None if r["score"] is None else r["score"] / 100) for r in rs]
        rows = []
        for e in c["experiments"]:
            r = ev.record(str(e["name"]), build(e["control"]), build(e["variant"]), strategy={"name": e["name"]})
            rows.append((r.winner, r.improvement, [int(p) for p in r.regressions]))
        order = [int(s.name) for s in ev.analyze()]
        # apply must give the hypothesis's own strategy: anything else is marked
        applied = [n if ev.apply(str(n)) == {"name": n} else "!%d" % n for n in names_of(c) if ev.apply(str(n)) is not None]
        out.append(said(c, rows, order, applied))
    return out


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "evolver_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "evolver_diff_go"), cases)
    bad = 0
    wins = {}
    for r in lean:
        for w in r.split(" | ")[0].split("] "):
            k = w.strip().split(" ")[0]
            wins[k] = wins.get(k, 0) + 1
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%s)" % (lang, n - len(diffs), n, ", ".join("%s %d" % kv for kv in sorted(wins.items()))))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
