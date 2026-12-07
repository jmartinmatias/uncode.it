"""Compare the store's history, undo and redo with their Lean definition, on random cases.

The store's rules (proofs/lean/Uncode/Level3.lean: always somewhere in its history, the history
within its limit, a set is the state, a set forgets the redo, a redo takes back an undo) are about
`Uncode.L3.sSet`, `sUndo` and `sRedo`. This runs those definitions, through Lean's interpreter
(proofs/lean/diff/StoreDiff.lean), beside the store in Python, TypeScript and Go, and checks after
every set, undo and redo the state and how many times subscribers have been told. The store
models in Rust and lunna are the history alone: they answer the state, and the count of tellings is
made as the Lean driver makes it (a set tells, an undo or redo tells when the model moved), since
they have no subscribers to call.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/store_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present
"""
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    return {"cap": rng.randint(1, 5), "init": rng.randint(0, 9),
            "ops": [rng.choice(["s%d" % rng.randint(0, 99), "s%d" % rng.randint(0, 99), "u", "u", "r"]) for _ in range(rng.randint(1, 16))]}


def lean_line(c):
    return "%d %d ; %s" % (c["cap"], c["init"], " ".join(c["ops"]))


def run_lean(cases):
    return [r.split(" ") for r in lean_rows("StoreDiff", [lean_line(c) for c in cases], keep_empty=False)]


def run_python(cases):
    import importlib.util
    spec = importlib.util.spec_from_file_location("store_for_diff", os.path.join(ROOT, "implementations", "python", "level-3", "store", "__init__.py"))
    sm = importlib.util.module_from_spec(spec)
    sys.modules["store_for_diff"] = sm
    spec.loader.exec_module(sm)
    rows = []
    for c in cases:
        s, told = sm.store(c["init"], max_history=c["cap"]), [0]
        s.subscribe(lambda st: told.__setitem__(0, told[0] + 1))
        row = []
        for op in c["ops"]:
            if op[0] == "s":
                s.set(int(op[1:]))
            elif op == "u":
                s.undo()
            else:
                s.redo()
            row.append("%d/%d" % (s.get(), told[0]))
        rows.append(row)
    return rows


def run_models(cases):
    """The store's history in Rust and lunna. No subscriber is called: a telling is a set, or a move."""
    out = {}
    if shutil.which("cargo"):
        printed = rust_example("uncode-level3", "store_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = [l.split(" ") for l in printed.split("\n")[:len(cases)]]
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_sd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-3", "store.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    rows = []
    for c in cases:
        h, told, row = fn("s_new")(c["init"]), 0, []
        for op in c["ops"]:
            lunna.STEPS[0] = 0
            if op[0] == "s":
                h, told = fn("s_set")(c["cap"], h, int(op[1:])), told + 1
            else:
                was = h["idx"]
                h = fn("s_undo" if op == "u" else "s_redo")(h)
                told += h["idx"] != was
            row.append("%d/%d" % (fn("s_state")(h), told))
        rows.append(row)
    out["lunna (model)"] = rows
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "store_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "store_diff_go"), cases)
    models = run_models(cases)
    langs.update(models)
    ops = sum(len(c["ops"]) for c in cases)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d operations%s)" % (lang, n - len(diffs), n, ops, "; no subscriber is called, a telling is a set or a move" if lang in models else ""))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
