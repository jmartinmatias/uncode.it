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
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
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


def run_lean(cases):
    return lean_rows("GenesisDiff", [lean_line(c) for c in cases])


def num(word):
    return "dc" if word == "domain-core" else str(WORDS.index(word.lower()))


def show_analysis(subsystems, gaps, initial):
    mapped = ",".join(".".join(num(p) for p in s) or "-" for s in subsystems)
    covered = sum(1 for s in subsystems if s)
    return "%s %d/%d %d %s" % (mapped, covered, len(subsystems), gaps, ".".join(num(p) for p in initial) or "-")


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-7", "genesis", "__init__.py")
    spec = importlib.util.spec_from_file_location("genesis_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["genesis_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, gm=None):
    gm = gm or load_python()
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


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def run_models(cases):
    """The Rust and lunna genesis are models of the analysis: a spec is its words as numbers (0 to
    3 the common words, 999 "domain-core"), as the Lean driver reads it, not a text to cut."""
    out = {}
    if shutil.which("cargo"):
        text = rust_example("uncode-level7", "genesis_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = text.split("\n")[:len(cases)]
    spec = importlib.util.spec_from_file_location("lunna_genesis", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-7", "genesis.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    nums = lambda xs: ".".join("dc" if x == 999 else str(x) for x in xs) or "-"

    def show(a):
        return "%s %d/%d %d %s" % (",".join(nums(s["mapped"]) for s in a), fn("covered", a), len(a), fn("gaps", a), nums(fn("initial", a)))
    rows = []
    for c in cases:
        known, spawned, said = tuple(c["known"]), (), []
        for op in c["ops"]:
            if op[0] == "s":
                said.append("%d %d %d" % (len(spawned), fn("total_subs", spawned), fn("total_gaps", spawned)))
                continue
            sp = tuple(tuple(s) for s in op[1])
            a = fn("analyze", known, sp)
            if op[0] == "p":
                nxt = fn("spawn", known, c["max"], spawned, sp)
                if nxt is None:
                    said.append("bad")
                    continue
                spawned, a = nxt, nxt[-1]
            said.append(show(a) if len(a) else "bad")
        rows.append(" ; ".join(said))
    out["lunna (model)"] = rows
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    for c in cases:  # the drivers read the spec as text, as the code does
        c["texts"] = [spec_text(c, o[1]) if o[0] != "s" else "" for o in c["ops"]]
        c["names"] = known_names(c)
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "genesis_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "genesis_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        note = "; given the words, not the text to cut" if lang.endswith("(model)") else ""
        print("%-14s %d of %d cases agree with the Lean definition (%d operations%s)" % (lang, n - len(diffs), n, ops, note))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
