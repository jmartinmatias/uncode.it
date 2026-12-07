"""Compare the philosopher with its Lean definitions, on random systems.

The rules (proofs/lean/Uncode/Level9.lean, `philosopher_*`: a removal affects what rests on the
target and nothing else, within the depth; a merge touches exactly the others that depend on one of
the two; a move breaks the level order with exactly the dependencies not below and the dependents
not above; the questions asked are the heaviest candidates, within the budget; a proposal is as bad
as its worst change) are about `Uncode.L9.phCascade`, `phImpact`, `phMergeAffected`, `phMergeDeps`,
`phViolations`, `phCandidates`, `phRank`, `phWorst` and `phRecommend`. This runs those definitions,
through Lean's interpreter (proofs/lean/diff/PhilosopherDiff.lean), beside the philosopher in
Python, TypeScript and Go, on random systems with chains, cycles, dependencies on names that are
not there and rules, while removals, merges, moves, questions and proposals are asked for, and
compares every answer. Not a proof that the code is right: a check that they agree.

    python3 scripts/philosopher_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def some_system(rng):
    n = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 22])
    names = rng.sample(range(1, n + 4), n)
    style = rng.random()
    prims = []
    for i, name in enumerate(names):
        if style < 0.35 and i > 0:            # a chain or a tree: deep cascades
            pool = names[max(0, i - 2):i]
        elif style < 0.7 and i > 0:           # layered: depends on earlier ones
            pool = names[:i]
        else:                                 # anything, cycles and itself too
            pool = names
        deps = [rng.choice(pool) for _ in range(rng.choice([0, 1, 1, 2, 2, 3, 4]))] if pool else []
        if rng.random() < 0.12:
            deps.append(rng.randrange(40, 44))    # a name that is not in the system
        if rng.random() < 0.1 and deps:
            deps.append(deps[0])                  # a dependency listed twice
        prims.append({"name": name, "level": rng.randrange(0, 4), "deps": deps, "ess": int(rng.random() < 0.2)})
    rules = [{"name": k, "applies": [rng.choice(names + [40, 41]) for _ in range(rng.randint(0, 3))]}
             for k in range(1, rng.randint(1, 4))]
    return prims, rules


def some_change(rng, names):
    pick = lambda: rng.choice(names) if names and rng.random() < 0.93 else rng.randrange(1, 45)  # noqa: E731
    r = rng.random()
    if r < 0.4:
        return ["r", pick()]
    if r < 0.7:
        return ["m", pick(), pick()]
    return ["x", pick(), rng.randrange(0, 5)]


def some_case(rng):
    prims, rules = some_system(rng)
    names = [p["name"] for p in prims]
    ops = []
    for _ in range(rng.randint(3, 10)):
        r = rng.random()
        if r < 0.55:
            ops.append(some_change(rng, names))
        elif r < 0.7:
            ops.append(["q"])
        elif r < 0.9:
            ops.append(["p", [some_change(rng, names) for _ in range(rng.randint(0, 4))]])
        else:
            ops.append(["n"])
    return {"depth": rng.choice([1, 1, 2, 3, 5, 5, 9]), "budget": rng.choice([1, 2, 3, 5, 10, 10, 40]),
            "prims": prims, "rules": rules, "ops": ops}


def lean_line(c):
    dots = lambda xs: ".".join(map(str, xs)) or "-"  # noqa: E731
    parts = ["%d %d" % (c["depth"], c["budget"])]
    if c["prims"]:
        parts.append("P " + "/".join("%d:%d:%s:%d" % (p["name"], p["level"], dots(p["deps"]), p["ess"]) for p in c["prims"]))
    if c["rules"]:
        parts.append("R " + "/".join("%d:%s" % (r["name"], dots(r["applies"])) for r in c["rules"]))
    for op in c["ops"]:
        if op[0] == "p":
            parts.append(" ".join(["p"] + [".".join(map(str, ch)) for ch in op[1]]))
        else:
            parts.append(" ".join(map(str, op)))
    return " ; ".join(parts)


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-9", "philosopher", "__init__.py")
    spec = importlib.util.spec_from_file_location("philosopher_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["philosopher_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, pm=None):
    pm = pm or load_python()
    impacts = [i.value for i in pm.ImpactLevel]
    kinds = {"foundation": "f", "necessity": "n", "redundancy": "d", "missing": "m", "coherence": "c"}
    num = lambda s: s[1:] if s else "0"  # noqa: E731
    dots = lambda xs: ".".join(num(x) for x in xs) or "-"  # noqa: E731

    def show(sim):
        imp = impacts.index(sim.impact.value)
        if sim.kind.value == "removal":
            return "%s|%d|%d|%d" % (dots(sim.affected), sim.cascade_depth, sim.broken_dependencies, imp)
        if sim.kind.value == "merge":
            return "%s|%s|%d|%d" % (dots(sim.affected), dots(sim.depends_on), sim.eliminated_dependencies, imp)
        return "%s|%s|%d" % (dots(sim.affected), dots(sim.rules), imp)

    def change(ch):
        if ch[0] == "r":
            return pm.Change("removal", "p%d" % ch[1])
        if ch[0] == "m":
            return pm.Change("merge", "p%d" % ch[1], other="p%d" % ch[2])
        return pm.Change("restructure", "p%d" % ch[1], to_level=ch[2])

    out = []
    for c in cases:
        ph = pm.Philosopher(pm.PhilosopherConfig(max_simulation_depth=c["depth"], max_questions=c["budget"]))
        ph.load_system(pm.SystemDescription(
            name="s",
            primitives=tuple(pm.SystemPrimitive("p%d" % p["name"], p["level"], tuple("p%d" % d for d in p["deps"]),
                                                essential=bool(p["ess"])) for p in c["prims"]),
            rules=tuple(pm.SystemRule("r%d" % r["name"], applies_to=tuple("p%d" % t for t in r["applies"])) for r in c["rules"])))
        said = []
        for op in c["ops"]:
            try:
                if op[0] == "r":
                    said.append(show(ph.simulate_removal("p%d" % op[1])))
                elif op[0] == "m":
                    said.append(show(ph.simulate_merge("p%d" % op[1], "p%d" % op[2])))
                elif op[0] == "x":
                    said.append(show(ph.simulate_restructure("p%d" % op[1], op[2])))
                elif op[0] == "q":
                    qs = ph.generate_questions()
                    assert qs == ph.questions()
                    said.append(",".join("%s:%s:%s:%d" % (kinds[q.kind.value], num(q.target), num(q.other), q.weight) for q in qs) or "-")
                elif op[0] == "p":
                    p = ph.propose("t", [change(ch) for ch in op[1]])
                    said.append("%d:%s" % (impacts.index(p.impact.value), p.recommendation.value))
                else:
                    said.append("%d/%d" % (len(ph.simulations()), len(ph.proposals())))
            except ValueError:
                said.append("refused")
        out.append(" ; ".join(said))
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261208)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("PhilosopherDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "philosopher_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "philosopher_diff_go"), cases)
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    refused = sum(row.count("refused") for row in lean)
    asked = sum(part.count(":") // 3 for row in lean for part in row.split(" ; ") if part[:2] in ("f:", "n:", "d:", "m:", "c:"))
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d operations, %d refused, %d questions asked)"
              % (lang, n - len(diffs), n, ops, refused, asked))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
