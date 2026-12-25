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
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_case(rng):
    stages = []
    for _ in range(rng.randint(0, 4)):
        kind = rng.choice("akf")
        stages.append(kind + str(rng.randint(0, 5) if kind == "a" else rng.randint(2, 7)))
    return {"policy": rng.choice(["stop", "skip", "dead"]), "dedup": rng.random() < 0.5, "loadMod": rng.randint(2, 30),
            "stages": stages, "records": [rng.randint(0, 20) for _ in range(rng.randint(0, 14))]}


def lean_line(c):
    return "%s %d %d ; %s ; %s" % (c["policy"], int(c["dedup"]), c["loadMod"], " ".join(c["stages"]), " ".join(map(str, c["records"])))


def said(loaded, dead, p, f, s):
    return "%s | %s | %d %d %s" % (",".join(map(str, loaded)), ",".join(map(str, sorted(dead))), p, f, s)


def run_python(cases):
    dm = python_brick(4, "data-pipeline")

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


def run_models(cases):
    """The Rust and lunna data pipelines are the model of the rules: stages and the load as values."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(4, "data_pipeline", [lean_line(c) for c in cases])
    run = lunna_model(4, "data_pipeline")("run")
    kinds = {"a": "add", "k": "keep", "f": "fail"}
    rows = []
    for c in cases:
        cfg = {"dedup": c["dedup"], "load_mod": c["loadMod"], "policy": c["policy"],
               "stages": tuple({"kind": kinds[s[0]], "n": int(s[1:])} for s in c["stages"])}
        st = run(cfg, tuple(c["records"]))
        rows.append(said(st["loaded"], st["dead"], st["processed"], st["failed"], st["skipped"]))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("DataPipelineDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("data_pipeline", cases), **run_models(cases)}
    failures = sum(int(r.split("|")[2].split()[1]) for r in lean)
    # TypeScript keeps no count of skipped records: its last field is "-" and is not compared.
    want = lambda lang: [r.rsplit(" ", 1)[0] for r in lean] if lang == "typescript" else lean
    sys.exit(1 if report(langs, want, lambda i: lean_line(cases[i]), "%d failed records" % failures) else 0)


if __name__ == "__main__":
    main()
