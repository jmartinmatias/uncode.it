"""Compare the pipeline with its Lean definition, on random cases.

The pipeline's rules (proofs/lean/Uncode/Level3.lean: stages run in order on the previous output, a
stage is tried at most retry + 1 times, a stage that fails validation is never tried, a failure
names the stage and its input and runs nothing after it, completed stages are rolled back newest
first) are about `Uncode.L3.pRun`. This runs that definition, through Lean's interpreter
(proofs/lean/diff/PipelineDiff.lean), beside the pipeline in Python, TypeScript and Go, and checks
the result and the order of starts, tries, completions and rollbacks. The pipeline models in Rust
and lunna (a stage there is its numbers, not a function that is called) answer the same: result
and marks. Not a proof that the code is right: a check that they agree.

    python3 scripts/pipeline_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

Starts and completions are heard through each pipeline's own events; tries, validation and rollback
are the stage's own functions.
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
    def stage():
        retry = rng.choice([0, 0, 1, 2, 3])
        fails = rng.choice([0, 0, 0, 1, 2, 3, 4])
        return "%d,%d,%d,%s,%s" % (fails, rng.randint(0, 9), retry, rng.choice("vvvvvx"), rng.choice("rrn"))
    return {"input": rng.randint(0, 50), "stages": [stage() for _ in range(rng.randint(0, 6))]}


def lean_line(c):
    return "%d ; %s" % (c["input"], " ".join(c["stages"]))


def run_lean(cases):
    return lean_rows("PipelineDiff", [lean_line(c) for c in cases])


def load_python():
    sys.path.insert(0, os.path.join(ROOT, "implementations", "python", "level-3"))
    import pipeline as pm
    return pm


def run_python(cases, pm=None):
    pm = pm or load_python()

    async def one(c):
        marks = []
        b = pm.pipeline()
        for i, w in enumerate(c["stages"]):
            fails, add, retry, valid, rb = w.split(",")
            fails, add, retry = int(fails), int(add), int(retry)
            count = [0]

            def fn(x, i=i, fails=fails, add=add, count=count):
                marks.append("t%d" % i)
                count[0] += 1
                if count[0] <= fails:
                    raise RuntimeError("not yet")
                return x + add
            opts = pm.StageOptions(
                retry=retry,
                validate=(lambda x: pm.Ok(x)) if valid == "v" else (lambda x: pm.Err("invalid")),
                rollback=(lambda inp, out, i=i: marks.append("u%d" % i)) if rb == "r" else None)
            b = b.stage("s%d" % i, fn, opts)
        p = b.build()
        p.on("stage:start", lambda d: marks.append("s" + d["stage"][1:]))
        p.on("stage:complete", lambda d: marks.append("d" + d["stage"][1:]))
        r = await p.run(c["input"])
        if r.is_ok():
            said = "ok%d" % r.unwrap()
        else:
            e = r.unwrap_err()
            said = "err%s@%d" % (e.stage[1:], e.input)
        return said + "/" + ",".join(marks)

    return [asyncio.run(one(c)) for c in cases]


def run_models(cases):
    """The pipeline models in Rust and lunna: a stage is its five numbers, no function is called."""
    out = {}
    if shutil.which("cargo"):
        printed = rust_example("uncode-level3", "pipeline_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = printed.split("\n")[:len(cases)]
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_pd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-3", "pipeline.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    rows = []
    for c in cases:
        stages = []
        for w in c["stages"]:
            fails, add, retry, valid, rb = w.split(",")
            stages.append(fn("stage")(int(fails), int(add), int(retry), valid == "v", rb == "r"))
        lunna.STEPS[0] = 0
        r = fn("p_run")(tuple(stages), 0, c["input"], ())
        said = "ok%d" % r["out"]["ok"] if "ok" in r["out"] else "err%d@%d" % (r["out"]["err"], r["out"]["input"])
        rows.append(said + "/" + ",".join("%s%d" % (m["m"], m["at"]) for m in r["marks"]))
    out["lunna (model)"] = rows
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "pipeline_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "pipeline_diff_go"), cases)
    models = run_models(cases)
    langs.update(models)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition%s" % (lang, n - len(diffs), n, " (a stage is its numbers; no function is called)" if lang in models else ""))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
