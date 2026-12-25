"""Compare the cache with its Lean definition, on random cases.

The cache's rules (proofs/lean/Uncode/Level3.lean: never more than its size, an expired value never
given, a value just set is there while good, a deleted key misses, each key held once) are about
`Uncode.L3.cGet`, `cSet`, `cHas` and `cDelete`. This runs those definitions, through Lean's
interpreter (proofs/lean/diff/CacheDiff.lean), beside the cache in Python, TypeScript and Go, each
on a clock the test sets, and checks after every operation what it answered and which keys are
held, least recently used first. The cache models in Rust and lunna (time is a number given with
every operation, so there is no clock to set) answer the same. Not a proof that the code is right:
a check that they agree.

    python3 scripts/cache_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case: a size of 1 to 4, then up to 16 operations on keys 0 to 5 at times that only go forward:
get, has, set (with no expiry, or good for 0 to 4 time units), delete, clear.
"""
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_case(rng):
    now, ops = 0, []
    for _ in range(rng.randint(1, 16)):
        now += rng.choice([0, 0, 1, 1, 2, 3])
        k = rng.randint(0, 5)
        kind = rng.choice("gggsssshdc") if rng.random() > 0.05 else "c"
        if kind == "g":
            ops.append("g%d@%d" % (k, now))
        elif kind == "h":
            ops.append("h%d@%d" % (k, now))
        elif kind == "s":
            v = rng.randint(0, 99)
            ops.append(("s%d=%d@%d" % (k, v, now)) if rng.random() < 0.4 else ("s%d=%d+%d@%d" % (k, v, rng.randint(1, 4), now)))
        elif kind == "d":
            ops.append("d%d" % k)
        else:
            ops.append("c")
    return {"cap": rng.randint(1, 4), "ops": ops}


def lean_line(c):
    return "%d ; %s" % (c["cap"], " ".join(c["ops"]))


def parse(op):
    """op -> (kind, key, value, ttl, now)"""
    if op == "c":
        return "c", None, None, None, None
    body, _, now = op[1:].partition("@")
    if op[0] == "s":
        k, _, rest = body.partition("=")
        v, _, ttl = rest.partition("+")
        return "s", int(k), int(v), int(ttl) if ttl else None, int(now)
    return op[0], int(body), None, None, int(now) if now else None


def run_python(cases):
    cm = python_brick(3, "cache")
    clock = {"now": 0}

    class FakeTime:  # the cache reads time.monotonic(); the test's time units are its seconds
        @staticmethod
        def monotonic():
            return float(clock["now"])
    cm.time = FakeTime
    rows = []
    for c in cases:
        cache = cm.Cache(max_size=c["cap"])
        row = []
        for op in c["ops"]:
            kind, k, v, ttl, now = parse(op)
            if now is not None:
                clock["now"] = now
            if kind == "g":
                got = cache.get(k)
                said = ("v%d" % got.value) if got else "miss"
            elif kind == "h":
                said = "yes" if cache.has(k) else "no"
            elif kind == "s":
                cache.set(k, v, ttl * 1000 if ttl else None)
                said = "-"
            elif kind == "d":
                said = "yes" if cache.delete(k) else "no"
            else:
                cache.clear()
                said = "-"
            keys = list(reversed(_order(cache)))
            row.append("%s/%s" % (said, ",".join(map(str, keys)) or "-"))
        rows.append(row)
    return rows


def _order(cache):
    """Keys from the most recently used to the least (the Python cache keeps a linked list)."""
    out, node = [], cache._head
    while node is not None:
        out.append(node.key)
        node = node.next
    return out


def run_models(cases):
    """The cache models in Rust and lunna: the time is handed in with each operation."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = [l.split(" ") for l in rust_rows(3, "cache", [lean_line(c) for c in cases])]
    fn = lunna_model(3, "cache")
    rows = []
    for c in cases:
        s, row = (), []
        for op in c["ops"]:
            kind, k, v, ttl, now = parse(op)
            if kind == "g":
                r = fn("c_get")(now, s, k)
                s, said = r["s"], "miss" if r["got"] is None else "v%d" % r["got"]
            elif kind == "h":
                r = fn("c_has")(now, s, k)
                s, said = r["s"], "yes" if r["yes"] else "no"
            elif kind == "s":
                s, said = fn("c_set")(c["cap"], s, k, v, now + ttl if ttl else None), "-"
            elif kind == "d":
                r = fn("c_delete")(s, k)
                s, said = r["s"], "yes" if r["yes"] else "no"
            else:
                s, said = (), "-"  # clear: the empty cache, as the Lean driver has it
            row.append("%s/%s" % (said, ",".join(str(e["key"]) for e in s) or "-"))
        rows.append(row)
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(600, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = [r.split(" ") for r in lean_rows("CacheDiff", [lean_line(c) for c in cases])]
    langs = {"python": run_python(cases), **other_languages("cache", cases)}
    models = run_models(cases)
    langs.update(models)
    ops = sum(len(c["ops"]) for c in cases)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "%d operations%s" % (ops, "; the time is handed in" if lang in models else "")) else 0)


if __name__ == "__main__":
    main()
