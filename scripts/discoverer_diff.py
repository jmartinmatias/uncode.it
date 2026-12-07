"""Compare the discoverer with its Lean definitions, on random registries.

The rules (proofs/lean/Uncode/Level8.lean, `discoverer_*`: a gap is exactly a pair of two different
names that at least the threshold of primitives compose from, that no primitive composes from
alone, and whose joined name is free; the gaps come most frequent first; the suggested level is one
above the highest primitive of either name; a gap gets one proposal; a draft that is submitted is
accepted or rejected as the council says, and that is final) are about `Uncode.L8.dsGaps`,
`dsLevel`, `dsPropose` and `dsSubmit`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/DiscovererDiff.lean), beside the discoverer in Python, TypeScript and Go, on
random registries that are added and removed while gaps are scanned and proposals made and
submitted, and compares every answer. Not a proof that the code is right: a check that they agree.

    python3 scripts/discoverer_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def some_prim(rng, wide):
    top = 7 if wide else 5
    # few names, so that pairs come back often; a name twice in a composition now and then
    deps = [rng.randrange(1, top) for _ in range(rng.choice([0, 1, 2, 2, 2, 3, 3, 4]))]
    r = rng.random()
    if r < 0.12:   # a primitive named as a pair would be: its joined name is taken
        a, b = sorted(rng.sample(range(1, top), 2))
        name = 100 * a + b
    else:
        name = rng.randrange(1, top + 2)
    return {"name": name, "level": rng.randrange(0, 6), "deps": deps}


def some_case(rng):
    wide = rng.random() < 0.4
    regs = {k: [some_prim(rng, wide) for _ in range(rng.randint(0, 9))] for k in range(1, rng.randint(2, 5))}
    ops, made = [], 0
    for _ in range(rng.randint(3, 14)):
        r = rng.random()
        if r < 0.3:
            ops.append(["o", rng.choice(list(regs))])
        elif r < 0.38:
            ops.append(["u", rng.choice(list(regs))])
        elif r < 0.6:
            ops.append(["g"])
        elif r < 0.8:
            ops.append(["p"])
            made += 3
        else:
            ops.append(["s", rng.randint(1, max(2, min(made, 6))), rng.randint(0, 1)])
    return {"th": rng.choice([1, 2, 2, 3]), "regs": regs, "ops": ops}


def lean_line(c):
    regs = ["e %d %s" % (k, "/".join("%d:%d:%s" % (p["name"], p["level"], ".".join(map(str, p["deps"])) or "-") for p in ps))
            for k, ps in c["regs"].items()]
    return "%d ; %s" % (c["th"], " ; ".join(regs + [" ".join(map(str, o)) for o in c["ops"]]))


def name(k):
    return "p%d" % k if k < 100 else "p%d-p%d" % divmod(k, 100)


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-8", "discoverer", "__init__.py")
    spec = importlib.util.spec_from_file_location("discoverer_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["discoverer_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, dm=None):
    dm = dm or load_python()
    out = []
    for c in cases:
        d = dm.Discoverer(dm.DiscovererConfig(gap_threshold=c["th"]))
        said = []
        for op in c["ops"]:
            if op[0] == "o":
                prims = [dm.RegistryPrimitive(name=name(p["name"]), level=p["level"], composes_from=tuple(name(x) for x in p["deps"]))
                         for p in c["regs"][op[1]]]
                try:
                    d.add_registry(dm.DiscovererRegistry("e%d" % op[1], lambda prims=prims: prims))
                except ValueError:
                    pass
                said.append("ok")
            elif op[0] == "u":
                said.append(str(d.remove_registry("e%d" % op[1])).lower())
            elif op[0] == "g":
                d.scan()
                said.append(",".join("%s-%s:%d:%d" % (g.pair[0][1:], g.pair[1][1:], g.frequency, g.suggested_level) for g in d.gaps()) or "-")
            elif op[0] == "p":
                d.propose()
                said.append(",".join("%s-%s:%s" % (p.gap.pair[0][1:], p.gap.pair[1][1:], p.status.value) for p in d.proposals()) or "-")
            else:
                try:
                    said.append(d.submit("proposal-%d" % op[1], lambda _p, ok=bool(op[2]): dm.CouncilVerdict(ok, 1.0)).status.value)
                except (KeyError, ValueError):
                    said.append("refused")
        out.append(" ; ".join(said))
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261207)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("DiscovererDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "discoverer_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "discoverer_diff_go"), cases)
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    gaps = sum(row.count(":draft") + row.count(":accepted") + row.count(":rejected") for row in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d operations, %d proposals listed)" % (lang, n - len(diffs), n, ops, gaps))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
