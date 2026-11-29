"""Compare the event bus with its Lean definition, on random cases.

The event bus's rules (proofs/lean/Uncode/Level4.lean: a pattern without wildcards matches only
itself, `*` is exactly one part and `**` one part or more, none empty, a subscription gets every
matching event in the order published (the first only when it is for one event), a handler is
tried up to maxRetries + 1 times before the dead letter) are about `Uncode.L4.bRun`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/EventBusDiff.lean), beside the bus in
Python, TypeScript and Go, and compares what each subscription received, in order, how many tries
each took and whether it was delivered or dead-lettered. Not a proof that the code is right: a
check that they agree.

    python3 scripts/event_bus_diff.py [cases] [seed]        needs lean on PATH; node and go when present

Request-reply, replay windows and history are outside the model.
"""
import asyncio
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
PATTERNS = ["user.*", "user.**", "*.x", "**", "user.a", "us*r.a", "*", "a.*.c", "*.*", "user.**.c"]
TOPICS = ["user.a", "user.b.c", "user.", "user..c", "order.x", "user", "a.b.c", "us*r.a", "x", "user.a.c"]


def some_case(rng):
    subs = [rng.choice(PATTERNS) + ("!" if rng.random() < 0.2 else "") for _ in range(rng.randint(1, 4))]
    return {"retries": rng.randint(0, 2), "c": rng.randint(0, 3), "subs": subs,
            "topics": [rng.choice(TOPICS) for _ in range(rng.randint(0, 8))]}


def lean_line(c):
    return "%d %d ; %s ; %s" % (c["retries"], c["c"], " ".join(c["subs"]), " ".join(c["topics"]))


def fails(c, j, i):
    return (7 * j + 3 * i + c["c"]) % 4


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/EventBusDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def said(c, log):
    """log: per subscription, per event index, the tries and whether the last one succeeded."""
    out = []
    for j in range(len(c["subs"])):
        out.append("%d=%s" % (j, ",".join("%d:%s%d" % (i, "d" if ok else "x", n) for i, n, ok in log[j])))
    return ";".join(out)


def run_python(cases, bm=None):
    if bm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("eb_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "event-bus", "__init__.py"))
        bm = importlib.util.module_from_spec(spec)
        sys.modules["eb_for_diff"] = bm
        spec.loader.exec_module(bm)

    def one(c):
        bus = bm.event_bus(bm.EventBusOptions(max_retries=c["retries"], dead_letter=True))
        tries = {}
        order = [[] for _ in c["subs"]]
        for j, s in enumerate(c["subs"]):
            def h(e, j=j):
                i = e.payload
                if (j, i) not in tries:
                    tries[(j, i)] = 0
                    order[j].append(i)
                tries[(j, i)] += 1
                if tries[(j, i)] <= fails(c, j, i):
                    raise RuntimeError("not yet")
            (bus.subscribe_once if s.endswith("!") else bus.subscribe)(s.rstrip("!"), h)
        for i, t in enumerate(c["topics"]):
            bus.publish(t, i)
        log = [[(i, tries[(j, i)], tries[(j, i)] > fails(c, j, i)) for i in order[j]] for j in range(len(c["subs"]))]
        return said(c, log)

    return [one(c) for c in cases]


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "event_bus_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "event_bus_diff_go"), cases)
    bad = 0
    deliveries = sum(r.count(":") for r in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d deliveries)" % (lang, n - len(diffs), n, deliveries))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
