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
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


def some_case(rng):
    return {"cap": rng.randint(1, 5), "init": rng.randint(0, 9),
            "ops": [rng.choice(["s%d" % rng.randint(0, 99), "s%d" % rng.randint(0, 99), "u", "u", "r"]) for _ in range(rng.randint(1, 16))]}


def lean_line(c):
    return "%d %d ; %s" % (c["cap"], c["init"], " ".join(c["ops"]))


def run_python(cases):
    sm = python_brick(3, "store")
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
        out["rust (model)"] = [l.split(" ") for l in rust_rows(3, "store", [lean_line(c) for c in cases])]
    fn = lunna_model(3, "store")
    rows = []
    for c in cases:
        h, told, row = fn("s_new")(c["init"]), 0, []
        for op in c["ops"]:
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


def main():
    n, rng = arguments(600, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = [r.split(" ") for r in lean_rows("StoreDiff", [lean_line(c) for c in cases])]
    langs = {"python": run_python(cases), **other_languages("store", cases)}
    models = run_models(cases)
    langs.update(models)
    ops = sum(len(c["ops"]) for c in cases)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "%d operations%s" % (ops, "; no subscriber is called, a telling is a set or a move" if lang in models else "")) else 0)


if __name__ == "__main__":
    main()
