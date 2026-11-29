"""Compare the worker with its Lean definition, on random cases.

The worker's rules (proofs/lean/Uncode/Level3.lean: never more running than the limit, every task
submitted somewhere and the counts adding up, nothing begun unless running, a stop that ends,
a kill for good) are about `Uncode.L3.wStep`. This runs that definition, through Lean's interpreter
(proofs/lean/diff/WorkerDiff.lean), beside the worker in Python, TypeScript and Go, with tasks the
test ends by hand (oldest running first), and checks after every event the status, how many wait,
how many run, and how many completed, failed and were turned away.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/worker_diff.py [cases] [seed]        needs lean on PATH; node and go when present

The code begins tasks by itself while there is room, so the model is given `begin` after every
event until nothing more can begin. A killed worker reports itself as stopped in the code; the
model's `killed` is shown as `stopped` too. Retries are 0 (the model has none).
Go's `Pending` counts the running tasks as well (SPEC: still different); the Go runner takes them off.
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


def some_case(rng):
    events, n = [], 0
    for _ in range(rng.randint(1, 16)):
        k = rng.choice(["start", "start", "stop", "kill", "s", "s", "s", "s", "ok", "ok", "ok", "fail", "fail"])
        if k == "kill" and rng.random() < 0.6:
            k = "s"  # a kill ends everything: keep it rarer
        if k == "s":
            n += 1
            events.append("s%d" % n)
        else:
            events.append(k)
    return {"limit": rng.randint(1, 3), "events": events}


def lean_line(c):
    return "%d ; %s" % (c["limit"], " ".join(c["events"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/WorkerDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [r.split(" ") for r in rows]


def run_python(cases):
    import importlib.util
    spec = importlib.util.spec_from_file_location("worker_for_diff", os.path.join(ROOT, "implementations", "python", "level-3", "worker", "__init__.py"))
    wm = importlib.util.module_from_spec(spec)
    sys.modules["worker_for_diff"] = wm
    spec.loader.exec_module(wm)

    async def one(c):
        running = []  # the futures of the tasks running, oldest first

        async def task(t):
            fut = asyncio.get_running_loop().create_future()
            running.append(fut)
            try:
                if not await fut:
                    raise RuntimeError("failed")
                return t
            finally:
                if fut in running:
                    running.remove(fut)

        w = wm.worker(task, wm.WorkerOptions(concurrency=c["limit"], retries=0)) if hasattr(wm, "WorkerOptions") else wm.worker(task, concurrency=c["limit"], retries=0)
        answers, keep = [], []

        async def settle():
            for _ in range(12):
                await asyncio.sleep(0)

        row = []
        for e in c["events"]:
            if e == "start":
                w.start()
            elif e == "stop":
                keep.append(asyncio.ensure_future(w.stop()))
            elif e == "kill":
                w.kill()
            elif e[0] == "s":
                fut = asyncio.ensure_future(w.submit(int(e[1:])))
                fut.add_done_callback(lambda f: answers.append(f.result()))
                keep.append(fut)
            elif e in ("ok", "fail") and running:
                running[0].set_result(e == "ok")
            await settle()
            m = w.metrics()
            rejected = sum(1 for a in answers if not a and ("stopped" in str(a.error) or "killed" in str(a.error)))
            row.append("%s/%d/%d/%d/%d/%d" % (w.status(), m["pending"], len(running), m["completed"], m["failed"], rejected))
        w.kill()
        await settle()
        for f in keep:
            f.cancel()
        return row

    return [asyncio.run(one(c)) for c in cases]


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "worker_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "worker_diff_go"), cases)
    events = sum(len(c["events"]) for c in cases)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d events)" % (lang, n - len(diffs), n, events))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
