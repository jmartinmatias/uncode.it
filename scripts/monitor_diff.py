"""Compare the monitor with its Lean definition, on random cases.

The monitor's rules (proofs/lean/Uncode/Level3.lean: a threshold alerts only on a new breach and
recovers only after one, two alerts of a threshold are never closer than the cooldown, a failed
reading emits an error, changes no threshold and makes the status critical, the history is the
last `window` readings) are about `Uncode.L3.mnRun`. This runs that definition, through Lean's
interpreter (proofs/lean/diff/MonitorDiff.lean), beside the monitor in Python, TypeScript and Go,
driving each with its own clock and `check()`, and compares the events in order, the status and
the history. The monitor models in Rust and lunna (a reading there is a value or a failure at a
time, handed in: no probe is called and no clock read) answer the same: events, status, history.
Not a proof that the code is right: a check that they agree.

    python3 scripts/monitor_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

Timers (start, stop) are outside the model.
"""
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    ths = []
    for _ in range(rng.randint(0, 3)):
        ths.append("%s%d%s" % (rng.choice("<>"), rng.randint(0, 9), rng.choice(["", "!"])))
    t, obs = 0, []
    for _ in range(rng.randint(0, 12)):
        t += rng.choice([0, 1, 5, 10, 30, 100])
        obs.append("%d:%s" % (t, "x" if rng.random() < 0.15 else rng.randint(0, 9)))
    return {"cooldown": rng.choice([0, 0, 10, 50, 200]), "window": rng.randint(1, 6), "thresholds": ths, "readings": obs}


def lean_line(c):
    return "%d %d ; %s ; %s" % (c["cooldown"], c["window"], " ".join(c["thresholds"]), " ".join(c["readings"]))


def run_lean(cases):
    return lean_rows("MonitorDiff", [lean_line(c) for c in cases])


def check_of(th):
    k = int(th.strip("<>!"))
    return (lambda v: v > k) if th[0] == ">" else (lambda v: v < k)


def run_python(cases, mm=None):
    if mm is None:
        sys.path.insert(0, os.path.join(ROOT, "implementations", "python", "level-3"))
        import monitor as mm
    out = []
    for c in cases:
        clock = [0]
        state = {"v": None}

        def probe():
            if state["v"] is None:
                raise RuntimeError("down")
            return state["v"]
        ths = {"t%d" % i: mm.Threshold(check=check_of(th), severity="critical" if th.endswith("!") else "warning")
               for i, th in enumerate(c["thresholds"])}
        m = mm.monitor(probe, thresholds=ths, cooldown_ms=c["cooldown"], window_size=c["window"], now=lambda: clock[0])
        evs = []
        m.on("reading", lambda r: evs.append("r%d" % round(r.timestamp * 1000)))
        m.on("alert", lambda a: evs.append("a%s@%d" % (a["name"][1:], round(a["reading"].timestamp * 1000))))
        m.on("recovery", lambda a: evs.append("v%s" % a["name"][1:]))
        m.on("error", lambda e: evs.append("e%d" % clock[0]))
        for o in c["readings"]:
            t, v = o.split(":")
            clock[0] = int(t)
            state["v"] = None if v == "x" else int(v)
            m.check()
        hist = ",".join("%d:%s" % (round(r.timestamp * 1000), "x" if r.error is not None else r.value) for r in m.history())
        out.append(",".join(evs) + "/" + m.status()[0] + "/" + hist)
    return out


def run_models(cases):
    """The monitor models in Rust and lunna: readings are handed in, no probe is called."""
    out = {}
    if shutil.which("cargo"):
        printed = rust_example("uncode-level3", "monitor_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = printed.split("\n")[:len(cases)]
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_mod", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-3", "monitor.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    show = {"reading": lambda e: "r%d" % e["t"], "alert": lambda e: "a%d@%d" % (e["i"], e["t"]),
            "recovery": lambda e: "v%d" % e["i"], "error": lambda e: "e%d" % e["t"]}
    rows = []
    for c in cases:
        ths = tuple({"above": th[0] == ">", "crit": th.endswith("!"), "k": int(th.strip("<>!"))} for th in c["thresholds"])
        obs = tuple({"failed": v == "x", "t": int(t), "v": 0 if v == "x" else int(v)} for t, v in (o.split(":") for o in c["readings"]))
        lunna.STEPS[0] = 0
        r = fn("run")(ths, c["cooldown"], c["window"], obs)
        hist = ",".join("%d:%s" % (o["t"], "x" if o["failed"] else o["v"]) for o in r["st"]["hist"])
        rows.append(",".join(show[e["e"]](e) for e in r["evs"]) + "/" + fn("status")(ths, r["st"])[0] + "/" + hist)
    out["lunna (model)"] = rows
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "monitor_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "monitor_diff_go"), cases)
    models = run_models(cases)
    langs.update(models)
    bad = 0
    alerts = sum(r.split("/")[0].count("a") for r in lean)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d alerts in all%s)" % (lang, n - len(diffs), n, alerts, "; readings are handed in, no probe or clock" if lang in models else ""))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
