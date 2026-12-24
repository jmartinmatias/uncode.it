"""Compare the middleware with its Lean definition, on random cases.

The middleware's rules (proofs/lean/Uncode/Level3.lean: the onion order, a layer that stops or fails
runs nothing after it, an error inside comes out as an error) are about `Uncode.L3.mwRun`. This runs
that definition, through Lean's interpreter (proofs/lean/diff/MiddlewareDiff.lean), beside the
middleware in Python, TypeScript and Go, with layers that pass on (changing input and output), stop,
fail before calling the next, or fail after it; and checks the answer and the order in which layers
were entered and left. The middleware models in Rust and lunna (a layer there is its plan, not a
function that is called) answer the same. Not a proof that the code is right: a check that they agree.

    python3 scripts/middleware_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

The innermost answer is the input itself: Python and TypeScript do that when the chain runs out;
Go's chain is given a handler that does it. Go's failures are returned errors, as Go writes them.
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_case(rng):
    def layer():
        k = rng.choice("pppppsfF")
        return {"p": "p%d,%d" % (rng.randint(0, 9), rng.randint(0, 9)), "s": "s%d" % rng.randint(0, 99), "f": "f", "F": "F%d" % rng.randint(0, 9)}[k]
    return {"input": rng.randint(0, 50), "layers": [layer() for _ in range(rng.randint(0, 6))]}


def lean_line(c):
    return "%d ; %s" % (c["input"], " ".join(c["layers"]))


def run_python(cases):
    mm = python_brick(3, "middleware")

    def layer(k, plan, marks):
        async def fn(x, next):
            marks.append("e%d" % k)
            if plan[0] == "p":
                a, b = map(int, plan[1:].split(","))
                y = await next(x + a)
                marks.append("l%d" % k)
                return y + b
            if plan[0] == "s":
                marks.append("l%d" % k)
                return int(plan[1:])
            if plan == "f":
                raise RuntimeError("failed before")
            await next(x + int(plan[1:]))
            raise RuntimeError("failed after")
        return fn

    async def one(c):
        marks = []
        chain = mm.Middleware(tuple(layer(k, p, marks) for k, p in enumerate(c["layers"])))
        r = await chain.run(c["input"])
        return ("v%d" % r.value if r else "err") + "/" + ",".join(marks)

    return [asyncio.run(one(c)) for c in cases]


def run_models(cases):
    """The middleware models in Rust and lunna: a layer is its plan, no function is called."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(3, "middleware", [lean_line(c) for c in cases])
    fn = lunna_model(3, "middleware")

    def plan(w):
        if w[0] == "p":
            return fn("pass")(*map(int, w[1:].split(",")))
        if w[0] == "s":
            return fn("stop")(int(w[1:]))
        return fn("fail_before")() if w == "f" else fn("fail_after")(int(w[1:]))

    rows = []
    for c in cases:
        r = fn("mw_run")(tuple(plan(w) for w in c["layers"]), 0, c["input"])
        rows.append(("err" if r["out"] is None else "v%d" % r["out"]) + "/" + ",".join("%s%d" % (m[0], m[1]) for m in r["marks"]))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("MiddlewareDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("middleware", cases)}
    models = run_models(cases)
    langs.update(models)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "a layer is its plan; no function is called" if lang in models else "") else 0)


if __name__ == "__main__":
    main()
