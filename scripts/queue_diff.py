"""Compare the queue with its Lean definition as a machine, on random cases.

The queue's rules as a machine (proofs/lean/Uncode/Level3.lean: never more than the size limit in
line, a message out at most once at a time, retried at the front within its retries, then a dead
letter, everything accounted for) are about `Uncode.L3.qmStep`. This runs that definition, through
Lean's interpreter (proofs/lean/diff/QueueDiff.lean), beside the queue in Python, TypeScript and Go
with one consumer whose every message the test ends by hand (ok or fail), and checks after every
event how many are in line and which is first, the message out, what was consumed in order and the
dead letters in order (the TypeScript and Go queues show only the length and front of their line).
The queue models in Rust and lunna (the same machine as pure functions: they have no handler to
run) are given the same events with a `take` after each, and their whole line, not only its length
and front, must be the definition's. Left out for them: the real handler and its promise.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/queue_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

The code takes the next message as soon as it is free; the model is given a `take` after every
event, one of the orders its theorems cover. After `clear` the model drops the message out at once;
the code cannot stop a handler that is running, and ignores what it says when it comes back. So the
test lets that handler come back (as ok) right after the clear. Retries are made at once (no delay).
"""
import asyncio
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows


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


def reduce(answer):
    """line/out/consumed/dead -> how many in line and which is first, out, consumed, dead: the
    TypeScript and Go queues show only the length and the front of their line."""
    line, rest = answer.split("/", 1)
    items = [] if line == "-" else line.split(",")
    return "%d:%s/%s" % (len(items), items[0] if items else "-", rest)


def show(xs):
    return ",".join(map(str, xs)) or "-"


def run_python(cases):
    qm = python_brick(3, "queue")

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


def run_models(cases):
    """The queue as a machine in Rust and lunna: the whole answer of each event, line included."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = [l.split(" ") for l in rust_rows(3, "queue", [lean_line(c) for c in cases])]
    fn = lunna_model(3, "queue")
    rows = []
    for c in cases:
        s, row = fn("qm_new")(), []
        for e in c["events"]:
            if e[0] == "p":
                event = {"kind": "push", "m": int(e[1:])}
            elif e[0] == "b":
                event = {"kind": "batch", "ms": tuple(int(x) for x in e[1:].split(","))}
            else:
                event = {"kind": e}
            s = fn("qm_step")(c["cap"], c["retries"], fn("qm_step")(c["cap"], c["retries"], s, event), {"kind": "take"})
            row.append("%s/%s/%s/%s" % (show(x["m"] for x in s["line"]), "-" if s["out"] is None else s["out"]["m"],
                                        show(s["consumed"]), show(s["dead"])))
        rows.append(row)
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(400, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    whole = [r.split(" ") for r in lean_rows("QueueDiff", [lean_line(c) for c in cases])]
    lean = [[reduce(a) for a in row] for row in whole]
    langs = {"python": run_python(cases), **other_languages("queue", cases)}
    models = run_models(cases)
    langs.update(models)
    events = sum(len(c["events"]) for c in cases)
    want = lambda lang: whole if lang in models else lean  # a model shows its whole line, the code its length and front
    note = lambda lang: "%d events%s" % (events, ", the whole line; no handler is run" if lang in models else "")
    sys.exit(1 if report(langs, want, lambda i: lean_line(cases[i]), note) else 0)


if __name__ == "__main__":
    main()
