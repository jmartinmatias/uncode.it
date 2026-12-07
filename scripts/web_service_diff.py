"""Compare the web-service's lifecycle with its Lean definition, on random cases.

The web service's rules (proofs/lean/Uncode/Level5.lean: a start that succeeds started every part
in order, once; a start that fails at a part stopped the ones before it, last first, and nothing is
left running; stop reaches every started part, last first, whatever fails; start while running and
stop while stopped change nothing; health is stopped exactly while the service is not running, and
never healthy while a part is unwell) are about `Uncode.L5.wStart`, `wStop` and `wHealth`. This runs
those definitions, through Lean's interpreter (proofs/lean/diff/WebServiceDiff.lean), beside the web
service in Python, TypeScript and Go, with parts given by the test that fail to start or stop on
chosen calls, after the built-in parts, and compares every answer and every call made on the parts.
The models of the rules in Rust and lunna answer the same cases (they start no real parts and listen
on nothing: a part is its number, and which of its starts and stops fail is passed in).
Not a proof that the code is right: a check that they agree.

    python3 scripts/web_service_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import os
import random
import shutil
import subprocess
import sys

from diff_common import run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    n = rng.randint(1, 4)
    fails = lambda: "".join(rng.choice("0001") for _ in range(rng.randint(0, 4)))
    ops = []
    for _ in range(rng.randint(1, 12)):
        r = rng.random()
        ops.append("start" if r < 0.35 else "stop" if r < 0.6 else "health" if r < 0.8 else
                   rng.choice(["sick", "well"]) + str(rng.randrange(n)))
    return {"start": [fails() for _ in range(n)], "stop": [fails() for _ in range(n)], "ops": ops}


def lean_line(c):
    w = lambda xs: " ".join(x or "-" for x in xs)
    return "%s ; %s ; %s" % (w(c["start"]), w(c["stop"]), " ".join(c["ops"]))


def run_lean(cases):
    # A part with no failures is written "-" (a word of no 1s).
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/WebServiceDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


class Part:
    """A part given by the test: it fails to start or stop on the calls its words mark."""

    def __init__(self, i, c, calls, unwell):
        self.name, self.i, self.c, self.calls, self.unwell = "part%d" % i, i, c, calls, unwell
        self.n = {"s": 0, "x": 0}

    def _go(self, kind, word):
        k = self.n[kind]
        self.n[kind] += 1
        self.calls.append("%s%d" % (kind, self.i))
        if k < len(word) and word[k] == "1":
            raise RuntimeError("%s%d fails" % (kind, self.i))

    def start(self):
        self._go("s", self.c["start"][self.i])

    def stop(self):
        self._go("x", self.c["stop"][self.i])

    def healthy(self):
        return self.i not in self.unwell


def run_python(cases, wm=None):
    if wm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("ws_for_diff", os.path.join(ROOT, "implementations", "python", "level-5", "web-service", "__init__.py"))
        wm = importlib.util.module_from_spec(spec)
        sys.modules["ws_for_diff"] = wm
        spec.loader.exec_module(wm)

    async def one(c):
        calls, unwell = [], set()
        svc = wm.web_service(wm.WebServiceConfig(organs=[Part(i, c, calls, unwell) for i in range(len(c["start"]))]))
        said = []
        for op in c["ops"]:
            if op in ("start", "stop"):
                try:
                    await getattr(svc, op)()
                    said.append("ok")
                except (wm.ServiceStartError, wm.ServiceStopError):
                    said.append("fail")
            elif op == "health":
                said.append(svc.health().status)
            else:
                (unwell.add if op.startswith("sick") else unwell.discard)(int(op[4:]))
                said.append("-")
        if svc.status()["running"]:
            pass
        return "%s | %s" % (" ".join(said), " ".join(calls))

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
    """The Rust and lunna web services are the model of the lifecycle: a part is its number."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_example("uncode-level5", "web_service_diff", "".join(lean_line(c) + "\n" for c in cases)).split("\n")[:len(cases)]
    fn = lunna_model("level-5", "web_service")
    start, stop, health = fn("start"), fn("stop"), fn("health")
    bits = lambda words: tuple(tuple(b == "1" for b in w) for w in words)
    rows = []
    for c in cases:
        cfg = {"start": bits(c["start"]), "stop": bits(c["stop"])}
        st, said = {"calls": (), "running": False, "started": (), "unwell": ()}, []
        for op in c["ops"]:
            if op in ("start", "stop"):
                r = (start if op == "start" else stop)(cfg, st)
                st = r["st"]
                said.append("ok" if r["ok"] else "fail")
            elif op == "health":
                said.append(health(st))
            else:  # a part falls ill or gets well: the test's doing, as in the Lean driver
                i = int(op[4:])
                st = dict(st, unwell=st["unwell"] + (i,) if op.startswith("sick") else tuple(u for u in st["unwell"] if u != i))
                said.append("-")
        rows.append("%s | %s" % (" ".join(said), " ".join("%s%d" % (k["kind"], k["part"]) for k in st["calls"])))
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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "web_service_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "web_service_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    fails = sum(r.split("|")[0].split().count("fail") for r in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d failed starts and stops)" % (lang, n - len(diffs), n, fails))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
