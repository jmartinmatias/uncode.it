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
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_case(rng):
    def stage():
        retry = rng.choice([0, 0, 1, 2, 3])
        fails = rng.choice([0, 0, 0, 1, 2, 3, 4])
        return "%d,%d,%d,%s,%s" % (fails, rng.randint(0, 9), retry, rng.choice("vvvvvx"), rng.choice("rrn"))
    return {"input": rng.randint(0, 50), "stages": [stage() for _ in range(rng.randint(0, 6))]}


def lean_line(c):
    return "%d ; %s" % (c["input"], " ".join(c["stages"]))


def run_python(cases):
    pm = python_brick(3, "pipeline")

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
        out["rust (model)"] = rust_rows(3, "pipeline", [lean_line(c) for c in cases])
    fn = lunna_model(3, "pipeline")
    rows = []
    for c in cases:
        stages = []
        for w in c["stages"]:
            fails, add, retry, valid, rb = w.split(",")
            stages.append(fn("stage")(int(fails), int(add), int(retry), valid == "v", rb == "r"))
        r = fn("p_run")(tuple(stages), 0, c["input"], ())
        said = "ok%d" % r["out"]["ok"] if "ok" in r["out"] else "err%d@%d" % (r["out"]["err"], r["out"]["input"])
        rows.append(said + "/" + ",".join("%s%d" % (m["m"], m["at"]) for m in r["marks"]))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("PipelineDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("pipeline", cases)}
    models = run_models(cases)
    langs.update(models)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "a stage is its numbers; no function is called" if lang in models else "") else 0)


if __name__ == "__main__":
    main()
