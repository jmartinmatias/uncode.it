"""Compare the transcender with its Lean definitions, on random domains.

The rules (proofs/lean/Uncode/Level9.lean, `transcender_*`: a relationship is kept exactly when both
its ends are concepts; a concept builds on exactly the ends of its builds-on relationships; every
layered concept sits above all it builds on, in the lowest layer that allows it; what builds in a
circle has no layer; a concept maps to the registered primitive most similar to it, when that is
enough, and the mappings come most similar first) are about `Uncode.L9.trKeep`, `trDeps`,
`trLayers`, `trUnlayered`, `trMappings` and `trUnmapped`. This runs those definitions, through
Lean's interpreter (proofs/lean/diff/TranscenderDiff.lean), beside the transcender in Python,
TypeScript and Go, on random domains (with circles, relationships of other kinds, relationships to
concepts that are not there, words in capitals, primitives added twice and removed) and compares
every answer. The Rust and lunna transcenders are models (pure functions; concepts, words and
primitives are numbers, as in the Lean model): they answer every part of every case, given what
Lean is given, the words of each concept and the primitives registered at the end, in order. How a
text is cut into words, and the registering itself (a name added twice, one removed and put back),
are not theirs to answer, nor are they Lean's: this script works them out for both. Not a proof
that the code is right: a check that they agree.

    python3 scripts/transcender_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

STRICT = [(0, 1), (1, 10), (1, 4), (3, 10), (1, 3), (1, 2), (2, 3), (1, 1)]
KINDS = ["builds-on", "builds-on", "builds-on", "enables", "constrains"]
# few words, so that they are shared often; the first and last letters and digits are inside them,
# so that a word cut at one of them is seen
WORDS = {1: "heat", 2: "k9s", 3: "fuzzy", 4: "x0y", 5: "quick7x", 9: "jumbo"}


def word(rng, t):
    """The word of a number, with a capital here and there."""
    return "".join(ch.upper() if rng.random() < 0.15 else ch for ch in WORDS[t])


def some_case(rng):
    nc = rng.choice([0, 1, 2, 3, 4, 5, 5, 6, 7, 8])
    concepts = []
    for k in range(1, nc + 1):
        extra = [rng.choice(list(WORDS)) for _ in range(rng.choice([0, 1, 1, 2, 3]))]
        text = "c%d" % k + "".join(rng.choice("-_ ./") + word(rng, t) for t in extra)
        concepts.append({"k": k, "id": text, "toks": [1000 + k] + extra})
    ordered = rng.random() < 0.55   # no circle: a concept builds only on those before it
    rels = []
    for _ in range(rng.choice([0, 1, 2, 4, 6, 8, 12])):
        a, b = rng.randrange(1, nc + 2), rng.randrange(1, nc + 2)
        if ordered and a < b:
            a, b = b, a
        if ordered and a == b and rng.random() < 0.9:
            continue
        rels.append({"a": a, "b": b, "kind": rng.choice(KINDS)})
    prims, ops, live = {}, [], []
    for n in range(1, rng.choice([0, 1, 2, 3, 4, 5]) + 1):
        in_name = [rng.choice(list(WORDS)) for _ in range(rng.choice([0, 0, 1, 2]))]
        tags, toks = [], [2000 + n] + in_name
        for _ in range(rng.choice([0, 1, 2, 3])):
            if nc and rng.random() < 0.25:
                k = rng.randrange(1, nc + 1)
                tags.append(rng.choice(["c%d", "C%d"]) % k)
                toks.append(1000 + k)
            else:
                ts = [rng.choice(list(WORDS)) for _ in range(rng.choice([1, 1, 2]))]
                tags.append(" ".join(word(rng, t) for t in ts))
                toks += ts
        prims[n] = {"n": n, "name": "p%d" % n + "".join("-" + word(rng, t) for t in in_name),
                    "level": rng.randrange(0, 9), "tags": tags, "toks": toks}
        ops.append(["a", n])
        live.append(n)
        r = rng.random()
        if r < 0.15 and live:
            # a name that is there, a second time and with other words: refused, nothing changes
            twin = rng.choice(live)
            prims[100 + twin] = {"n": twin, "name": prims[twin]["name"], "level": prims[twin]["level"] + 1,
                                 "tags": [" ".join(WORDS.values())], "toks": []}
            ops.append(["a", 100 + twin])
        elif r < 0.3:
            victim = rng.choice(live)
            ops.append(["r", victim])
            live.remove(victim)
            if rng.random() < 0.5:          # and back: now the last registered
                ops.append(["a", victim])
                live.append(victim)
    sn, sd = rng.choice(STRICT)
    return {"sn": sn, "sd": sd, "concepts": concepts, "rels": rels, "prims": prims, "ops": ops, "live": live}


def lean_line(c):
    def dots(xs):
        return ".".join(map(str, xs)) or "-"
    cs = "/".join("%d:%s" % (x["k"], dots(x["toks"])) for x in c["concepts"]) or "-"
    rs = "/".join("%d>%d:%d" % (r["a"], r["b"], r["kind"] == "builds-on") for r in c["rels"]) or "-"
    ps = "/".join("%d:%d:%s" % (n, c["prims"][n]["level"], dots(c["prims"][n]["toks"])) for n in c["live"]) or "-"
    return "%d %d ; %s ; %s ; %s" % (c["sn"], c["sd"], cs, rs, ps)


def for_json(c):
    """The case as the TypeScript and Go drivers read it."""
    ids = {x["k"]: x["id"] for x in c["concepts"]}
    return {
        "strict": c["sn"] / c["sd"],
        "concepts": [x["id"] for x in c["concepts"]],
        "rels": [[ids.get(r["a"], "c%d" % r["a"]), ids.get(r["b"], "c%d" % r["b"]), r["kind"]] for r in c["rels"]],
        "prims": {str(n): {"name": p["name"], "level": p["level"], "tags": p["tags"]} for n, p in c["prims"].items()},
        "ops": c["ops"],
    }


def num(text):
    """The number in a name: 'c12-t3' is 12, 'p4' is 4."""
    digits = ""
    for ch in text[1:]:
        if not ch.isdigit():
            break
        digits += ch
    return digits


def run_python(cases):
    tm = python_brick(9, "transcender")

    def dots(xs):
        return ".".join(num(x) for x in xs) or "-"

    out = []
    for c in cases:
        j = for_json(c)
        t = tm.Transcender(tm.TranscenderConfig(mapping_strictness=j["strict"]))
        for op, n in j["ops"]:
            p = j["prims"][str(n)]
            if op == "a":
                try:
                    t.add_primitive(tm.KnownPrimitive(p["name"], p["level"], tuple(p["tags"])))
                except ValueError:
                    pass
            else:
                t.remove_primitive(p["name"])
        o = t.generate_spec(tm.DomainSpec(
            name="d", concepts=tuple(tm.DomainConcept(i) for i in j["concepts"]),
            relationships=tuple(tm.DomainRelationship(a, b, k) for a, b, k in j["rels"])))
        out.append(" ; ".join([
            "L " + ("|".join(dots(l.concepts) for l in o.decomposition.layers) or "-"),
            "U " + dots(o.decomposition.unlayered),
            "D %d" % len(o.analysis.dropped),
            "B " + (",".join("%s=%s" % (num(x.id), dots(x.builds_on)) for x in o.analysis.concepts) or "-"),
            "M " + (",".join("%s>%s:%d" % (num(m.concept), num(m.primitive), int(m.similarity * 1e6 + 0.5)) for m in o.mappings) or "-"),
            "N " + dots(o.unmapped),
            "I " + (",".join("%s@%d<%s>%s" % (num(i.concept), i.layer, dots(i.composed_from), num(i.maps_to) if i.maps_to else "-") for i in o.items) or "-"),
        ]))
    return out


def run_models(cases):
    """The Rust and lunna transcenders are models: they are given the case as Lean is (the words as
    numbers, the primitives registered at the end) and answer the seven parts of the row."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(9, "transcender", [lean_line(c) for c in cases])
    fn = lunna_model(9, "transcender")
    dots = lambda xs: ".".join(map(str, xs)) or "-"  # noqa: E731
    rows = []
    for c in cases:
        sn, sd = c["sn"], c["sd"]
        cs = tuple({"id": x["k"], "toks": tuple(x["toks"])} for x in c["concepts"])
        ids = tuple(x["id"] for x in cs)
        every = tuple({"a": r["a"], "b": r["b"]} for r in c["rels"])
        builds = fn("keep")(ids, tuple({"a": r["a"], "b": r["b"]} for r in c["rels"] if r["kind"] == "builds-on"))
        prims = tuple({"name": n, "level": c["prims"][n]["level"], "toks": tuple(c["prims"][n]["toks"])} for n in c["live"])
        layers = fn("layers")(builds, ids)
        maps = fn("mappings")(sn, sd, prims, cs)
        deps = {k: fn("deps")(builds, k) for k in ids}
        map_of = {m["concept"]: str(m["prim"]["name"]) for m in reversed(maps)}

        def millionths(m):
            s = fn("msim")(m)
            return (2 * s["n"] * 1000000 + s["d"]) // (2 * s["d"])
        rows.append(" ; ".join([
            "L " + ("|".join(dots(l) for l in layers) or "-"),
            "U " + dots(fn("unlayered")(builds, ids)),
            "D %d" % (len(every) - len(fn("keep")(ids, every))),
            "B " + (",".join("%d=%s" % (k, dots(deps[k])) for k in ids) or "-"),
            "M " + (",".join("%d>%d:%d" % (m["concept"], m["prim"]["name"], millionths(m)) for m in maps) or "-"),
            "N " + dots(fn("unmapped")(sn, sd, prims, cs)),
            "I " + (",".join("%d@%d<%s>%s" % (k, i, dots(deps[k]), map_of.get(k, "-")) for i, l in enumerate(layers) for k in l) or "-"),
        ]))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261207)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("TranscenderDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases)}
    payload = [for_json(c) for c in cases]
    langs.update(other_languages("transcender", payload))
    langs.update(run_models(cases))
    concepts = sum(len(c["concepts"]) for c in cases)
    left = sum(0 if row.split(" ; ")[1] == "U -" else row.split(" ; ")[1].count(".") + 1 for row in lean)
    maps = sum(row.split(" ; ")[4].count(">") for row in lean)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "%d concepts, %d of them with no layer, %d mappings%s" % (concepts, left, maps, ("; given the words and the primitives registered, as Lean is" if lang.endswith("(model)") else ""))) else 0)


if __name__ == "__main__":
    main()
