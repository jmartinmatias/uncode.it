"""Compare the bug-detector with its Lean definition, on random cases.

The bug detector's rules (proofs/lean/Uncode/Level4.lean: an alert goes only from a rule whose
condition is met, plain, consecutive or windowed; never inside the rule's cooldown; a recovery
only from a rule that was active; health is critical while a critical rule is active, degraded
while only warning rules are; `threshold` failed probes in a row open the circuit and the
detector is dead; while open and before the reset nothing is probed; a failed retry stays dead;
one trial on an open circuit, whoever asks, and a result that lands late changes nothing)
are about `Uncode.L4.bStep`, `bAsk` and `bLand`. This runs that definition, through Lean's interpreter
(proofs/lean/diff/BugDetectorDiff.lean), beside the bug detector in Python, TypeScript and Go, on
one clock, through manual checks, and compares on every probe which rules alerted, which
recovered and the health. The models of the rules in Rust and lunna answer the same probes (they
probe nothing: each reading and its time is passed in). Not a proof that the code is right: a check
that they agree.

Since 7 Dec 2026 a third of the cases hold checks that overlap: `<time>:?` is a check whose probe
stays out, `!<n>:<result>` lands one of the probes still out (the one numbered n modulo how many are
out; nothing happens when none is). The detectors are driven with a probe
that waits for the driver; the models are asked through `ask` and `land`.

    python3 scripts/bug_detector_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
SEV = {"i": "info", "w": "warn", "c": "critical"}


def some_case(rng):
    rules = []
    for _ in range(rng.randint(1, 4)):
        mode = rng.choice(["p", "p", "c%d" % rng.randint(2, 3), "w%d.%d" % (lambda s: (s, rng.randint(1, s)))(rng.randint(2, 4))])
        rules.append(rng.choice("iwc") + mode)
    t, probes = 0, []
    overlap = rng.random() < 1 / 3
    fails = 0.5 if overlap else 0.25

    def result():
        return "e" if rng.random() < fails else "".join(rng.choice("01") for _ in rules)
    for _ in range(rng.randint(1, 20)):
        t += rng.choice([0, 1, 3, 10, 25, 60] if not overlap else [0, 0, 1, 3, 10, 25])
        kind = rng.random() if overlap else 1.0
        if kind < 0.4:
            probes.append("%d:?" % t)
        elif kind < 0.65:
            # which probes are out is the circuit's answer, so the landing names one by a number
            # taken modulo how many are out, and says nothing when none is
            probes.append("!%d:%s" % (rng.randrange(1000), result()))
        else:
            probes.append("%d:%s" % (t, result()))
    return {"cooldown": rng.choice([0, 5, 20, 50]), "threshold": rng.randint(1, 4), "reset": rng.choice([10, 40, 100]),
            "recover": rng.randint(1, 3), "rules": rules, "probes": probes}


def lean_line(c):
    return "%d %d %d %d ; %s ; %s" % (c["cooldown"], c["threshold"], c["reset"], c["recover"], " ".join(c["rules"]), " ".join(c["probes"]))


def run_lean(cases):
    """The definition's answers, and the two counts each line ends with (see the driver)."""
    rows = lean_rows("BugDetectorDiff", [lean_line(c) for c in cases])
    counts = [tuple(int(x) for x in r.rsplit("#", 1)[1].split(",")) for r in rows]
    return [r.rsplit("#", 1)[0].strip() for r in rows], sum(a for a, _ in counts), sum(b for _, b in counts)


def mode_of(r):
    m = r[1:]
    if m.startswith("c"):
        return {"consecutive": int(m[1:])}
    if m.startswith("w"):
        s, th = m[1:].split(".")
        return {"window": {"size": int(s), "threshold": int(th)}}
    return {}


