"""Compare the factory's build loop with its Lean definition, on random cases.

The factory's rules (proofs/lean/Uncode/Level6.lean: a locked brick is not built again; a build tries
at most maxRetries + 1 times, touches no other brick, and ends locked or failed, failed only when
every try was used and none reached the lock threshold; a build locks at the first good try; a
locked brick stays locked; levels go in order, and a level that is not all locked stops the rest)
are about `Uncode.L6.faBuild` and `faBuildAll`. This runs those definitions, through Lean's
interpreter (proofs/lean/diff/FactoryDiff.lean), beside the factory in Python, TypeScript and Go,
with builders and evaluators given by the test (scores and failures on chosen tries), and compares
every brick's state, its tries in its last build, and the builder's calls in all. The Rust and
lunna factories are models of the build loop (the tries are given as values, no builder is called):
they answer the same three things for every brick, on the same cases. Not a proof that the code is
right: a check that they agree.

    python3 scripts/factory_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    n_levels = rng.randint(1, 3)
    levels, p = [], 0
    for _ in range(n_levels):
        k = rng.randint(1, 3)
        levels.append(list(range(p, p + k)))
        p += k
    tries = [[rng.choice(["e", "e", str(rng.randint(0, 100)), str(rng.choice([79, 80, 85, 95]))]) for _ in range(rng.randint(0, 5))] for _ in range(p)]
    ops = [rng.choice(["all", "all", "b%d" % rng.randrange(p)]) for _ in range(rng.randint(1, 4))]
    return {"retries": rng.randint(0, 3), "threshold": rng.choice([50, 80, 80, 90]), "levels": levels, "tries": tries, "ops": ops}


def lean_line(c):
    lv = " / ".join(",".join(map(str, g)) for g in c["levels"])
    tr = " ".join(",".join(t) or "-" for t in c["tries"])
    return "%d %d ; %s ; %s ; %s" % (c["retries"], c["threshold"], lv, tr, " ".join(c["ops"]))


def run_lean(cases):
    return lean_rows("FactoryDiff", [lean_line(c) for c in cases])


def try_of(c, p, k):
    """The k-th try of brick p: None when it fails, else its score in hundredths."""
    t = c["tries"][p]
    if k >= len(t) or t[k] == "-":
        return 0
    return None if t[k] == "e" else int(t[k])


def run_python(cases, fm=None):
    if fm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("factory_for_diff", os.path.join(ROOT, "implementations", "python", "level-6", "factory", "__init__.py"))
        fm = importlib.util.module_from_spec(spec)
        sys.modules["factory_for_diff"] = fm
        spec.loader.exec_module(fm)

    async def one(c):
        n = len(c["tries"])
        calls = [0] * n
        level_of = {p: i for i, g in enumerate(c["levels"]) for p in g}

        def builder(p):
            def b(spec):
                k = calls[p]
                calls[p] += 1
                s = try_of(c, p, k)
                if s is None:
                    raise RuntimeError("build failed")
                return s
            return b
        targets = [fm.BuildTarget(name="p%d" % p, spec="s", builder_fn=builder(p), validator_fn=lambda out: out / 100,
                                  depends_on=["p%d" % q for q in (c["levels"][level_of[p] - 1] if level_of[p] > 0 else [])])
                   for p in range(n)]
        f = fm.factory(fm.FactoryConfig(targets=targets, max_retries=c["retries"], lock_threshold=c["threshold"] / 100))
        for op in c["ops"]:
            if op == "all":
                await f.build_all()
            else:
                await f.build_one("p" + op[1:])
        out = []
        for p in range(n):
            r = f.result("p%d" % p)
            state = "pending" if r is None else "locked" if f.is_locked("p%d" % p) else "failed"
            out.append("%s:%d:%d" % (state, 0 if r is None else r.attempts, calls[p]))
        return " ".join(out)

    return [asyncio.run(one(c)) for c in cases]


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def run_models(cases):
    """The Rust and lunna factories are models of the build loop: the tries of each brick are given
    as values (a failed try is `None` / `nothing`), where the other three are given builders."""
    out = {}
    if shutil.which("cargo"):
        text = rust_example("uncode-level6", "factory_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = text.split("\n")[:len(cases)]
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_factory", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-6", "factory.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    rows = []
    for c in cases:
        n = len(c["tries"])
        cfg = {"levels": tuple(tuple(g) for g in c["levels"]), "retries": c["retries"], "threshold": c["threshold"],
               "tries": tuple(tuple(None if t == "e" else int(t) for t in ts) for ts in c["tries"])}
        st = fn("start", n)
        for op in c["ops"]:
            st = fn("build_all", cfg, st) if op == "all" else fn("strip", fn("build", cfg, st, int(op[1:])))
        rows.append(" ".join("%s:%d:%d" % (st["state"][p], st["attempts"][p], st["calls"][p]) for p in range(n)))
    out["lunna (model)"] = rows
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "factory_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "factory_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    states = {}
    for r in lean:
        for s in r.split():
            states[s.split(":")[0]] = states.get(s.split(":")[0], 0) + 1
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        note = "; the tries given as values, no builder to call" if lang.endswith("(model)") else ""
        print("%-14s %d of %d cases agree with the Lean definition (bricks: %s%s)" % (lang, n - len(diffs), n, ", ".join("%s %d" % kv for kv in sorted(states.items())), note))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
