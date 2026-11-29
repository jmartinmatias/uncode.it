"""Compare the council's scoring with its Lean definition, on random cases.

The council's rules (proofs/lean/Uncode/Level6.lean: a score is between 0 and 1 and a member that
failed scores 0; the aggregate is between 0 and 1; a weight of 0 counts for nothing; a better score
never turns a pass into a fail; by unanimity the council passes exactly when every member does; the
feedback names exactly the failing members) are about `Uncode.L6.coOverall`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/CouncilDiff.lean), beside the council in
Python, TypeScript and Go, with members whose evaluators give chosen scores (out of range ones and
failures included), and compares the verdict, the aggregate (exactly, as the weighted sum), which
members failed, and that each member was asked once. Not a proof that the code is right: a check
that they agree.

    python3 scripts/council_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import asyncio
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
LENSES = ["correctness", "style", "completeness", "performance", "composability"]


def some_case(rng):
    members = []
    for _ in range(rng.randint(1, 5)):
        r = rng.random()
        raw = "e" if r < 0.12 else "n" if r < 0.18 else str(rng.choice([-20, 0, 30, 50, 60, 70, 80, 100, 150]) if r < 0.3 else rng.randint(0, 100))
        members.append({"raw": raw, "weight": rng.choice([0, 1, 1, 2, 3]), "threshold": rng.choice([0, 50, 60, 70, 80])})
    return {"threshold": rng.choice([0, 50, 60, 70, 80]), "unanimous": rng.random() < 0.25, "members": members}


def lean_line(c):
    return "%d %d ; %s" % (c["threshold"], int(c["unanimous"]), " ".join("%s:%d:%d" % (m["raw"], m["weight"], m["threshold"]) for m in c["members"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/CouncilDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def said(c, passed, aggregate, failing, calls):
    den = sum(m["weight"] for m in c["members"])
    line = "%s %d %d | %s" % ("true" if passed else "false", round(aggregate * den * 100), den, ",".join(map(str, failing)))
    return line if all(n == 1 for n in calls) else line + " !calls=%s" % calls


def run_python(cases, cm=None):
    if cm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("council_for_diff", os.path.join(ROOT, "implementations", "python", "level-6", "council", "__init__.py"))
        cm = importlib.util.module_from_spec(spec)
        sys.modules["council_for_diff"] = cm
        spec.loader.exec_module(cm)

    async def one(c):
        calls = [0] * len(c["members"])

        def ev(i, raw):
            def f(artifact, criteria):
                calls[i] += 1
                if raw == "e":
                    raise RuntimeError("evaluator down")
                return {"score": float("nan") if raw == "n" else int(raw) / 100}
            return f
        ms = [cm.CouncilMemberConfig(name="m%d" % i, lens=LENSES[i], evaluate_fn=ev(i, m["raw"]), weight=m["weight"],
                                     threshold=m["threshold"] / 100) for i, m in enumerate(c["members"])]
        v = await cm.council(cm.CouncilConfig(members=ms, pass_threshold=c["threshold"] / 100,
                                              require_unanimous=c["unanimous"])).evaluate("code")
        failing = [i for i, e in enumerate(v.evaluations) if not e.passed]
        return said(c, v.passed, v.score, failing, calls)

    return [asyncio.run(one(c)) for c in cases]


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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "council_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "council_diff_go"), cases)
    bad = 0
    passes = sum(r.startswith("true") for r in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d pass, %d fail)" % (lang, n - len(diffs), n, passes, n - passes))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
