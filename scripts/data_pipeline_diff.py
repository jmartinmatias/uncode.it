"""Compare the data-pipeline with its Lean definition, on random cases.

The data pipeline's rules (proofs/lean/Uncode/Level4.lean: the stages run in order; until the run
stops every record is processed, failed or skipped, exactly one of them; under `stop` the first
failure ends the run; under `skip` and `dead` every record is counted; the dead letter holds
exactly the failed records; with deduplication no record goes in twice; a loaded value came out
of the stages; a record a stage drops is not loaded) are about `Uncode.L4.dStep`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/DataPipelineDiff.lean), beside the data
pipeline in Python, TypeScript and Go, and compares what was loaded and in what order, the dead
letter, and the counts. The models of the rules in Rust and lunna answer the same cases (their
stages and their load are the three kinds of the Lean definition, as values, not functions passed
in). Not a proof that the code is right: a check that they agree.

    python3 scripts/data_pipeline_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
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
    stages = []
    for _ in range(rng.randint(0, 4)):
        kind = rng.choice("akf")
        stages.append(kind + str(rng.randint(0, 5) if kind == "a" else rng.randint(2, 7)))
    return {"policy": rng.choice(["stop", "skip", "dead"]), "dedup": rng.random() < 0.5, "loadMod": rng.randint(2, 30),
            "stages": stages, "records": [rng.randint(0, 20) for _ in range(rng.randint(0, 14))]}


def lean_line(c):
    return "%s %d %d ; %s ; %s" % (c["policy"], int(c["dedup"]), c["loadMod"], " ".join(c["stages"]), " ".join(map(str, c["records"])))


def run_lean(cases):
    return lean_rows("DataPipelineDiff", [lean_line(c) for c in cases])


def said(loaded, dead, p, f, s):
    return "%s | %s | %d %d %s" % (",".join(map(str, loaded)), ",".join(map(str, sorted(dead))), p, f, s)


def run_python(cases, dm=None):
    if dm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("dp_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "data-pipeline", "__init__.py"))
        dm = importlib.util.module_from_spec(spec)
        sys.modules["dp_for_diff"] = dm
        spec.loader.exec_module(dm)

    def stage(s):
        k, n = s[0], int(s[1:])
        if k == "a":
            return dm.StageConfig(s, lambda v: v + n)
        if k == "k":
            return dm.StageConfig(s, lambda v: v, filter_fn=lambda v: v % n != 0)

        def fail(v):
            if v % n == 0:
                raise ValueError("fail")
            return v
        return dm.StageConfig(s, fail)

    async def one(c):
        loaded = []

        def load(v):
            if v % c["loadMod"] == 0:
                raise IOError("load")
            loaded.append(v)
        dp = dm.data_pipeline(dm.DataPipelineConfig(
            sources={"s": dm.SourceConfig("s", lambda: list(c["records"]))}, stages=[stage(s) for s in c["stages"]],
            destinations={"d": dm.DestConfig("d", load)}, error_policy={"dead": "dead-letter"}.get(c["policy"], c["policy"]),
            dedup=c["dedup"]))
        done = asyncio.Event()
        dp.on("pipeline:complete", lambda _: done.set())
        await dp.start()
        await asyncio.wait_for(done.wait(), 10)
        st = dp.status()
        return said(loaded, [d["record"] for d in dp.dead_letter()], st["processed"], st["failed"], st["skipped"])

    return [asyncio.run(one(c)) for c in cases]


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
    """The Rust and lunna data pipelines are the model of the rules: stages and the load as values."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_example("uncode-level4", "data_pipeline_diff", "".join(lean_line(c) + "\n" for c in cases)).split("\n")[:len(cases)]
    run = lunna_model("level-4", "data_pipeline")("run")
    kinds = {"a": "add", "k": "keep", "f": "fail"}
    rows = []
    for c in cases:
        cfg = {"dedup": c["dedup"], "load_mod": c["loadMod"], "policy": c["policy"],
               "stages": tuple({"kind": kinds[s[0]], "n": int(s[1:])} for s in c["stages"])}
        st = run(cfg, tuple(c["records"]))
        rows.append(said(st["loaded"], st["dead"], st["processed"], st["failed"], st["skipped"]))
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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "data_pipeline_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "data_pipeline_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    failures = sum(int(r.split("|")[2].split()[1]) for r in lean)
    for lang, got in langs.items():
        # TypeScript keeps no count of skipped records: its last field is "-" and is not compared.
        cut = (lambda r: r.rsplit(" ", 1)[0]) if lang == "typescript" else (lambda r: r)
        diffs = [i for i in range(n) if got[i] != cut(lean[i])]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d failed records)" % (lang, n - len(diffs), n, failures))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
