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
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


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


def check_of(th):
    k = int(th.strip("<>!"))
    return (lambda v: v > k) if th[0] == ">" else (lambda v: v < k)


def run_python(cases):
    mm = python_brick(3, "monitor")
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
        out["rust (model)"] = rust_rows(3, "monitor", [lean_line(c) for c in cases])
    fn = lunna_model(3, "monitor")
    show = {"reading": lambda e: "r%d" % e["t"], "alert": lambda e: "a%d@%d" % (e["i"], e["t"]),
            "recovery": lambda e: "v%d" % e["i"], "error": lambda e: "e%d" % e["t"]}
    rows = []
    for c in cases:
        ths = tuple({"above": th[0] == ">", "crit": th.endswith("!"), "k": int(th.strip("<>!"))} for th in c["thresholds"])
        obs = tuple({"failed": v == "x", "t": int(t), "v": 0 if v == "x" else int(v)} for t, v in (o.split(":") for o in c["readings"]))
        r = fn("run")(ths, c["cooldown"], c["window"], obs)
        hist = ",".join("%d:%s" % (o["t"], "x" if o["failed"] else o["v"]) for o in r["st"]["hist"])
        rows.append(",".join(show[e["e"]](e) for e in r["evs"]) + "/" + fn("status")(ths, r["st"])[0] + "/" + hist)
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("MonitorDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("monitor", cases)}
    models = run_models(cases)
    langs.update(models)
    alerts = sum(r.split("/")[0].count("a") for r in lean)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), lambda lang: "%d alerts in all%s" % (alerts, "; readings are handed in, no probe or clock" if lang in models else "")) else 0)


if __name__ == "__main__":
    main()
