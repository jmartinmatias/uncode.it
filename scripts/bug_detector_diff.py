"""Compare the bug-detector with its Lean definition, on random cases.

The bug detector's rules (proofs/lean/Uncode/Level4.lean: an alert goes only from a rule whose
condition is met, plain, consecutive or windowed; never inside the rule's cooldown; a recovery
only from a rule that was active; health is critical while a critical rule is active, degraded
while only warning rules are; `threshold` failed probes in a row open the circuit and the
detector is dead; while open and before the reset nothing is probed; a failed retry stays dead)
are about `Uncode.L4.bStep`. This runs that definition, through Lean's interpreter
(proofs/lean/diff/BugDetectorDiff.lean), beside the bug detector in Python, TypeScript and Go, on
one clock, through manual checks, and compares on every probe which rules alerted, which
recovered and the health. Not a proof that the code is right: a check that they agree.

    python3 scripts/bug_detector_diff.py [cases] [seed]   needs lean on PATH; node and go when present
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
SEV = {"i": "info", "w": "warn", "c": "critical"}


def some_case(rng):
    rules = []
    for _ in range(rng.randint(1, 4)):
        mode = rng.choice(["p", "p", "c%d" % rng.randint(2, 3), "w%d.%d" % (lambda s: (s, rng.randint(1, s)))(rng.randint(2, 4))])
        rules.append(rng.choice("iwc") + mode)
    t, probes = 0, []
    for _ in range(rng.randint(1, 20)):
        t += rng.choice([0, 1, 3, 10, 25, 60])
        probes.append("%d:%s" % (t, "e" if rng.random() < 0.25 else "".join(rng.choice("01") for _ in rules)))
    return {"cooldown": rng.choice([0, 5, 20, 50]), "threshold": rng.randint(1, 4), "reset": rng.choice([10, 40, 100]),
            "recover": rng.randint(1, 3), "rules": rules, "probes": probes}


def lean_line(c):
    return "%d %d %d %d ; %s ; %s" % (c["cooldown"], c["threshold"], c["reset"], c["recover"], " ".join(c["rules"]), " ".join(c["probes"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/BugDetectorDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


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

        def probe():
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
            clock[0], cur[0] = int(t), r
            events["a"], events["r"] = [], []
            reading = await d.check()
            closed = isinstance(reading.error, RuntimeError) and str(reading.error) == "circuit open"
            out.append("-" if closed else "%s/%s/%s" % (",".join(map(str, events["a"])), ",".join(map(str, events["r"])), d.state()))
        return " ".join(out)

    return [asyncio.run(one(c)) for c in cases]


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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "bug_detector_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "bug_detector_diff_go"), cases)
    bad = 0
    alerts = sum(len(s.split("/")[0].split(",")) for r in lean for s in r.split() if s != "-" and s.split("/")[0])
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d alerts)" % (lang, n - len(diffs), n, alerts))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
