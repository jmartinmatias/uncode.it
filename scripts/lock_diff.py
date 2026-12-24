"""Compare the lock models of the Rust and lunna keepers with the Lean definition, on random schedules.

The keeper's theorems about the lock (proofs/lean/Uncode/Level4.lean: with the lock, two writers
never lose a record) are about `Uncode.L4.kStepA` and `kStepB`. This runs those very definitions,
through Lean's interpreter (proofs/lean/diff/LockDiff.lean), beside `Disk::step` in Rust and
`step_a`, `step_b` in lunna, on the same schedules, and the whole state after every step must be
the same. The file keepers of Python, TypeScript and Go are exercised on real files, with writers
killed at random, by scripts/mixed_writers.py. Added 30 Nov 2026.

    python3 scripts/lock_diff.py [cases] [seed]        needs lean on PATH; cargo when present
"""
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, report, rust_rows


def run_lunna(lines):
    fn = lunna_model(4, "keeper")
    step = {"a": fn("step_a"), "b": fn("step_b")}
    rows = []
    for line in lines:
        d, row = fn("disk0")(), []
        for c in line:
            d = step[c](d)
            row.append("%d,%s,%d,%d,%d,%d" % (d["file"], d["lock"] or "-", d["a"], d["b"], d["copy_a"], d["copy_b"]))
        rows.append(row)
    return rows


def main():
    n, rng = arguments(500, 20261130)
    lines = ["".join(rng.choice("ab") for _ in range(rng.randint(1, 12))) for _ in range(n)]
    split = lambda rows: [r.split(" ") if r else [] for r in rows]
    lean = split(lean_rows("LockDiff", lines))
    langs = {"lunna (model)": run_lunna(lines)}
    if shutil.which("cargo"):
        langs["rust (model)"] = split(rust_rows(4, "lock", lines))
    steps = sum(len(l) for l in lines)
    sys.exit(1 if report(langs, lean, lambda i: lines[i], "%d steps" % steps, of="schedules", label="schedule:") else 0)


if __name__ == "__main__":
    main()
