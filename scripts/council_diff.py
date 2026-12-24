"""Compare the council's scoring with its Lean definition, on random cases.

The council's rules (proofs/lean/Uncode/Level6.lean: a score is between 0 and 1 and a member that
failed scores 0; the aggregate is between 0 and 1; a weight of 0 counts for nothing; a better score
never turns a pass into a fail; by unanimity the council passes exactly when every member does; the
feedback names exactly the failing members) are about `Uncode.L6.coOverall`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/CouncilDiff.lean), beside the council in
Python, TypeScript and Go, with members whose evaluators give chosen scores (out of range ones and
failures included), and compares the verdict, the aggregate (exactly, as the weighted sum), which
members failed, and that each member was asked once. The Rust and lunna councils are models of the
scoring (pure functions, no evaluator to call): they answer the verdict, the weighted sum, the
weights and the failing members on the same cases; that each member is asked once is not theirs to
answer. Not a proof that the code is right: a check that they agree.

    python3 scripts/council_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

LENSES = ["correctness", "style", "completeness", "performance", "composability"]


def some_case(rng):
    members = []
    for _ in range(rng.randint(1, 5)):
        r = rng.random()
        raw = "e" if r < 0.12 else "n" if r < 0.18 else str(rng.choice([-20, 0, 30, 50, 60, 70, 80, 100, 150]) if r < 0.3 else rng.randint(0, 100))
        members.append({"raw": raw, "weight": rng.choice([0, 1, 1, 2, 3]), "threshold": rng.choice([0, 50, 60, 70, 80])})
    return {"threshold": rng.choice([0, 50, 60, 70, 80]), "unanimous": rng.random() < 0.25, "members": members}


def lean_line(c):
    return "%d %d ; %s" % (c["threshold"], int(c["unanimous"]), " ".join("%s:%d:%d" % (m["raw"], m["weight"], m["threshold"]) for m in c["members"]))


def said(c, passed, aggregate, failing, calls):
    den = sum(m["weight"] for m in c["members"])
    line = "%s %d %d | %s" % ("true" if passed else "false", round(aggregate * den * 100), den, ",".join(map(str, failing)))
    return line if all(n == 1 for n in calls) else line + " !calls=%s" % calls


def run_python(cases):
    cm = python_brick(6, "council")

    async def one(c):
        calls = [0] * len(c["members"])

        def ev(i, raw):
            def f(artifact, criteria):
                calls[i] += 1
                if raw == "e":
                    raise RuntimeError("evaluator down")
                return {"score": float("nan") if raw == "n" else int(raw) / 100}
            return f
        ms = [cm.CouncilMemberConfig(name="m%d" % i, lens=LENSES[i], evaluate_fn=ev(i, m["raw"]), weight=m["weight"],
                                     threshold=m["threshold"] / 100) for i, m in enumerate(c["members"])]
        v = await cm.council(cm.CouncilConfig(members=ms, pass_threshold=c["threshold"] / 100,
                                              require_unanimous=c["unanimous"])).evaluate("code")
        failing = [i for i, e in enumerate(v.evaluations) if not e.passed]
        return said(c, v.passed, v.score, failing, calls)

    return [asyncio.run(one(c)) for c in cases]


def run_models(cases):
    """The Rust and lunna councils are models of the scoring: no evaluator is called, so the scores
    are given as values (a failed evaluator is `Fail` / `nothing`; NaN is a raw score of 0, as the
    Lean driver reads it)."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(6, "council", [lean_line(c) for c in cases])
    fn = lunna_model(6, "council")
    rows = []
    for c in cases:
        ms = tuple({"raw": None if m["raw"] == "e" else 0 if m["raw"] == "n" else int(m["raw"]), "weight": m["weight"],
                    "threshold": m["threshold"]} for m in c["members"])
        passed = fn("overall")({"members": ms, "threshold": c["threshold"], "unanimous": c["unanimous"]})
        rows.append("%s %d %d | %s" % ("true" if passed is True else "false", fn("num")(ms), fn("den")(ms), ",".join(map(str, fn("failing")(ms)))))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("CouncilDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("council", cases), **run_models(cases)}
    passes = sum(r.startswith("true") for r in lean)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "%d pass, %d fail%s" % (passes, n - passes, ("; the scoring only, no evaluator to ask" if lang.endswith("(model)") else ""))) else 0)


if __name__ == "__main__":
    main()
