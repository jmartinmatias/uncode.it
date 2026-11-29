"""Compare the federation with its Lean definition, on random cases.

The federation's rules (proofs/lean/Uncode/Level7.lean: a factory with no name, a name already in
the pool, no language, or a full pool changes nothing; a request goes nowhere exactly when no factory
is online and speaks its language, so an eligible factory is never left out whatever its load; the
chosen factory scores best, ties to the one added first; under load the busier of two like
factories is not chosen; outside load a factory of the request's domain wins; a route adds one build
to the chosen factory only; a health check makes the factories that fail degraded and the others
healthy) are about `Uncode.L7`'s `fdAdd`, `fdRemove`, `fdSelect`, `fdRoute` and `fdBroadcast`.
This runs those definitions, through Lean's interpreter (proofs/lean/diff/FederationDiff.lean),
beside the federation in Python, TypeScript and Go, on random series of operations, and compares
every answer. Not a proof that the code is right: a check that they agree.

    python3 scripts/federation_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import asyncio
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
STRATEGIES = ["capability", "load", "domain"]


def some_case(rng):
    ops = []
    names = [1, 2, 3, 4, 5]
    for _ in range(rng.randint(2, 16)):
        r = rng.random()
        if r < 0.3:
            n = 0 if rng.random() < 0.05 else rng.choice(names)
            langs = [] if rng.random() < 0.08 else rng.sample([0, 1, 2], rng.randint(1, 2))
            ops.append(["a", n, langs, rng.sample([0, 1, 2], rng.randint(0, 2)), rng.choice([0, 0, 1, 2])])
        elif r < 0.65:
            req = ["r", rng.choice([0, 0, 1, 2]), rng.randrange(3), rng.choice([0, 0, 1, 2])]
            # now and then the same request many times, so that a factory's builds pass ten
            for _ in range(12 if rng.random() < 0.1 else 1):
                ops.append(req + [int(rng.random() < 0.15)])
        elif r < 0.73:
            ops.append(["h", rng.sample(names, rng.randint(0, 2))])
            for _ in range(rng.choice([0, 2, 3])):  # what a degraded factory changes: the next routes
                ops.append(["r", rng.choice([0, 1, 2]), rng.randrange(3), rng.choice([0, 0, 1, 2]), 0])
        elif r < 0.77:
            ops.append(["u"])
        elif r < 0.85:
            ops.append(["d", rng.choice(names)])
        else:
            ops.append([rng.choice(["s", "n"])])
    return {"strategy": rng.randrange(3), "max": rng.choice([1, 2, 3, 100]), "ops": ops}


def fmt_list(xs):
    return ".".join(map(str, xs)) or "-"


def lean_op(op):
    if op[0] == "a":
        return "a %d %s %s %d" % (op[1], fmt_list(op[2]), fmt_list(op[3]), op[4])
    if op[0] == "r":
        return "r %d %d %d" % (op[1], op[2], op[3])  # whether the build fails changes no answer
    if op[0] == "h":
        return "h %s" % fmt_list(op[1])
    if op[0] == "d":
        return "d %d" % op[1]
    return op[0]


def lean_line(c):
    return "%d %d ; %s" % (c["strategy"], c["max"], " ; ".join(lean_op(o) for o in c["ops"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/FederationDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def name_of(n):
    return "" if n == 0 else "f%d" % n


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-7", "federation", "__init__.py")
    spec = importlib.util.spec_from_file_location("federation_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["federation_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


class Fake:
    """A factory whose build fails for the primitive "bad" and whose status fails when told to."""
    def __init__(self):
        self.sick = False

    async def build_one(self, primitive):
        if primitive == "bad":
            raise RuntimeError("build failed")
        return type("R", (), {"success": True, "output": primitive, "error": None})()

    def status(self):
        if self.sick:
            raise RuntimeError("not answering")
        return {}


def run_python(cases, fm=None):
    fm = fm or load_python()
    out = []
    for c in cases:
        fed = fm.Federation(fm.FederationConfig(routing_strategy=STRATEGIES[c["strategy"]], max_factories=c["max"]))
        fakes = {}
        said = []
        for op in c["ops"]:
            if op[0] == "a":
                f = Fake()
                try:
                    fed.add_factory(name_of(op[1]), f, fm.FactoryCapabilities(
                        languages=["L%d" % l for l in op[2]], levels=list(op[3]), domain="D%d" % op[4] if op[4] else None))
                    fakes[name_of(op[1])] = f
                    said.append("ok")
                except (ValueError, TypeError):
                    said.append("bad")
            elif op[0] == "d":
                said.append(str(fed.remove_factory(name_of(op[1]))).lower())
            elif op[0] == "r":
                res = asyncio.run(fed.route(fm.RouteRequest(lang="L%d" % op[1], level=op[2], primitive="bad" if op[4] else "p",
                                                            domain="D%d" % op[3] if op[3] else None)))
                said.append(res.factory_name[1:] if res.factory_name != "none" else "-")
            elif op[0] in ("h", "u"):
                for n, f in fakes.items():
                    f.sick = op[0] == "h" and n in [name_of(k) for k in op[1]]
                res = asyncio.run(fed.broadcast(fm.BroadcastUpdate(type="health-check" if op[0] == "h" else "config-change")))
                said.append(",".join("%s:%d" % (r.factory[1:], int(r.applied)) for r in res) or "-")
            elif op[0] == "s":
                s = fed.status()
                said.append("%d %d %d %d %d" % (s.factories, s.healthy, s.degraded, s.offline, s.total_builds))
            else:
                said.append(",".join(n[1:] for n in fed.factories()) or "-")
        out.append(" ; ".join(said))
    return out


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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "federation_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "federation_diff_go"), cases)
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d operations)" % (lang, n - len(diffs), n, ops))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
