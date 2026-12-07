"""Compare the observer with its Lean definition, on random cases.

The observer's rules (proofs/lean/Uncode/Level8.lean: a pattern is exactly a pair of two different
primitives that at least `patternThreshold` contexts compose from, and its frequency is how many do;
the patterns come most frequent first; a merge candidate is a pattern seen in more than twice the
threshold whose primitives share a tag; a deprecation candidate is a live primitive used by fewer
than `deprecationThreshold` contexts; a score is an outlier when it is more than two standard
deviations from the mean, which no common shift of the scores changes and which never happens when
all scores are equal) are about `Uncode.L8`'s `obPatterns`, `obMerge`, `obDeprecation` and
`obOutlier`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/ObserverDiff.lean), beside the observer in Python, TypeScript and Go, on random
ecosystems observed and unobserved, and compares every answer. The Rust and lunna observers are
models of what is seen in a pool of primitives (pure functions; names and tags are numbers, as in
the Lean model): they answer every operation of every case, on the pool the observed ecosystems
make, which the driver keeps as the Lean driver does. Not a proof that the code is right: a check
that they agree.

    python3 scripts/observer_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_prim(rng, wide):
    # few names, so that pairs come back often; the same name twice in a composition now and then
    deps = [rng.randrange(1, 5 if not wide else 7) for _ in range(rng.choice([0, 1, 2, 2, 3, 3, 4]))]
    # scores mostly close together, now and then far off, so that outliers happen
    r = rng.random()
    score = None if r < 0.25 else rng.randrange(290, 311) if r < 0.9 else rng.choice([5, 600, 900, rng.randrange(1, 500)])
    return {"name": rng.randrange(1, 7), "deps": deps, "tags": rng.sample([1, 2, 3] if wide else [1, 2], rng.randint(0, 2)),
            "score": score, "deprecated": rng.random() < 0.15}


def some_case(rng):
    wide = rng.random() < 0.4
    ecos = {k: [some_prim(rng, wide) for _ in range(rng.randint(0, 10))] for k in range(1, rng.randint(2, 5))}
    if rng.random() < 0.15:
        # four scores the same and one other: that one is exactly two standard deviations off,
        # which is not an outlier (more than two)
        a, b = rng.randrange(100, 400), rng.randrange(1, 500)
        ecos[max(ecos) + 1] = [dict(some_prim(rng, wide), score=s) for s in (a, a, a, a, b)]
    ops = []
    for _ in range(rng.randint(2, 12)):
        r = rng.random()
        if r < 0.4:
            ops.append(["o", rng.choice(list(ecos))])
        elif r < 0.5:
            ops.append(["u", rng.choice(list(ecos))])
        else:
            ops.append([rng.choice(["p", "m", "d", "a"])])
    return {"th": rng.choice([1, 2, 3]), "dth": rng.choice([0, 1, 2]), "ecos": ecos, "ops": ops}


def fmt(xs):
    return ".".join(map(str, xs)) or "-"


def lean_line(c):
    ecos = ["e %d %s" % (k, "/".join("%d:%s:%s:%s:%d" % (p["name"], fmt(p["deps"]), fmt(p["tags"]),
            "-" if p["score"] is None else p["score"], int(p["deprecated"])) for p in ps)) for k, ps in c["ecos"].items()]
    ops = [" ".join(map(str, o)) for o in c["ops"]]
    return "%d %d ; %s" % (c["th"], c["dth"], " ; ".join(ecos + ops))


def run_lean(cases):
    return lean_rows("ObserverDiff", [lean_line(c) for c in cases])


def name(k):
    return "p%d" % k


def show_pairs(pats):
    """pats: (a, b, frequency, ecosystems) with names as the code gives them."""
    return ",".join("%s-%s:%d:%s" % (a[1:], b[1:], f, ".".join(e[1:] for e in sorted(es, key=lambda e: int(e[1:]))))
                    for a, b, f, es in pats) or "-"


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-8", "observer", "__init__.py")
    spec = importlib.util.spec_from_file_location("observer_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["observer_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, om=None):
    om = om or load_python()
    out = []
    for c in cases:
        ob = om.Observer(om.ObserverConfig(pattern_threshold=c["th"], deprecation_threshold=c["dth"]))
        said = []
        for op in c["ops"]:
            if op[0] == "o":
                ob.add_ecosystem("e%d" % op[1], [om.PrimitiveSnapshot(
                    name=name(p["name"]), level=1, lang="python", score=p["score"],
                    composes_from=tuple(name(d) for d in p["deps"]), tags=tuple("t%d" % t for t in p["tags"]),
                    deprecated=p["deprecated"]) for p in c["ecos"][op[1]]])
                said.append("ok")
            elif op[0] == "u":
                said.append(str(ob.remove_ecosystem("e%d" % op[1])).lower())
            elif op[0] == "p":
                said.append(show_pairs([(*sorted(p.primitives, key=lambda n: int(n[1:])), p.frequency, p.ecosystems) for p in ob.detect_patterns()]))
            elif op[0] == "m":
                said.append(show_pairs([(*sorted(p.primitives, key=lambda n: int(n[1:])), p.frequency, p.ecosystems) for p in ob.merge_candidates()]))
            elif op[0] == "d":
                said.append(",".join(n[1:] for n in ob.deprecation_candidates()) or "-")
            else:
                said.append(",".join(n[1:] for n in ob.score_outliers()) or "-")
        out.append(" ; ".join(said))
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def run_models(cases):
    """The Rust and lunna observers are models of what is seen in a pool: the observed ecosystems
    are kept here (and in the Rust driver) as the Lean driver keeps them, and the model is asked
    about the pool they make."""
    out = {}
    if shutil.which("cargo"):
        text = rust_example("uncode-level8", "observer_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = text.split("\n")[:len(cases)]
    spec = importlib.util.spec_from_file_location("lunna_observer", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-8", "observer.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    nums = lambda xs: ",".join(map(str, xs)) or "-"

    def pairs(pool, ps):
        return ",".join("%d-%d:%d:%s" % (x["a"], x["b"], fn("freq", pool, x["a"], x["b"]), ".".join(map(str, sorted(
            {p["eco"] for p in pool if x["a"] in p["deps"] and x["b"] in p["deps"]})))) for x in ps) or "-"
    rows = []
    for c in cases:
        ecos = {k: tuple({"eco": k, "name": p["name"], "deps": tuple(p["deps"]), "tags": tuple(p["tags"]), "score": p["score"],
                          "deprecated": p["deprecated"]} for p in ps) for k, ps in c["ecos"].items()}
        seen, said = [], []
        for op in c["ops"]:
            pool = tuple(p for k in seen for p in ecos[k])
            if op[0] == "o":
                if op[1] not in seen:
                    seen.append(op[1])
                said.append("ok")
            elif op[0] == "u":
                said.append(str(op[1] in seen).lower())
                seen = [k for k in seen if k != op[1]]
            elif op[0] == "p":
                said.append(pairs(pool, fn("patterns", c["th"], pool)))
            elif op[0] == "m":
                said.append(pairs(pool, fn("merge", c["th"], pool)))
            elif op[0] == "d":
                said.append(nums(fn("deprecation", c["dth"], pool)))
            else:
                xs = tuple(p["score"] for p in pool if p["score"] is not None)
                said.append(nums(p["name"] for p in pool if p["score"] is not None and fn("outlier", xs, p["score"]) is True))
        rows.append(" ; ".join(said))
    out["lunna (model)"] = rows
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "observer_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "observer_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d operations)" % (lang, n - len(diffs), n, ops))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
