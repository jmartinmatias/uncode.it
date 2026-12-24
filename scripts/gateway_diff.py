"""Compare the api-gateway with its Lean definition, on random cases.

The gateway's rules (proofs/lean/Uncode/Level4.lean: a gateway that is not running refuses every
request, a request with no user is refused before anything else and costs nothing, the sliding
window per client holds, a cached answer goes only to a GET for the same path from the same user, a
failing handler's answer is not cached) are about `Uncode.L4.gStep`. This runs that definition,
through Lean's interpreter (proofs/lean/diff/GatewayDiff.lean), beside the gateway in Python,
TypeScript and Go, on one clock, with an auth middleware that refuses requests with no user, and
compares every answer, including whose page a cached answer is. The models of the rules in Rust and
lunna answer the same requests (they run no handlers: path 3 is the failing one, as in the Lean
driver). Not a proof that the code is right: a check that they agree.

    python3 scripts/gateway_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

PATHS = ["/health", "/a", "/b", "/boom", "/missing"]


def some_case(rng):
    t, ops = 0, []
    for _ in range(rng.randint(1, 16)):
        if rng.random() < 0.05:
            ops.append("stop")
            continue
        t += rng.choice([0, 0, 1, 2, 5, 11])
        u = rng.choice(["-", "1", "2", "1"])
        ops.append("%d,%d,%s,%s,%d" % (t, rng.randint(0, 2), u, "G" if rng.random() < 0.75 else "P", rng.choice([0, 1, 1, 2, 2, 3, 4])))
    return {"max": rng.randint(1, 3), "window": rng.choice([3, 10, 30]), "ops": ops}


def lean_line(c):
    return "%d %d ; %s" % (c["max"], c["window"], " ".join(c["ops"]))


def parse(op):
    if op == "stop":
        return None
    t, c, u, m, p = op.split(",")
    return {"t": int(t), "client": int(c), "user": None if u == "-" else int(u), "get": m == "G", "path": int(p)}


def said(status, hit, body, path):
    if status == 200 and path == 0:
        return "health"
    if status == 200:
        return "%s:%s" % ("hit" if hit else "miss", body)
    return str(status) + ("+hit" if hit else "")


def run_python(cases):
    gm = python_brick(4, "api-gateway")

    async def one(c):
        clock = [0.0]
        g = gm.api_gateway(gm.GatewayConfig(rate_limit_window_ms=c["window"] * 1000, rate_limit_max=c["max"],
                                            cache_ttl_ms=10 ** 12, now=lambda: clock[0]))

        async def auth(req, nxt):
            if not req.headers.get("Authorization"):
                return gm.Response(status=401, body="no")
            return await nxt(req)
        g.use(auth)

        def handler(path):
            def h(req, params):
                if path == 3:
                    # A GET answers 500 itself, a POST throws: both are failures, neither is cached.
                    if req.method == "GET":
                        return gm.Response(status=500, body="down")
                    raise RuntimeError("boom")
                return "%d:%s" % (path, req.headers["Authorization"][len("Bearer u"):])
            return h
        for p in (1, 2, 3):
            for m in ("GET", "POST"):
                g.route(m, PATHS[p], handler(p))
        await g.start()
        out = []
        for op in map(parse, c["ops"]):
            if op is None:
                await g.stop(); out.append("-"); continue
            clock[0] = op["t"]
            headers = {}
            if op["user"] is not None:
                headers["Authorization"] = "Bearer u%d" % op["user"]
            r = await g.handle(gm.Request("GET" if op["get"] else "POST", PATHS[op["path"]], headers=headers, client_id="c%d" % op["client"]))
            out.append(said(r.status, r.headers.get("X-Cache") == "HIT", r.body, op["path"]))
        return " ".join(out)

    return [asyncio.run(one(c)) for c in cases]


def run_models(cases):
    """The Rust and lunna gateways are the model of the rules: requests as values, no handlers run."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(4, "gateway", [lean_line(c) for c in cases])
    step = lunna_model(4, "api_gateway")("step")
    rows = []
    for c in cases:
        cfg = {"max": c["max"], "window": c["window"], "ttl": 10 ** 9}
        st, row = {"admitted": (), "cache": (), "running": True}, []
        for op in map(parse, c["ops"]):
            if op is None:
                st = dict(st, running=False)
                row.append("-")
                continue
            s = step(cfg, st, op)
            st = s["st"]
            row.append("%s:%d:%d" % (s["out"], op["path"], op["user"]) if s["out"] in ("hit", "miss") else s["out"])
        rows.append(" ".join(row))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("GatewayDiff", [lean_line(c) for c in cases])
    payload = [{**c, "ops": [parse(o) for o in c["ops"]]} for c in cases]
    langs = {"python": run_python(cases), **other_languages("gateway", payload), **run_models(cases)}
    hits = sum(r.count("hit:") for r in lean)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), "%d cached answers" % hits) else 0)


if __name__ == "__main__":
    main()
