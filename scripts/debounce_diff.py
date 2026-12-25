"""Compare debounce with its Lean definition, on random cases.

The rules of debounce (proofs/lean/Uncode/Level1.lean: a burst fires once, with the last call's
argument, after the quiet period; cancel fires nothing; flush fires the waiting call once) are about
`debounceRun`. This runs that definition, through Lean's interpreter (proofs/lean/diff/DebounceDiff.lean),
beside the real debounce in Python, TypeScript and Go, whose function writes down when it was called and
with what, and beside the models in Rust and lunna. The whole list of firings must be the same: how
many, in what order, with which argument and at which instant.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/debounce_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is a delay of 0 to 5 ticks, leading or not, and 1 to 12 calls, cancels and flushes 0 to 7 ticks
apart, so many fall exactly on the instant a timer runs out: the timer comes first, as in the model.
The clocks are those of scripts/diff_clock.py: moved by hand in Python and TypeScript, the real one in
Go. Go is not given the cases where a delay of 0 meets a next event at the same instant: on a real
clock nothing says which of the two comes first.
"""
import os
import random
import shutil
import sys

from diff_clock import TICK_MS, HandClock
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example


def some_case(rng):
    t, events = 0, []
    for n in range(rng.randint(1, 12)):
        t += rng.choice([0, 1, 1, 2, 3, 5, 7])
        events.append([rng.choice("ccccccxf"), t, n])
    return {"d": rng.randint(0, 5), "leading": rng.random() < 0.5, "events": events}


def line(c):
    return "%d %d ; %s" % (c["leading"], c["d"], " ".join("%s%d:%d" % tuple(e) for e in c["events"]))


def show(fired):
    return " ".join("%d@%s" % (a, t) for t, a in fired) or "-"


def run_python(cases):
    module, out = python_brick(1, "debounce"), []
    for c in cases:
        clock, fired = HandClock(), []
        clock.install(module)
        f = module.debounce(lambda a: fired.append((clock.now, a)), c["d"] * TICK_MS, leading=c["leading"])
        for kind, t, a in c["events"]:
            clock.run_to(t)
            f(a) if kind == "c" else f.cancel() if kind == "x" else f.flush()
        clock.run_out()
        out.append(show(fired))
    return out


def run_lunna(cases):
    run, kinds = lunna_model(1, "debounce")("run"), {"c": "call", "x": "cancel", "f": "flush"}
    return [show([(x["at"], x["arg"]) for x in run(c["leading"], c["d"], tuple({"arg": a, "at": t, "kind": kinds[k]} for k, t, a in c["events"]))])
            for c in cases]


def at_once(c):
    """A delay of 0 and two events at one instant."""
    return c["d"] == 0 and len({t for _, t, _ in c["events"]}) < len(c["events"])


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261224)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "debounce_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        rows = iter(run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "debounce_diff_go"), [c for c in cases if not at_once(c)]))
        langs["go"] = [None if at_once(c) else next(rows) for c in cases]
    if shutil.which("cargo"):
        langs["rust (model)"] = rust_example("uncode-level1", "debounce_diff", "".join(x + "\n" for x in lines)).splitlines()
    langs["lunna (model)"] = run_lunna(cases)
    sys.exit(1 if report(langs, lean_rows("DebounceDiff", lines), lines.__getitem__, "%d events" % (sum(len(c["events"]) for c in cases)), skipped=True) else 0)


if __name__ == "__main__":
    main()