def run_python(cases, bm=None):
    if bm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("bd_for_diff", os.path.join(ROOT, "implementations", "python", "level-4", "bug-detector", "__init__.py"))
        bm = importlib.util.module_from_spec(spec)
        sys.modules["bd_for_diff"] = bm
        spec.loader.exec_module(bm)

    async def one(c):
        clock, cur, events = [0], [None], {"a": [], "r": []}
        hold, futures, checks = [False], [], []

        async def probe():
            if hold[0]:  # this probe stays out until the driver lands it
                futures.append(asyncio.get_running_loop().create_future())
                return await futures[-1]
            if cur[0] == "e":
                raise RuntimeError("down")
            return cur[0]

        def rule(i, r):
            return bm.DetectionRule(name=str(i), check=lambda rd, i=i: rd.value is not None and rd.value[i] == "1",
                                    severity=SEV[r[0]], **mode_of(r))
        d = bm.bug_detector({"type": "custom", "probe": probe}, [rule(i, r) for i, r in enumerate(c["rules"])],
                            lambda a: events["a"].append(int(a.rule)),
                            bm.BugDetectorOptions(cooldown_ms=c["cooldown"], cb_threshold=c["threshold"], cb_reset_ms=c["reset"],
                                                  recovery_readings=c["recover"], now=lambda: clock[0]))
        d.on("recovery", lambda e: events["r"].append(int(e["rule"])))
        out = []
        for p in c["probes"]:
            t, r = p.split(":")
            events["a"], events["r"] = [], []
            if r == "?":
                clock[0], hold[0], n = int(t), True, len(futures)
                task = asyncio.ensure_future(d.check())
                for _ in range(5):
                    await asyncio.sleep(0)
                hold[0] = False
                if len(futures) > n:
                    checks.append(task)
                out.append("+" if len(futures) > n else "-")
                continue
            if t.startswith("!"):
                if not futures:
                    out.append(".")
                    continue
                k = int(t[1:]) % len(futures)
                f, task = futures.pop(k), checks.pop(k)
                if r == "e":
                    f.set_exception(RuntimeError("down"))
                else:
                    f.set_result(r)
                await task
                out.append("%s/%s/%s" % (",".join(map(str, events["a"])), ",".join(map(str, events["r"])), d.state()))
                continue
            clock[0], cur[0] = int(t), r
            reading = await d.check()
            closed = isinstance(reading.error, RuntimeError) and str(reading.error) == "circuit open"
            out.append("-" if closed else "%s/%s/%s" % (",".join(map(str, events["a"])), ",".join(map(str, events["r"])), d.state()))
        return " ".join(out)

    return [asyncio.run(one(c)) for c in cases]


def lunna_model(level, name):
    """The lunna interpreter and a way to call the functions of one lunna model by name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_for_diff", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    sys.setrecursionlimit(100000)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", level, name + ".lunna")).env

    def fn(f):
        def go(*args):
            lunna.STEPS[0] = 0
            return lunna.call(lunna.lookup(env, f, 0), list(args))
        return go
    return fn


def run_models(cases):
    """The Rust and lunna bug detectors are the model of the rules: each reading and its time passed in."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_example("uncode-level4", "bug_detector_diff", "".join(lean_line(c) + "\n" for c in cases)).split("\n")[:len(cases)]
    fn = lunna_model("level-4", "bug_detector")
    start, step, ask, land = fn("start"), fn("step"), fn("ask"), fn("land")

    def rule(r):
        m = mode_of(r)
        w = m.get("window", {})
        return {"sev": SEV[r[0]], "mode": "consec" if "consecutive" in m else "window" if w else "plain",
                "n": m.get("consecutive", 0), "size": w.get("size", 0), "thr": w.get("threshold", 0)}
    rows = []
    for c in cases:
        cfg = {"cooldown": c["cooldown"], "threshold": c["threshold"], "reset": c["reset"], "recover": c["recover"],
               "rules": tuple(rule(r) for r in c["rules"])}
        st, row, out_now = start(cfg), [], []
        for p in c["probes"]:
            t, r = p.split(":")
            if r == "?":
                a = ask(st, int(t))
                if a["may"]:
                    out_now.append((int(t), st["open"]))
                st = a["st"]
                row.append("+" if a["may"] else "-")
                continue
            rd = None if r == "e" else tuple(b == "1" for b in r)
            if t.startswith("!"):
                if not out_now:
                    row.append(".")
                    continue
                t0, trial = out_now.pop(int(t[1:]) % len(out_now))
                s = land(cfg, st, trial, t0, rd)
            else:
                s = step(cfg, st, int(t), rd)
            st, o = s["st"], s["out"]
            row.append("%s/%s/%s" % (",".join(map(str, o["alerts"])), ",".join(map(str, o["recovered"])), st["health"]) if o["probed"] else "-")
        rows.append(" ".join(row))
    out["lunna (model)"] = rows
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean, refused, late = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "bug_detector_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "bug_detector_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    alerts = sum(len(s.split("/")[0].split(",")) for r in lean for s in r.split() if "/" in s and s.split("/")[0])
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d alerts)" % (lang, n - len(diffs), n, alerts))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    overlapping = sum(1 for c in cases if any(p.endswith(":?") for p in c["probes"]))
    print("%d of the cases hold checks that overlap: %d checks refused because the trial was out, %d results landed late on an open circuit"
          % (overlapping, refused, late))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
