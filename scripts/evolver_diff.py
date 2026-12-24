"""Compare the evolver's A/B decisions with their Lean definition, on random cases.

The evolver's rules (proofs/lean/Uncode/Level6.lean: the variant wins only by more than the
threshold, the control likewise, and a gap within it is a tie; the same results on both sides are a
tie; a regression is a brick whose variant score is below its control score by more than the
threshold; a strategy is applied only when the last experiment of its hypothesis was a win of the
variant) are about `Uncode.L6.evWinner`, `evRegressions` and `evApply`. This runs those definitions,
through Lean's interpreter (proofs/lean/diff/EvolverDiff.lean), beside the evolver in Python,
TypeScript and Go, on random series of experiments whose build results are given (scores on the
threshold's edge included), and compares every winner, the improvement (exactly), the regressions,
the order of analyze and what apply gives. The Rust and lunna evolvers are models of the decisions
(pure functions over given results): they answer every winner, the improvement, the regressions and
what apply gives, on the same cases. The order of analyze is not theirs to answer: it is no
definition of the Lean model either (the Lean driver works it out itself). Not a proof that the
code is right: a check that they agree.

    python3 scripts/evolver_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_side(rng, bricks):
    out = []
    for b in bricks:
        if rng.random() < 0.85:
            r = rng.random()
            score = None if r < 0.25 else rng.choice([0, 10, 20, 50, 60, 70, 80, 90, 100]) if r < 0.8 else rng.randint(0, 100)
            out.append({"brick": b, "ok": rng.random() < 0.7, "score": score})
    return out


def some_case(rng):
    exps = []
    for _ in range(rng.randint(1, 6)):
        bricks = list(range(rng.randint(0, 4)))
        exps.append({"name": rng.randrange(3), "control": some_side(rng, bricks), "variant": some_side(rng, bricks)})
    return {"threshold": rng.choice([0, 5, 10, 10, 20]), "experiments": exps}


def lean_line(c):
    side = lambda rs: ",".join("%d:%d:%s" % (r["brick"], int(r["ok"]), "-" if r["score"] is None else r["score"]) for r in rs) or "-"
    return "%d ; %s" % (c["threshold"], " ; ".join("%d/%s/%s" % (e["name"], side(e["control"]), side(e["variant"])) for e in c["experiments"]))


def scale(e):
    """The integer that turns an improvement into the gap: |control| × |variant| × 100, with an empty side as 1."""
    nc, nv = len(e["control"]), len(e["variant"])
    return (nc or 1) * (nv or 1)


def said(c, rows, order, applied):
    parts = []
    for e, (winner, improvement, regs) in zip(c["experiments"], rows):
        s = scale(e)
        parts.append("%s %d %d [%s]" % (winner, round(improvement * s * 100), s, ",".join(map(str, regs))))
    return "%s | %s | %s" % (" ".join(parts), " ".join(map(str, order)), " ".join(map(str, applied)))


def names_of(c):
    seen = []
    for e in c["experiments"]:
        if e["name"] not in seen:
            seen.append(e["name"])
    return seen


def run_python(cases):
    em = python_brick(6, "evolver")
    out = []
    for c in cases:
        ev = em.evolver(em.EvolverConfig(regression_threshold=c["threshold"] / 100))
        build = lambda rs: [em.ABBuild(primitive=str(r["brick"]), ok=r["ok"], score=None if r["score"] is None else r["score"] / 100) for r in rs]
        rows = []
        for e in c["experiments"]:
            r = ev.record(str(e["name"]), build(e["control"]), build(e["variant"]), strategy={"name": e["name"]})
            rows.append((r.winner, r.improvement, [int(p) for p in r.regressions]))
        order = [int(s.name) for s in ev.analyze()]
        # apply must give the hypothesis's own strategy: anything else is marked
        applied = [n if ev.apply(str(n)) == {"name": n} else "!%d" % n for n in names_of(c) if ev.apply(str(n)) is not None]
        out.append(said(c, rows, order, applied))
    return out


def without_order(row):
    """A row of the Lean driver without its middle part, the order of analyze: what the models answer."""
    rows, _, applied = row.split(" | ")
    return "%s | %s" % (rows, applied)


def run_models(cases):
    """The Rust and lunna evolvers are models of the decisions: winner, gap, scale, regressions and
    apply, on results given as values. They have no analyze (neither has the Lean model)."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(6, "evolver", [lean_line(c) for c in cases])
    fn = lunna_model(6, "evolver")
    rows = []
    for c in cases:
        thr, parts, hist, names = c["threshold"], [], [], []
        for e in c["experiments"]:
            ctl, var = tuple(dict(r) for r in e["control"]), tuple(dict(r) for r in e["variant"])
            w = fn("winner")(thr, ctl, var)
            parts.append("%s %d %d [%s]" % (w, fn("gap")(ctl, var), fn("scale")(ctl, var), ",".join(map(str, fn("regressions")(thr, ctl, var)))))
            hist.append({"name": e["name"], "winner": w})
            if e["name"] not in names:
                names.append(e["name"])
        rows.append("%s | %s" % (" ".join(parts), " ".join(str(x) for x in names if fn("apply")(tuple(hist), x) is True)))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("EvolverDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("evolver", cases), **run_models(cases)}
    wins = {}
    for r in lean:
        for w in r.split(" | ")[0].split("] "):
            k = w.strip().split(" ")[0]
            wins[k] = wins.get(k, 0) + 1
    counted = ", ".join("%s %d" % kv for kv in sorted(wins.items()))
    want = lambda lang: [without_order(r) for r in lean] if lang.endswith("(model)") else lean
    note = lambda lang: counted + ("; winners, improvement, regressions and apply, not the order of analyze" if lang.endswith("(model)") else "")
    sys.exit(1 if report(langs, want, lambda i: lean_line(cases[i]), note) else 0)


if __name__ == "__main__":
    main()
