"""Compare the event bus with its Lean definition, on random cases.

The event bus's rules (proofs/lean/Uncode/Level4.lean: a pattern without wildcards matches only
itself, `*` is exactly one part and `**` one part or more, none empty, a subscription gets every
matching event in the order published (the first only when it is for one event), a handler is
tried up to maxRetries + 1 times before the dead letter) are about `Uncode.L4.bRun`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/EventBusDiff.lean), beside the bus in
Python, TypeScript and Go, and compares what each subscription received, in order, how many tries
each took and whether it was delivered or dead-lettered. The models of the rules in Rust and lunna
answer the same cases (they call no handlers: they are told how often each one fails). Not a proof
that the code is right: a check that they agree.

    python3 scripts/event_bus_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

Request-reply, replay windows and history are outside the model.
"""
import shutil
import sys

from diff_common import arguments, lean_rows, lunna_model, other_languages, python_brick, report, rust_rows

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


def said(c, log):
    """log: per subscription, per event index, the tries and whether the last one succeeded."""
    out = []
    for j in range(len(c["subs"])):
        out.append("%d=%s" % (j, ",".join("%d:%s%d" % (i, "d" if ok else "x", n) for i, n, ok in log[j])))
    return ";".join(out)


def run_python(cases):
    bm = python_brick(4, "event-bus")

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


def run_models(cases):
    """The Rust and lunna buses are the model of the rules: told how often each handler fails."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_rows(4, "event_bus", [lean_line(c) for c in cases])
    fn = lunna_model(4, "event_bus")
    expect, try_ = fn("expect"), fn("try_")
    rows = []
    for c in cases:
        topics = tuple(tuple(t.split(".")) for t in c["topics"])
        log = []
        for j, s in enumerate(c["subs"]):
            got = expect(tuple(s.rstrip("!").split(".")), s.endswith("!"), topics)
            tries = [try_(c["retries"], fails(c, j, i)) for i in got]
            log.append([(i, x["tries"], x["ok"]) for i, x in zip(got, tries)])
        rows.append(said(c, log))
    out["lunna (model)"] = rows
    return out


def main():
    n, rng = arguments(800, 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = lean_rows("EventBusDiff", [lean_line(c) for c in cases])
    langs = {"python": run_python(cases), **other_languages("event_bus", cases), **run_models(cases)}
    deliveries = sum(r.count(":") for r in lean)
    sys.exit(1 if report(langs, lean, lambda i: lean_line(cases[i]), "%d deliveries" % deliveries) else 0)


if __name__ == "__main__":
    main()
