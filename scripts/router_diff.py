"""Compare the router with its Lean definition, on random cases.

The router's rules (proofs/lean/Uncode/Level3.lean: the first route that fits wins, one that does
not is passed over, with none fitting the fallback answers or nothing does, a literal pattern fits
only its own path, parameters are the pattern's and passed their checks, a mounted router answers
for its prefix and its fallback keeps it) are about `Uncode.L3.rMatch`. This runs that definition,
through Lean's interpreter (proofs/lean/diff/RouterDiff.lean), beside the router in Python,
TypeScript and Go, with path routes (some parameters checked to be digits), a mounted router with
or without its own fallback, a fallback or none, and paths with empty segments and trailing
slashes. It checks which handler answers and with which parameters. The router models in Rust and
lunna (a handler there is its number, a check is "digits or anything") answer the same.
Not a proof that the code is right: a check that they agree.

    python3 scripts/router_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present
"""
import re
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

WORDS = ["a", "b", "users", "api"]
VALUES = ["a", "b", "users", "api", "7", "42", "me", ""]


def some_path(rng, n_max=3):
    n = rng.randint(0, n_max)
    if n == 0:
        return "/"
    return "/" + "/".join(rng.choice(VALUES) for _ in range(n))


def some_pattern(rng):
    n = rng.randint(0, 3)
    segs = []
    for k in range(n):
        c = rng.random()
        segs.append(rng.choice(WORDS) if c < 0.55 else ("@x%d" % k if c < 0.8 else "#x%d" % k))
    return "/" + "/".join(segs)


def some_case(rng):
    routes = []
    h = 1
    for _ in range(rng.randint(0, 5)):
        if rng.random() < 0.2:
            pre = "/" + "/".join(rng.choice(WORDS) for _ in range(rng.randint(1, 2)))
            subs = []
            for _ in range(rng.randint(0, 3)):
                subs.append("%d=%s" % (h, some_pattern(rng))); h += 1
            sfb = str(h) if rng.random() < 0.4 else "-"
            h += 1
            routes.append("m %s %s %s" % (pre, sfb, ",".join(subs)))
        else:
            routes.append("p %d %s" % (h, some_pattern(rng))); h += 1
    fb = str(h) if rng.random() < 0.5 else "-"
    return {"input": some_path(rng, 4), "fallback": fb, "routes": routes}


def lean_line(c):
    return "%s|%s|%s" % (c["input"], c["fallback"], ";".join(c["routes"]))


def to_pattern(path):
    """`/a/@x/#y` to the routers' `/a/:x/:y`, and the names that must be digits."""
    segs, digits = [], []
    for s in path[1:].split("/"):
        if s and s[0] in "@#":
            segs.append(":" + s[1:])
            if s[0] == "#":
                digits.append(s[1:])
        else:
            segs.append(s)
    return "/" + "/".join(segs), digits


def parse_routes(c):
    """The case as plain data for the three routers: [("p", h, pattern, digits) | ("m", prefix, fb, [(h, pattern, digits)])]."""
    out = []
    for r in c["routes"]:
        w = r.split(" ")
        if w[0] == "p":
            out.append(["p", int(w[1])] + list(to_pattern(w[2])))
        else:
            subs = [[int(s.split("=")[0])] + list(to_pattern(s.split("=")[1])) for s in (w[3].split(",") if len(w) > 3 and w[3] else [])]
            out.append(["m", w[1], None if w[2] == "-" else int(w[2]), subs])
    return {"input": c["input"], "fallback": None if c["fallback"] == "-" else int(c["fallback"]), "routes": out}


def said(h, params):
    return ("h%d %s" % (h, ",".join("%s=%s" % kv for kv in sorted(params.items())))).rstrip()


def run_python(cases):
    rm = python_brick(3, "router")
    digits = lambda v: re.fullmatch(r"[0-9]+", v) is not None

    def handler(h):
        return lambda i, p: (h, p)

    def add(b, h, pattern, ds):
        return b.route(pattern, handler(h), params={d: digits for d in ds})

    out = []
    for c in map(parse_routes, cases):
        b = rm.router()
        for r in c["routes"]:
            if r[0] == "p":
                b = add(b, r[1], r[2], r[3])
            else:
                sub = rm.router()
                for h, pattern, ds in r[3]:
                    sub = add(sub, h, pattern, ds)
                if r[2] is not None:
                    sub = sub.fallback(handler(r[2]))
                b = b.mount(r[1], sub)
        if c["fallback"] is not None:
            b = b.fallback(handler(c["fallback"]))
        m = b.build().match(c["input"])
        if isinstance(m, rm.Err):
            out.append("none")
        else:
            h, _ = m.value["handler"](c["input"], {})
            out.append(said(h, m.value["params"]))
    return out


def run_models(cases):
    """The router models in Rust and lunna: a handler is its number, no function is called."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = [l.rstrip() for l in rust_rows(3, "router", [lean_line(c) for c in cases])]
    fn = lunna_model(3, "router")
    segs = lambda path: tuple(path[1:].split("/"))
    number = lambda w: None if w == "-" else int(w)

    def pattern(path):
        return tuple(fn("par")(s[1:], s[0] == "#") if s and s[0] in "@#" else fn("lit")(s) for s in segs(path))

    rows = []
    for c in cases:
        routes = []
        for r in c["routes"]:
            w = r.split(" ")
            if w[0] == "p":
                routes.append(fn("path")(pattern(w[2]), int(w[1])))
            else:
                subs = [x.split("=") for x in (w[3].split(",") if len(w) > 3 and w[3] else [])]
                routes.append(fn("mount")(segs(w[1]), tuple(fn("path")(pattern(q), int(h)) for h, q in subs), number(w[2])))
        m = fn("r_match")(tuple(routes), number(c["fallback"]), segs(c["input"]))
        rows.append("none" if m is None else said(m["h"], {q.a: q.b for q in m["params"]}))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(1000, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = [r.rstrip() for r in lean_rows("RouterDiff", [lean_line(c) for c in cases])]
    langs = {"python": run_python(cases), **other_languages("router", [parse_routes(c) for c in cases])}
    models = run_models(cases)
    langs.update(models)
    hits = sum(1 for r in lean if r != "none")
    langs = {lang: [g.rstrip() for g in got] for lang, got in langs.items()}
    note = lambda lang: "%d answered by a route or a fallback%s" % (hits, "; a handler is its number" if lang in models else "")
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), note) else 0)


if __name__ == "__main__":
    main()
