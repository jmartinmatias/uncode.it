"""Compare the lock models of the Rust and lunna keepers with the Lean definition, on random schedules.

The keeper's theorems about the lock (proofs/lean/Uncode/Level4.lean: with the lock, two writers
never lose a record) are about `Uncode.L4.kStepA` and `kStepB`. This runs those very definitions,
through Lean's interpreter (proofs/lean/diff/LockDiff.lean), beside `Disk::step` in Rust and
`step_a`, `step_b` in lunna, on the same schedules, and the whole state after every step must be
the same. The file keepers of Python, TypeScript and Go are exercised on real files, with writers
killed at random, by scripts/mixed_writers.py. Added 30 Nov 2026.

    python3 scripts/lock_diff.py [cases] [seed]        needs lean on PATH; cargo when present
"""
import importlib.util
import os
import random
import shutil
import subprocess
import sys

from diff_common import rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def run_lean(lines):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/LockDiff.lean"], cwd=LEAN, input="".join(l + "\n" for l in lines),
                         capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(lines):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [r.split(" ") if r else [] for r in rows]


def run_rust(lines):
    p_text = rust_example("uncode-level4", "lock_diff", "".join(l + "\n" for l in lines))
    return [r.split(" ") if r else [] for r in p_text.split("\n")[:len(lines)]]


def run_lunna(lines):
    spec = importlib.util.spec_from_file_location("lunna_ld", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-4", "keeper.lunna")).env
    step = {"a": lunna.lookup(env, "step_a", 0), "b": lunna.lookup(env, "step_b", 0)}
    rows = []
    for line in lines:
        d, row = lunna.call(lunna.lookup(env, "disk0", 0), []), []
        for c in line:
            lunna.STEPS[0] = 0
            d = lunna.call(step[c], [d])
            row.append("%d,%s,%d,%d,%d,%d" % (d["file"], d["lock"] or "-", d["a"], d["b"], d["copy_a"], d["copy_b"]))
        rows.append(row)
    return rows


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261130)
    lines = ["".join(rng.choice("ab") for _ in range(rng.randint(1, 12))) for _ in range(n)]
    lean = run_lean(lines)
    langs = {"lunna (model)": run_lunna(lines)}
    if shutil.which("cargo"):
        langs["rust (model)"] = run_rust(lines)
    steps, bad = sum(len(l) for l in lines), 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d schedules agree with the Lean definition (%d steps)" % (lang, n - len(diffs), n, steps))
        for i in diffs[:4]:
            print("   schedule:", lines[i])
            print("   lean:", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
