"""Compare the queue with its Lean definition as a machine, on random cases.

The queue's rules as a machine (proofs/lean/Uncode/Level3.lean: never more than the size limit in
line, a message out at most once at a time, retried at the front within its retries, then a dead
letter, everything accounted for) are about `Uncode.L3.qmStep`. This runs that definition, through
Lean's interpreter (proofs/lean/diff/QueueDiff.lean), beside the queue in Python, TypeScript and Go
with one consumer whose every message the test ends by hand (ok or fail), and checks after every
event how many are in line and which is first, the message out, what was consumed in order and the
dead letters in order (the TypeScript and Go queues show only the length and front of their line).
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/queue_diff.py [cases] [seed]        needs lean on PATH; node and go when present

The code takes the next message as soon as it is free; the model is given a `take` after every
event, one of the orders its theorems cover. After `clear` the model drops the message out at once;
the code cannot stop a handler that is running, and ignores what it says when it comes back. So the
test lets that handler come back (as ok) right after the clear. Retries are made at once (no delay).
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
    for _ in range(rng.randint(1, 14)):
        k = rng.choice(["p", "p", "p", "b", "ok", "ok", "fail", "fail", "clear"])
        if k == "p":
            n += 1
            events.append("p%d" % n)
        elif k == "b":
            ms = list(range(n + 1, n + 1 + rng.randint(1, 3)))
            n += len(ms)
            events.append("b" + ",".join(map(str, ms)))
        else:
            events.append(k)
    return {"cap": rng.randint(1, 4), "retries": rng.randint(0, 2), "events": events}


def lean_line(c):
    return "%d %d ; %s" % (c["cap"], c["retries"], " ".join(c["events"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/QueueDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [[reduce(a) for a in r.split(" ")] for r in rows]


def reduce(answer):
    """line/out/consumed/dead -> how many in line and which is first, out, consumed, dead: the
    TypeScript and Go queues show only the length and the front of their line."""
    line, rest = answer.split("/", 1)
    items = [] if line == "-" else line.split(",")
    return "%d:%s/%s" % (len(items), items[0] if items else "-", rest)


def show(xs):
    return ",".join(map(str, xs)) or "-"


def run_python(cases):
    import importlib.util
    spec = importlib.util.spec_from_file_location("queue_for_diff", os.path.join(ROOT, "implementations", "python", "level-3", "queue", "__init__.py"))
    qm = importlib.util.module_from_spec(spec)
    sys.modules["queue_for_diff"] = qm  # its dataclasses look themselves up by module name
    spec.loader.exec_module(qm)

    async def one(c):
        q = qm.queue(qm.QueueOptions(max_size=c["cap"], max_retries=c["retries"], retry_delay_ms=0))
        out = {"fut": None, "msg": None}
        consumed = []

        async def handler(m):
            fut = asyncio.get_running_loop().create_future()
            out["fut"], out["msg"] = fut, m
            try:
                await fut
            finally:
                out["fut"], out["msg"] = None, None

        q.consume(handler)
        q.on("consume", lambda m: consumed.append(m))

        async def settle():
            for _ in range(10):
                await asyncio.sleep(0)

        row = []
        for e in c["events"]:
            try:
                if e[0] == "p":
                    q.push(int(e[1:]))
                elif e[0] == "b":
                    q.push_batch([int(x) for x in e[1:].split(",")])
                elif e == "ok" and out["fut"]:
                    out["fut"].set_result(None)
                elif e == "fail" and out["fut"]:
                    out["fut"].set_exception(RuntimeError("no"))
                elif e == "clear":
                    q.clear()
                    if out["fut"]:
                        await settle()  # the handler that was out comes back; the queue ignores it
                        if out["fut"]:
                            out["fut"].set_result(None)
            except OverflowError:
                pass
            await settle()
            row.append("%d:%s/%s/%s/%s" % (q.size(), "-" if q.peek() is None else q.peek(), "-" if out["msg"] is None else out["msg"],
                                           show(consumed), show(q.dead_letter())))
        if out["fut"]:
            out["fut"].set_result(None)
            await settle()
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
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "queue_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "queue_diff_go"), cases)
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
