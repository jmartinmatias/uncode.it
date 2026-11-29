"""Compare the governor's cascade check with its Lean definition, on random graphs.

The rules (proofs/lean/Uncode/Level8.lean: what a change reaches in at most k steps is exactly what
a path of at most k steps along "is composed from by" reaches; a primitive is in the cascade
exactly when it is not the changed one and such a path of at most `cascadeDepth` steps reaches it,
with the fewest steps as its distance; the changed primitive is never in its own cascade, even when
the graph loops back; a deeper look loses nothing) are about `Uncode.L8.gvCascade`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/GovernorDiff.lean), beside the governor in
Python, TypeScript and Go, on random graphs (loops, diamonds, primitives that compose from
themselves, dependencies on names that are not primitives), and compares every answer. Not a proof
that the code is right: a check that they agree.

    python3 scripts/governor_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    n = rng.randint(1, 9)
    names = rng.sample(range(1, 12), n)
    prims = [{"name": k, "deps": [rng.randrange(1, 13) for _ in range(rng.choice([0, 1, 1, 2, 3]))]} for k in names]
    return {"depth": rng.choice([0, 1, 2, 3, 3, 5]), "prims": prims,
            "roots": [rng.randrange(1, 13) for _ in range(rng.randint(1, 4))]}


def fmt(xs):
    return ".".join(map(str, xs)) or "-"


def lean_line(c):
    return "%d ; %s" % (c["depth"], " ; ".join(["p %d %s" % (p["name"], fmt(p["deps"])) for p in c["prims"]] +
                                               ["c %d" % r for r in c["roots"]]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/GovernorDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def show(pairs):
    return ",".join("%s:%d" % (n[1:], d) for n, d in pairs) or "-"


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-8", "governor", "__init__.py")
    spec = importlib.util.spec_from_file_location("governor_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["governor_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, gm=None):
    gm = gm or load_python()
    out = []
    for c in cases:
        g = gm.Governor(gm.GovernorConfig(cascade_depth=c["depth"]))
        prims = [gm.PrimitiveView(name="p%d" % p["name"], level=1, lang="python",
                                  composes_from=tuple("p%d" % d for d in p["deps"])) for p in c["prims"]]
        said = []
        for r in c["roots"]:
            try:
                said.append(show(g.detect_cascades(prims, "p%d" % r).distances))
            except ValueError:
                said.append("bad")
        out.append(" ; ".join(said))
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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "governor_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "governor_diff_go"), cases)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d cascades)" % (lang, n - len(diffs), n, sum(len(c["roots"]) for c in cases)))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
