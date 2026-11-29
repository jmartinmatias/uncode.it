"""Compare the middleware with its Lean definition, on random cases.

The middleware's rules (proofs/lean/Uncode/Level3.lean: the onion order, a layer that stops or fails
runs nothing after it, an error inside comes out as an error) are about `Uncode.L3.mwRun`. This runs
that definition, through Lean's interpreter (proofs/lean/diff/MiddlewareDiff.lean), beside the
middleware in Python, TypeScript and Go, with layers that pass on (changing input and output), stop,
fail before calling the next, or fail after it; and checks the answer and the order in which layers
were entered and left. Not a proof that the code is right: a check that they agree.

    python3 scripts/middleware_diff.py [cases] [seed]        needs lean on PATH; node and go when present

The innermost answer is the input itself: Python and TypeScript do that when the chain runs out;
Go's chain is given a handler that does it. Go's failures are returned errors, as Go writes them.
"""
import asyncio
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    def layer():
        k = rng.choice("pppppsfF")
        return {"p": "p%d,%d" % (rng.randint(0, 9), rng.randint(0, 9)), "s": "s%d" % rng.randint(0, 99), "f": "f", "F": "F%d" % rng.randint(0, 9)}[k]
    return {"input": rng.randint(0, 50), "layers": [layer() for _ in range(rng.randint(0, 6))]}


def lean_line(c):
    return "%d ; %s" % (c["input"], " ".join(c["layers"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/MiddlewareDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def run_python(cases):
    import importlib.util
    spec = importlib.util.spec_from_file_location("mw_for_diff", os.path.join(ROOT, "implementations", "python", "level-3", "middleware", "__init__.py"))
    mm = importlib.util.module_from_spec(spec)
    sys.modules["mw_for_diff"] = mm
    spec.loader.exec_module(mm)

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


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "middleware_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "middleware_diff_go"), cases)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition" % (lang, n - len(diffs), n))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
