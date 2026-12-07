"""Compare the synthesizer with its Lean definitions, on random domains.

The rules (proofs/lean/Uncode/Level9.lean, `synthesizer_*`: a mapping between two domains is one to
one, every pair reaches the threshold, what is left over cannot be paired, a primitive is mapped or
a gap and never both, an exact mapping is an isomorphism, the abstractions kept are the most novel,
in order, no more than the cap, and the snapshots kept are the newest) are about `Uncode.L9.syMap`,
`syGapsA`, `syGapsB`, `syExact`, `syCands`, `syKeep`, `syRetain`, `syAdd` and `syRemove`. This runs
those definitions, through Lean's interpreter (proofs/lean/diff/SynthesizerDiff.lean), beside the
synthesizer in Python, TypeScript and Go, on random domains that are added, replaced and removed
while isomorphisms, gaps and abstractions are asked for, and compares every answer, the scores to
the thousandth. The Rust and lunna synthesizers are models (pure functions; names are numbers and
scores whole thousandths, as in the Lean model): they answer every operation of every case, the
domains and the snapshots kept being values given and returned. A property or a relationship given
twice is given to them once, as the Lean driver gives it. Not a proof that the code is right: a
check that they agree.

    python3 scripts/synthesizer_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def some_domain(rng, ident):
    names = rng.sample(range(1, 8), rng.randint(0, 5))
    if names and rng.random() < 0.04:    # two primitives of one name: refused
        names.append(rng.choice(names))
    props_top = rng.choice([3, 4, 6])
    prims = [{"name": n, "props": [rng.randrange(1, props_top) for _ in range(rng.choice([0, 1, 2, 2, 3, 4]))]} for n in names]
    rels = []
    if names:
        for _ in range(rng.choice([0, 0, 1, 2, 3, 5, 7])):
            rels.append([rng.choice(names), rng.choice(names), rng.randint(1, 2)])
        if rels and rng.random() < 0.25:     # one relationship given twice: kept once
            rels.append(list(rng.choice(rels)))
        if rng.random() < 0.04:              # an end that is no primitive: refused
            rels.append([rng.choice(names), 9, 1])
    return {"id": ident, "prims": prims, "rels": rels}


def some_case(rng):
    doms = [some_domain(rng, rng.randint(1, 3)) for _ in range(rng.randint(2, 5))]
    ops = [["a", 0], ["a", 1]]
    if rng.random() < 0.3:      # a domain and its copy under other names: an exact isomorphism
        src = rng.choice(doms)
        perm = dict(zip(range(1, 10), rng.sample(range(1, 10), 9)))
        doms.append({"id": src["id"] % 3 + 1,
                     "prims": [{"name": perm[p["name"]], "props": list(p["props"])} for p in src["prims"]],
                     "rels": [[perm[a], perm[b], k] for a, b, k in src["rels"]]})
        ops = [["a", doms.index(src)], ["a", len(doms) - 1], ["s"]]
    for _ in range(rng.randint(3, 12)):
        r = rng.random()
        if r < 0.3:
            ops.append(["a", rng.randrange(len(doms))])
        elif r < 0.37:
            ops.append(["r", rng.randint(1, 3)])
        else:
            ops.append([rng.choice("igxss")])
    return {"th": rng.choice([0, 100, 250, 300, 300, 300, 500, 1000]),
            "nv": rng.choice([0, 200, 200, 200, 700, 800, 801, 1000]),
            "cap": rng.choice([1, 2, 3, 5, 20, 20]), "snaps": rng.choice([1, 2, 50]),
            "doms": doms, "ops": ops}


def dots(xs):
    return ".".join(map(str, xs)) or "-"


def lean_line(c):
    doms = ["d %d %d %s %s" % (key, d["id"],
                               "/".join("%d:%s" % (p["name"], dots(p["props"])) for p in d["prims"]) or "-",
                               "/".join(dots(r) for r in d["rels"]) or "-")
            for key, d in enumerate(c["doms"])]
    return "%d %d %d %d ; %s" % (c["th"], c["nv"], c["cap"], c["snaps"],
                                 " ; ".join(doms + [" ".join(map(str, o)) for o in c["ops"]]))


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-9", "synthesizer", "__init__.py")
    spec = importlib.util.spec_from_file_location("synthesizer_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["synthesizer_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def th(x):
    return int(round(x * 1000))


def show_isos(isos):
    return "+".join("%s>%s[%s]c%dp%de%d" % (
        i.domain_a[1:], i.domain_b[1:],
        ",".join("%s=%s:%d" % (m.primitive_a[1:], m.primitive_b[1:], th(m.structural_similarity)) for m in i.mappings),
        th(i.confidence), i.preserved, int(i.exact)) for i in isos) or "-"


def show_gaps(gaps):
    return ",".join("%s>%s:%s" % (g.source_domain[1:], g.target_domain[1:], g.analogous_concept[1:]) for g in gaps) or "-"


def show_abs(abstractions):
    return ",".join("%s:%s>%s:%s:%d:%d:%d" % (
        a.kind[0], a.source_domains[0][1:], a.source_domains[1][1:], "=".join(c[1:] for c in a.source_concepts),
        th(a.novelty), th(a.utility), th(a.feasibility)) for a in abstractions) or "-"


def run_python(cases, sm=None):
    sm = sm or load_python()
    out = []
    for c in cases:
        s = sm.Synthesizer(sm.SynthesizerConfig(similarity_threshold=c["th"] / 1000, novelty_threshold=c["nv"] / 1000,
                                                max_abstractions=c["cap"], max_snapshots=c["snaps"]))
        said = []
        for op in c["ops"]:
            if op[0] == "a":
                d = c["doms"][op[1]]
                try:
                    s.add_domain(sm.Domain(
                        id="d%d" % d["id"], name="D",
                        primitives=tuple(sm.Primitive(name="p%d" % p["name"], properties=tuple("q%d" % x for x in p["props"])) for p in d["prims"]),
                        relationships=tuple(sm.Relationship("p%d" % a, "p%d" % b, "k%d" % k) for a, b, k in d["rels"])))
                    said.append("ok")
                except ValueError:
                    said.append("refused")
            elif op[0] == "r":
                said.append(str(s.remove_domain("d%d" % op[1])).lower())
            elif op[0] == "i":
                said.append(show_isos(s.find_isomorphisms()))
            elif op[0] == "g":
                said.append(show_gaps(s.identify_gaps()))
            elif op[0] == "x":
                said.append(show_abs(s.generate_abstractions()))
            else:
                snap = s.synthesize()
                said.append("%s | %s | %s | %d" % (show_isos(snap.isomorphisms), show_gaps(snap.gaps), show_abs(snap.abstractions), len(s.snapshots())))
        out.append(" ; ".join(said))
    return out


def run_models(cases):
    """The Rust and lunna synthesizers are models: the domains kept and the snapshots are values
    given and returned; properties and relationships are given once each, as the Lean driver has it."""
    out = {}
    if shutil.which("cargo"):
        text = rust_example("uncode-level9", "synthesizer_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = text.split("\n")[:len(cases)]
    spec = importlib.util.spec_from_file_location("lunna_synthesizer", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-9", "synthesizer.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    once = lambda xs: tuple(dict.fromkeys(xs))  # noqa: E731
    commas = lambda xs, sep=",": sep.join(xs) or "-"  # noqa: E731

    def isos(th, doms):
        said = []
        for x in fn("pairs_of", doms):
            a, b = x["a"], x["b"]
            m = fn("iso", th, a, b)
            if m:
                said.append("%d>%d[%s]c%dp%de%d" % (a["id"], b["id"], ",".join("%d=%d:%d" % (p["a"], p["b"], p["sim"]) for p in m),
                                                    fn("confidence", m), fn("preserved", m, a, b), int(fn("exact", m, a, b) is True)))
        return commas(said, "+")

    def gaps(th, doms):
        said = []
        for x in fn("pairs_of", doms):
            a, b = x["a"], x["b"]
            m = fn("iso", th, a, b)
            said += ["%d>%d:%d" % (a["id"], b["id"], n) for n in fn("gaps_a", m, a["prims"])]
            said += ["%d>%d:%d" % (b["id"], a["id"], n) for n in fn("gaps_b", m, b["prims"])]
        return commas(said)

    def kept(c, doms):
        return commas("%s:%d>%d:%s:%d:%d:%d" % (q["kind"][0], q["src"], q["tgt"], str(q["a"]) if q["b"] is None else "%d=%d" % (q["a"], q["b"]),
                                                q["novelty"], q["utility"], q["feasibility"])
                      for q in fn("keep", c["nv"], c["cap"], fn("all_cands", c["th"], doms)))
    rows = []
    for c in cases:
        given = [{"id": d["id"], "prims": tuple({"name": p["name"], "props": once(p["props"])} for p in d["prims"]),
                  "rels": tuple({"kind": k, "src": a, "tgt": b} for a, b, k in once(tuple(r) for r in d["rels"]))} for d in c["doms"]]
        doms, snaps, said = (), (), []
        for op in c["ops"]:
            if op[0] == "a":
                ok = fn("valid", given[op[1]]) is True
                if ok:
                    doms = fn("add", doms, given[op[1]])
                said.append("ok" if ok else "refused")
            elif op[0] == "r":
                said.append(str(any(d["id"] == op[1] for d in doms)).lower())
                doms = fn("remove", doms, op[1])
            elif op[0] == "i":
                said.append(isos(c["th"], doms))
            elif op[0] == "g":
                said.append(gaps(c["th"], doms))
            elif op[0] == "x":
                said.append(kept(c, doms))
            else:
                snaps = fn("retain", c["snaps"], snaps, 0)
                said.append("%s | %s | %s | %d" % (isos(c["th"], doms), gaps(c["th"], doms), kept(c, doms), len(snaps)))
        rows.append(" ; ".join(said))
    out["lunna (model)"] = rows
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261207)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("SynthesizerDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "synthesizer_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "synthesizer_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    pairs = sum(row.count("=") for row in lean)
    exact = sum(row.count("e1") for row in lean)
    refused = sum(row.count("refused") for row in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d operations, %d pairs listed, %d exact, %d domains refused)"
              % (lang, n - len(diffs), n, ops, pairs, exact, refused))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
