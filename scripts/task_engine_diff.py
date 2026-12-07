"""Compare the task engine with its Lean definition, on random cases.

The task engine's rules (proofs/lean/Uncode/Level4.lean: a step starts only when every dependency
has completed, a step is tried at most retries + 1 times, a wave that ends with a failure stops the
workflow, a workflow that succeeds ran every step, a dependency on a missing step or a cycle is
refused) are about `Uncode.L4.tRunAll` and `Uncode.L4.tAccepted`. This runs those definitions,
through Lean's interpreter (proofs/lean/diff/TaskEngineDiff.lean), beside the engine in Python,
TypeScript and Go, one step at a time (concurrency 1), and compares: refused or not, the tries in
order, how each step ended, and the result. The models of the rules in Rust and lunna answer the
same cases (they run no step functions: they are told how often each step fails). Not a proof that
the code is right: a check that they agree.

    python3 scripts/task_engine_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

Human steps, pausing, cancelling and the values passed between steps are outside the model.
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
    n = rng.randint(1, 6)
    steps = []
    for i in range(n):
        deps = sorted(set(rng.randrange(i) for _ in range(rng.randint(0, min(i, 2))))) if i else []
        if rng.random() < 0.06:
            deps.append(rng.choice([n, i]))          # a missing step, or a cycle through itself
        if rng.random() < 0.05 and i + 1 < n:
            deps.append(i + 1)                         # depends on a later step: fine unless it loops back
        steps.append({"deps": deps, "fails": rng.choice([0, 0, 0, 1, 2, 3])})
    return {"retries": rng.randint(0, 2), "steps": steps}


def lean_line(c):
    return "%d ; %s" % (c["retries"], " ".join("%s/%d" % (".".join(map(str, s["deps"])) or "-", s["fails"]) for s in c["steps"]))


def run_lean(cases):
    return lean_rows("TaskEngineDiff", [lean_line(c) for c in cases])


def said(n, tries, succeeded, ok):
    ends = "".join("d" if i in succeeded else ("f" if ("t%d" % i) in tries else "-") for i in range(n))
    return ",".join(tries) + "|" + ends + "|" + ("ok" if ok else "failed")


def run_python(cases, tm=None):
    if tm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("te_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "task-engine", "__init__.py"))
        tm = importlib.util.module_from_spec(spec)
        sys.modules["te_for_diff"] = tm
        spec.loader.exec_module(tm)

    async def one(c):
        tries, succeeded = [], set()
        e = tm.task_engine(tm.TaskEngineConfig(concurrency=1, retries=c["retries"]))

        def fn(i, fails):
            count = [0]

            def f(_x):
                tries.append("t%d" % i)
                count[0] += 1
                if count[0] <= fails:
                    raise RuntimeError("not yet")
                succeeded.add(i)
                return i
            return f
        steps = [tm.Step(name="s%d" % i, fn=fn(i, s["fails"]), depends_on=["s%d" % d for d in s["deps"]])
                 for i, s in enumerate(c["steps"])]
        try:
            e.define("w", steps)
        except ValueError:
            return "refused"
        r = await e.run("w", 0)
        return said(len(steps), tries, succeeded, isinstance(r, tm.Ok))

    async def bounded(c):
        # A run that never ends is a disagreement too, not a check that waits for ever.
        try:
            return await asyncio.wait_for(one(c), 5)
        except asyncio.TimeoutError:
            return "hung"

    return [asyncio.run(bounded(c)) for c in cases]


def lunna_model(level, name):
    """The lunna interpreter and a way to call the functions of one lunna model by name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_for_diff", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    sys.setrecursionlimit(100000)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", level, name + ".lunna")).env

    def fn(f):
        def go(*args):
            lunna.STEPS[0] = 0
            return lunna.call(lunna.lookup(env, f, 0), list(args))
        return go
    return fn


def run_models(cases):
    """The Rust and lunna task engines are the model of the rules: told how often each step fails."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_example("uncode-level4", "task_engine_diff", "".join(lean_line(c) + "\n" for c in cases)).split("\n")[:len(cases)]
    fn = lunna_model("level-4", "task_engine")
    accepted, run = fn("accepted"), fn("run")
    ends = {"done": "d", "failed": "f", "pending": "-"}
    rows = []
    for c in cases:
        steps = tuple({"deps": tuple(s["deps"]), "fails": s["fails"]} for s in c["steps"])
        if not accepted(steps):
            rows.append("refused")
            continue
        r = run(c["retries"], steps)
        rows.append(",".join("t%d" % i for i in r["tries"]) + "|" + "".join(ends[e] for e in r["st"]) + "|" + r["result"])
    out["lunna (model)"] = rows
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "task_engine_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "task_engine_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    refused = sum(r == "refused" for r in lean)
    failed = sum(r.endswith("|failed") for r in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d refused, %d failed)" % (lang, n - len(diffs), n, refused, failed))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
