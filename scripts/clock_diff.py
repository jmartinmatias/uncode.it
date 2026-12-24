"""Compare the time each keeper gives a record with the Lean definition of the clock, on random cases.

The rules (proofs/lean/Uncode/Level4.lean: a record is never dated before the last one, whatever the
clock says; when the clock runs forward its time is kept) are about `Uncode.L4.kStamps`. This runs
that very definition, through Lean's interpreter (proofs/lean/diff/ClockDiff.lean), beside the
keeper in Python, TypeScript and Go (and the clock models of the Rust and lunna keepers, which
touch no file): each files requests on a real log, telling the keeper what
the clock says for each (`at`), forward or back, and the times recorded must be the same.

    python3 scripts/clock_diff.py [cases] [seed]        needs lean on PATH; node and go when present
"""
import os
import shutil
import sys
import tempfile

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

RULES = {"free": {"approval": False}}


def stamp(s):
    """Seconds after 2026-11-29T00:00:00Z, written as the keeper writes times."""
    return "2026-11-29T%02d:%02d:%02dZ" % (s // 3600, s // 60 % 60, s % 60)


def run_python(cases, work):
    k = python_brick(4, "keeper")
    out = []
    for n, c in enumerate(cases):
        path = os.path.join(work, "py-%d.json" % n)
        k.init(path)
        for s in c:
            k.request(path, RULES, "agent:a", "note", "free", at=stamp(s))
        out.append([q["when"] for q in k.requests(path, RULES)])
    return out


def run_models(cases):
    """The Rust and lunna keepers are the model of the clock, not file keepers: stamps from no record."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = [[stamp(int(x)) for x in l.split()] for l in rust_rows(4, "clock", [" ".join(map(str, c)) for c in cases])]
    k_stamps = lunna_model(4, "keeper")("k_stamps")
    out["lunna (model)"] = [[stamp(int(x)) for x in k_stamps(0, tuple(c))] for c in cases]
    return out


def main():
    n, rng = arguments(300, 20261129)
    cases = []
    for _ in range(n):
        s, c = rng.randint(0, 40000), []
        for _ in range(rng.randint(1, 10)):
            s = max(0, s + rng.choice([rng.randint(0, 120), -rng.randint(1, 600), 0]))  # forward, back, or standing still
            c.append(s)
        cases.append(c)
    lean = [[stamp(int(x)) for x in r.split(" ")] for r in lean_rows("ClockDiff", [" ".join(map(str, c)) for c in cases])]
    work = tempfile.mkdtemp(prefix="clock-diff-")
    try:
        langs = {"python": run_python(cases, work),
                 **other_languages("clock", {"work": work, "cases": [[stamp(s) for s in c] for c in cases]})}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    langs.update(run_models(cases))
    back = sum(any(b < a for a, b in zip(c, c[1:])) for c in cases)
    sys.exit(1 if report(langs, lean, lambda i: " ".join(stamp(s) for s in cases[i]), "%d of them with the clock going back" % back, label="clock:") else 0)


if __name__ == "__main__":
    main()
