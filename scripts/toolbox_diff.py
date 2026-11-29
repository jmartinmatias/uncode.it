"""Compare the toolbox with its Lean definition of a whole call, on random cases.

The toolbox's theorems about whole calls (proofs/lean/Uncode/Level5.lean: at most one open request
per key, one request per key for a tool that is not repeatable, nothing tried while refused or
waiting) are about `Uncode.L5.tStep`. This runs that very definition, through Lean's interpreter
(proofs/lean/diff/ToolboxDiff.lean), and the toolbox in Python, TypeScript and Go on the same
cases, each on a real log file, with a new toolbox for every event as after a restart. Every
event must leave the key's requests with the same statuses, oldest first, and make the same
number of attempts. Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/toolbox_diff.py [cases] [seed]        needs lean on PATH; node and go when present

A case: a tool (repeatable or not, under a free rule or one that needs ana's approval), then up
to eight events on one key: a call (the tool's only_if saying yes or no; a limit of tries and which
attempts succeed), the same call during which the process dies, ana approving or denying the
newest request, a person resolving one left started, asking once more after a failure (retry).
How a death is made: Python, the tool raises
KeyboardInterrupt, which nothing catches; TypeScript, the call runs in a child process and the tool
ends the process with process.exit; Go, the call runs in its own goroutine and the tool ends it with
runtime.Goexit. In each case the process (or thread) is gone and what it wrote stays. What a dying
call tried is not compared: it is not in the log.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}


def some_case(rng):
    events = []
    for _ in range(rng.randint(1, 8)):
        k = rng.choice("cccckadrRR")
        if k in "ck":
            events.append("%s%s%d:%s" % (k, "Y" if rng.random() < 0.8 else "N", rng.randint(0, 3),
                                         "".join(rng.choice("+--") for _ in range(rng.randint(0, 3)))))
        elif k == "r":
            events.append("r" + rng.choice("+-"))
        else:
            events.append(k)
    return {"rep": rng.random() < 0.5, "gated": rng.random() < 0.4, "events": events}


def lean_line(c):
    return "%d %d ; %s" % (c["rep"], c["gated"], " ".join(c["events"]))


def blind_deaths(c, row):
    return [a.split("/")[0] + "/?" if e[0] == "k" else a for e, a in zip(c["events"], row)]


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/ToolboxDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    lines = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(lines) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [blind_deaths(c, l.split(" ")) for c, l in zip(cases, lines)]


def run_python(cases, work):
    import importlib.util
    spec = importlib.util.spec_from_file_location("toolbox_for_diff", os.path.join(ROOT, "implementations", "python", "level-5", "toolbox", "__init__.py"))
    tb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tb)
    k = tb.keeper
    answers = []
    for n, c in enumerate(cases):
        path = os.path.join(work, "py-%d.json" % n)
        k.init(path)
        out = []
        for e in c["events"]:
            made = [0]
            stories = [s for s in tb.history(path, RULES, "agent:a") if s["key"] == "k"]
            newest = stories[-1]["id"] if stories else None
            try:
                if e[0] in "ck":
                    now, (limit, outs) = e[1] == "Y", e[2:].split(":")
                    dies = e[0] == "k"

                    def fn(args):
                        made[0] += 1
                        if dies:
                            raise KeyboardInterrupt  # the process dies while the tool runs
                        if outs[made[0] - 1:made[0]] != "+":
                            raise RuntimeError("attempt failed")
                        return made[0]
                    box = tb.toolbox(path, RULES, "agent:a", {"t": {
                        "fn": fn, "rule": "money" if c["gated"] else "free", "attempts": int(limit),
                        "repeatable": c["rep"], "only_if": lambda: now}})
                    box.call("t", None, key="k")
                elif e == "R":
                    box = tb.toolbox(path, RULES, "agent:a", {"t": {
                        "fn": lambda a: None, "rule": "money" if c["gated"] else "free", "repeatable": c["rep"]}})
                    box.retry("k")
                elif newest and e in ("a", "d"):
                    k.answer(path, RULES, "approve" if e == "a" else "deny", newest, "person:ana")
                elif newest and e[0] == "r":
                    if e == "r+":
                        k.resolve(path, RULES, newest, "person:ops", done="it is there")
                    else:
                        k.resolve(path, RULES, newest, "person:ops", failed="it is not")
            except (tb.ToolboxError, k.KeeperError, KeyboardInterrupt):
                pass
            stories = [s["status"] for s in tb.history(path, RULES, "agent:a") if s["key"] == "k"]
            out.append("%s/%s" % (",".join(stories) or "-", "?" if e[0] == "k" else made[0]))
        answers.append(out)
    return answers


def run_other(cases, cmd, cwd, work):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps({"work": work, "rules": RULES, "cases": cases}),
                         capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261129
    rng = random.Random(seed)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    work = tempfile.mkdtemp(prefix="toolbox-diff-")
    try:
        langs = {"python": run_python(cases, work)}
        if shutil.which("node"):
            langs["typescript"] = run_other(cases, ["npx", "tsx", os.path.join(ROOT, "scripts", "toolbox_diff_ts.ts")], ROOT, work)
        if shutil.which("go"):
            langs["go"] = run_other(cases, ["go", "run", "."], os.path.join(ROOT, "scripts", "toolbox_diff_go"), work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    events = sum(len(c["events"]) for c in cases)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d events)" % (lang, n - len(diffs), n, events))
        for i in diffs[:5]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
