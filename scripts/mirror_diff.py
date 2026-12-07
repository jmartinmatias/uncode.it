"""Compare the mirror with its Lean definitions, on random runs of decisions.

The rules (proofs/lean/Uncode/Level10.lean, `mirror_*`: a confirmation or anchoring bias is exactly
a key or a first step that at least the threshold of decisions share; a recency bias is evidence in
at least two of the last three decisions; the biases come most frequent first, each once; a blind
spot is exactly an untested assumption, an alternative never chosen, or a topic of the first half
of the decisions that the second half lacks, most severe first, each once; what is found is told of
once; the journal keeps the last entries up to its capacity) are about `Uncode.L10.miBiases`,
`miShared`, `miSpots`, `miLastSeen`, `miFresh` and `miWrite`. This runs those definitions, through
Lean's interpreter (proofs/lean/diff/MirrorDiff.lean), beside the mirror in Python, TypeScript and
Go, on random runs in which decisions are traced, biases detected, blind spots searched, journal
entries written and the mirror destroyed, and compares every answer. The Rust and lunna mirrors
are models of these rules (pure functions; outcomes, steps and evidence are numbers and the key of
the outcome n is n / 10, as in the Lean model): they answer every operation of every case. What a
mirror remembers between the calls (what it told of, what it last found, the number of the next
journal entry) and that a destroyed mirror starts again are the driver's to keep for them, as the
Lean driver keeps them. Not a proof that the code is right: a check that they agree.

    python3 scripts/mirror_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def some_decision(rng, wide):
    # few outcomes, steps and pieces of evidence, so that they come back often
    keys, steps, ev = (4, 6, 6) if wide else (2, 3, 3)
    outcome = lambda: 10 * rng.randrange(keys) + rng.randrange(3)
    chain = [[rng.randrange(steps), rng.choice([0, 10, 29, 30, 31, 80, 100]),
              [rng.randrange(ev) for _ in range(rng.choice([0, 0, 1, 1, 2, 3]))]]
             for _ in range(rng.choice([1, 1, 2, 3]))]
    return ["t", outcome(), [outcome() for _ in range(rng.choice([0, 1, 2, 2, 3]))], chain]


def some_case(rng):
    wide = rng.random() < 0.5
    ops = []
    for _ in range(rng.randint(4, 22)):
        r = rng.random()
        if r < 0.55:
            ops.append(some_decision(rng, wide))
        elif r < 0.72:
            ops.append(["b"])
        elif r < 0.88:
            ops.append(["s"])
        elif r < 0.97:
            ops.append(["j"])
        else:
            ops.append(["x"])
    return {"th": rng.choice([2, 2, 3, 3, 4]), "cap": rng.randint(1, 4), "ops": ops}


def dots(xs):
    return ".".join(map(str, xs)) or "-"


def lean_line(c):
    def op(o):
        if o[0] != "t":
            return o[0]
        return "t %d %s %s" % (o[1], dots(o[2]), "/".join("%d:%d:%s" % (s[0], s[1], dots(s[2])) for s in o[3]))
    return "%d %d ; %s" % (c["th"], c["cap"], " ; ".join(op(o) for o in c["ops"]))


def outcome_name(n):
    """The outcome n as a text whose first three words say its key, n // 10."""
    return "Pick K%d now v%d" % divmod(n, 10)


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-10", "mirror", "__init__.py")
    spec = importlib.util.spec_from_file_location("mirror_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mirror_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, mm=None):
    mm = mm or load_python()
    num = lambda ident: ident.split("-")[1]
    out = []
    for c in cases:
        clock = {"t": 0}
        told = {"b": 0, "s": 0}
        m = mm.Mirror(mm.MirrorConfig(bias_threshold=c["th"], max_journal_entries=c["cap"], now=lambda: clock["t"]))

        def start():
            m.attach(mm.AttachableSystem("sys", "system"))
            m.on("bias:detected", lambda e: told.__setitem__("b", told["b"] + 1))
            m.on("blindspot:found", lambda e: told.__setitem__("s", told["s"] + 1))

        start()
        said = []
        for op in c["ops"]:
            if op[0] == "t":
                clock["t"] = len(m.decisions()) + 1
                d = m.trace_decision("d", outcome_name(op[1]),
                                     [mm.ReasoningStep("s%d" % s[0], tuple("e%d" % e for e in s[2]), s[1] / 100) for s in op[3]],
                                     [outcome_name(a) for a in op[2]])
                said.append(num(d.id))
            elif op[0] == "b":
                told["b"] = 0
                rows = []
                for b in m.detect_biases():
                    ids = ".".join(num(i) for i in b.affected_decisions)
                    if b.kind is mm.BiasKind.CONFIRMATION:
                        rows.append("c:%s:%s" % (b.pattern.split(" ")[1][1:], ids))
                    elif b.kind is mm.BiasKind.ANCHORING:
                        rows.append("a:%s:%s" % (b.pattern[1:], ids))
                    else:
                        rows.append("r:%s:%s" % (".".join(e[1:] for e in b.pattern.split(", ")), ids))
                said.append("%s +%d" % (",".join(rows) or "-", told["b"]))
            elif op[0] == "s":
                told["s"] = 0
                rows = []
                for s in m.find_blind_spots():
                    if s.kind is mm.BlindSpotKind.ASSUMED:
                        rows.append("A:%s" % s.subject[1:])
                    elif s.kind is mm.BlindSpotKind.UNEXPLORED:
                        w = s.subject.split(" ")
                        rows.append("U:%d" % (10 * int(w[1][1:]) + int(w[3][1:])))
                    else:
                        rows.append("N:%s@%d" % (s.subject[1:], s.last_considered))
                said.append("%s +%d" % (",".join(rows) or "-", told["s"]))
            elif op[0] == "j":
                m.write_journal("entry")
                said.append(",".join("%s=%d/%d" % (num(e.id), len(e.biases_found), len(e.blind_spots_found)) for e in m.journal()))
            else:
                m.destroy()
                start()
                said.append("ok")
        out.append(" ; ".join(said))
    return out


def run_models(cases):
    """The Rust and lunna mirrors are models: every answer is a function of the decisions given.
    What is remembered between the calls is kept here (and in the Rust driver) as the Lean driver
    keeps it."""
    out = {}
    if shutil.which("cargo"):
        text = rust_example("uncode-level10", "mirror_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = text.split("\n")[:len(cases)]
    spec = importlib.util.spec_from_file_location("lunna_mirror", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    sys.setrecursionlimit(100000)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-10", "mirror.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    rows = []
    for c in cases:
        ds, seen_b, seen_s, last_b, last_s, journal, written = (), (), (), 0, 0, (), 0
        said = []
        for op in c["ops"]:
            if op[0] == "t":
                chain = tuple({"conf": s[1], "desc": s[0], "evidence": tuple(s[2])} for s in op[3])
                ds = fn("trace", ds, op[1], tuple(op[2]), chain)
                said.append(str(len(ds)))
            elif op[0] == "b":
                found = fn("biases", c["th"], ds)
                new = fn("fresh_biases", seen_b, found)
                seen_b, last_b = seen_b + tuple(fn("bias_id", b) for b in new), len(found)
                shown = []
                for b in found:
                    what = dots(fn("shared", *ds[-3:])) if b["kind"] == "recency" else b["key"]
                    shown.append("%s:%s:%s" % (b["kind"][0], what, dots(b["ids"])))
                said.append("%s +%d" % (",".join(shown) or "-", len(new)))
            elif op[0] == "s":
                found = fn("spots", ds)
                new = fn("fresh", seen_s, found)
                seen_s, last_s = seen_s + tuple(new), len(found)
                shown = ["%s:%d%s" % (s["kind"][0].upper(), s["text"], "@%d" % fn("last_seen", ds, s["text"]) if s["kind"] == "neglected" else "")
                         for s in found]
                said.append("%s +%d" % (",".join(shown) or "-", len(new)))
            elif op[0] == "j":
                written += 1
                journal = fn("write", c["cap"], journal, (written, last_b, last_s))
                said.append(",".join("%d=%d/%d" % tuple(e) for e in journal))
            else:
                ds, seen_b, seen_s, last_b, last_s, journal, written = (), (), (), 0, 0, (), 0
                said.append("ok")
        rows.append(" ; ".join(said))
    out["lunna (model)"] = rows
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261207)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("MirrorDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "mirror_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "mirror_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    biases = sum(row.count("c:") + row.count("r:") + row.count("a:") for row in lean)
    spots = sum(row.count("A:") + row.count("U:") + row.count("N:") for row in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d operations, %d biases and %d blind spots listed)"
              % (lang, n - len(diffs), n, ops, biases, spots))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
