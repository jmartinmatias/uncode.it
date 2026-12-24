"""Compare the genesis with its Lean definition, on random cases.

The genesis's rules (proofs/lean/Uncode/Level7.lean: a subsystem names exactly the known primitives
among its words, each once; it is a gap exactly when it names none; the covered subsystems and the
gaps are all of them, and full coverage is no gap; a spawned factory starts with the primitives of
the gaps, each once and none of them a common word, or "domain-core" when there is none; a spec with
no subsystem, or a spawn past the limit, is refused; the status adds up what was spawned) are about
`Uncode.L7`'s `gnAnalyze`, `gnInitial` and `gnSpawn`. This runs those definitions, through Lean's
interpreter (proofs/lean/diff/GenesisDiff.lean), beside the genesis in Python, TypeScript and Go,
on random specs, and compares every answer. The Rust and lunna genesis are models of the analysis
(pure functions; words are numbers, as in the Lean model): they answer every operation of every
case. How the text of a spec is cut into words (capitals, commas, too short a section) is not theirs
to answer: they are given the words. Not a proof that the code is right: a check that they agree.

    python3 scripts/genesis_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

# Words 0 to 3 are common words; a section of one word never uses the two that are three letters
# long, which the code drops as too short to be a subsystem.
WORDS = ["the", "with", "build", "and", "ledger", "invoice", "payment", "audit", "report", "account",
         "queue", "cache", "retry", "stream", "signal", "budget"]


def some_spec(rng):
    if rng.random() < 0.05:
        return []
    if rng.random() < 0.08:  # only dots: not empty as text, yet no subsystem
        return [[] for _ in range(rng.randint(1, 3))]
    spec = []
    for _ in range(rng.randint(1, 5)):
        n = rng.choice([0, 1, 2, 2, 3, 4])
        if n == 0:
            spec.append([])
        elif n == 1:
            spec.append([rng.choice([1, 2] + list(range(4, 16)))])
        else:
            spec.append([rng.choice(range(16)) for _ in range(n)])
    return spec


def some_case(rng):
    known = rng.sample(range(4, 16), rng.randint(0, 5))
    ops = []
    for _ in range(rng.randint(1, 8)):
        r = rng.random()
        if r < 0.45:
            ops.append(["a", some_spec(rng)])
        elif r < 0.85:
            ops.append(["p", some_spec(rng)])
        else:
            ops.append(["s"])
    # how each word is written: some in capitals, to show the match ignores case
    caps = [rng.random() < 0.2 for _ in WORDS]
    # and between the words of a sentence, a space or a comma (both split words)
    return {"max": rng.choice([1, 2, 3, 100]), "known": known, "caps": caps, "comma": rng.random() < 0.3, "ops": ops}


def spec_lean(spec):
    return "|".join(".".join(map(str, s)) or "" for s in spec) or "-"


def spec_text(c, spec):
    """The spec as the code reads it: sentences of words."""
    def word(k):
        return WORDS[k].capitalize() if c["caps"][k] else WORDS[k]
    return ". ".join((", " if c["comma"] else " ").join(word(k) for k in s) for s in spec) + ("." if spec else "")


def known_names(c):
    return [WORDS[k].upper() if c["caps"][k] else WORDS[k] for k in c["known"]]


def lean_line(c):
    ops = [o[0] if o[0] == "s" else "%s %s" % (o[0], spec_lean(o[1])) for o in c["ops"]]
    return "%d ; %s ; %s" % (c["max"], ".".join(map(str, c["known"])) or "-", " ; ".join(ops))


def num(word):
    return "dc" if word == "domain-core" else str(WORDS.index(word.lower()))


def show_analysis(subsystems, gaps, initial):
    mapped = ",".join(".".join(num(p) for p in s) or "-" for s in subsystems)
    covered = sum(1 for s in subsystems if s)
    return "%s %d/%d %d %s" % (mapped, covered, len(subsystems), gaps, ".".join(num(p) for p in initial) or "-")


def run_python(cases):
    gm = python_brick(7, "genesis")
    out = []
    for c in cases:
        g = gm.Genesis(gm.GenesisConfig(known_primitives=known_names(c), max_spawned=c["max"]))
        said = []
        for op in c["ops"]:
            if op[0] == "s":
                s = g.status()
                said.append("%d %d %d" % (s.spawned, s.total_subsystems, s.total_gaps))
                continue
            text = spec_text(c, op[1])
            try:
                if op[0] == "a":
                    a = g.analyze(text)
                    if not a.subsystems:
                        said.append("bad")
                        continue
                else:
                    a = asyncio.run(g.spawn(text)).analysis
            except ValueError:
                said.append("bad")
                continue
            said.append(show_analysis([s.mapped_primitives for s in a.subsystems], len(a.gaps), gm.initial_primitives(a)))
        out.append(" ; ".join(said))
    return out


def run_models(cases):
    """The Rust and lunna genesis are models of the analysis: a spec is its words as numbers (0 to
    3 the common words, 999 "domain-core"), as the Lean driver reads it, not a text to cut."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(7, "genesis", [lean_line(c) for c in cases])
    fn = lunna_model(7, "genesis")
    nums = lambda xs: ".".join("dc" if x == 999 else str(x) for x in xs) or "-"

    def show(a):
        return "%s %d/%d %d %s" % (",".join(nums(s["mapped"]) for s in a), fn("covered")(a), len(a), fn("gaps")(a), nums(fn("initial")(a)))
    rows = []
    for c in cases:
        known, spawned, said = tuple(c["known"]), (), []
        for op in c["ops"]:
            if op[0] == "s":
                said.append("%d %d %d" % (len(spawned), fn("total_subs")(spawned), fn("total_gaps")(spawned)))
                continue
            sp = tuple(tuple(s) for s in op[1])
            a = fn("analyze")(known, sp)
            if op[0] == "p":
                nxt = fn("spawn")(known, c["max"], spawned, sp)
                if nxt is None:
                    said.append("bad")
                    continue
                spawned, a = nxt, nxt[-1]
            said.append(show(a) if len(a) else "bad")
        rows.append(" ; ".join(said))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    for c in cases:  # the drivers read the spec as text, as the code does
        c["texts"] = [spec_text(c, o[1]) if o[0] != "s" else "" for o in c["ops"]]
        c["names"] = known_names(c)
    lean = lean_rows("GenesisDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("genesis", cases), **run_models(cases)}
    ops = sum(len(c["ops"]) for c in cases)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "%d operations%s" % (ops, ("; given the words, not the text to cut" if lang.endswith("(model)") else ""))) else 0)


if __name__ == "__main__":
    main()
