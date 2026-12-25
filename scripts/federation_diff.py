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
every answer. The Rust and lunna federations are models of the pool (pure functions; names,
languages, levels and domains are numbers, as in the Lean model; no factory is called): they answer
every operation of every case. Not a proof that the code is right: a check that they agree.

    python3 scripts/federation_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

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


def name_of(n):
    return "" if n == 0 else "f%d" % n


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


def run_python(cases):
    fm = python_brick(7, "federation")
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


def run_models(cases):
    """The Rust and lunna federations are models of the pool: no factory builds and none is asked
    for its status, the names that fail a health check are given. Health 0 is healthy, 1 degraded,
    2 offline; an update that is no health check changes nothing in the model."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(7, "federation", [lean_line(c) for c in cases])
    fn = lunna_model(7, "federation")
    applied = lambda pool, fails: ",".join("%d:%d" % (f["name"], int(f["name"] not in fails)) for f in pool) or "-"
    rows = []
    for c in cases:
        s, pool, said = c["strategy"], (), []
        for op in c["ops"]:
            if op[0] == "a":
                f = {"name": op[1], "langs": tuple(op[2]), "levels": tuple(op[3]), "domain": op[4], "health": 0, "builds": 0}
                said.append("ok" if fn("valid")(c["max"], pool, f) is True else "bad")
                pool = fn("add")(c["max"], pool, f)
            elif op[0] == "d":
                d = fn("remove")(pool, op[1])
                pool = d["pool"]
                said.append("true" if d["found"] is True else "false")
            elif op[0] == "r":
                r = {"lang": op[1], "level": op[2], "domain": op[3]}
                chosen = fn("select")(s, r, pool)
                said.append(str(chosen["name"]) if chosen is not None else "-")
                pool = fn("route")(s, r, pool)
            elif op[0] == "h":
                pool = fn("check")(pool, tuple(op[1]))
                said.append(applied(pool, op[1]))
            elif op[0] == "u":
                said.append(applied(pool, []))
            elif op[0] == "s":
                said.append("%d %d %d %d %d" % (len(pool), *(sum(f["health"] == h for f in pool) for h in (0, 1, 2)), fn("total")(pool)))
            else:
                said.append(",".join(str(f["name"]) for f in pool) or "-")
        rows.append(" ; ".join(said))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("FederationDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("federation", cases), **run_models(cases)}
    ops = sum(len(c["ops"]) for c in cases)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), "%d operations" % ops) else 0)


if __name__ == "__main__":
    main()
