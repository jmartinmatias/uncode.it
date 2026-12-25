"""Compare defer with its Lean definition, on random cases.

The rules of defer (proofs/lean/Uncode/Level1.lean: the work runs once, at the delay; its own value or
error comes out; a cancel no later than the delay means it never runs and the promise settles at the
cancel; a later cancel changes nothing) are about `deferRun`, which uses `deferOutcomeOf`. This runs
that definition, through Lean's interpreter (proofs/lean/diff/DeferDiff.lean), beside the real defer in
Python, TypeScript and Go, and beside the models in Rust and lunna. Compared for every piece of work:
how it ended, with which value or whose error, at which instant the promise settled, and at which
instants the work was called, so also how often.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/defer_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is a program that defers 1 to 4 pieces of work, begun 0 to 3 ticks apart, each with a delay of 0
to 5 ticks and up to three cancels. For the definition each one stands alone, so a piece of work that
disturbs another is seen. About 3 in 10 are cancelled in time. The definition is given half ticks: a
cancel "at" the instant the work is due comes a hair before it (an even number) or just after it (an odd
one), and both are tried. A cancel at half tick 0 is the next statement after the call.
Some delays are 25 to 145 days: longer than one timer of JavaScript holds, or just not. Go cannot play
those on a real clock and is not given these cases. A delay of 0 is given as 0, or left out, or as
something that counts as 0: -50, NaN, the word "375" (in Go, where a delay is an int, only -50).
What the definition does not know, and what the drivers do with it:
- The work may take 1 to 3 ticks: a function that returns a promise (TypeScript, Python), one that
  blocks (Go). The definition's work takes no time, so that time is taken off the instant the promise
  settled. Cancels that come while the work runs are late ones: nothing may change.
- The work may cancel itself when it starts: a cancel half a tick after it was due.
- Nobody may listen until all is over. Then the instant is not known and "?" stands in its place. Or
  nobody ever asks: then only the runs are known. In TypeScript a cancel that is reported as an unhandled
  rejection is added to the answer, and a timer that is left when all is over; in Python, any error that
  reaches the event loop, except that of work that failed and was never asked about.
- In Python a second waiter may be cancelled while it waits. That is not a cancel of the work: nothing
  may change. TypeScript and Go have no way to do this.
- Every promise that is asked at all is asked again at the end and must give the same answer.
The clocks are those of scripts/diff_clock.py: moved by hand in Python and TypeScript, the real one in
Go. Cancels are given in time order, as real time gives them. In Go the work fails by a panic, and the
brick puts words before the error: it counts as unchanged when `errors.Is` finds it. On the real clock
a timer of 0 can run out before the next statement is reached: then that piece of work is played again.
That clock forgives a brick that is always late by less than half a unit (up to 32 ms), so the Go driver
asks for that on its own and fails when work never begins within 2 ms of its delay.
Left out: an endless delay, and Python outside a running loop. The definition has no such thing; the
bricks' own tests have them.
"""
import asyncio
import math
import os
import random
import shutil
import sys

from diff_clock import TICK_MS, run
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example


FAR = [17179869, 17179870, 40000000, 100000000]  # ticks. JavaScript's longest timer is 2147483647 ms: 17179869.176
ZEROS = {"0": (0,), "none": (), "below": (-50,), "nan": (math.nan,), "word": ("375",)}  # how a delay of 0 is given


def some_work(rng, value, far):
    d, takes = rng.choice(FAR if far else [0, 0, 1, 1, 2, 3, 5]), rng.choice([0, 0, 1, 2, 3])
    due, late, heard = 2 * d, rng.random() < 0.5, rng.choice(["now"] * 5 + ["end", "no"])
    some = [due + 1, rng.randint(due + 1, due + 2 * takes + 3)] if late else [due, due + 1, rng.randint(0, due), rng.randint(due // 2, due + 3)]
    return {"start": rng.randint(0, 3), "delay": d, "given": "ms" if d else rng.choice(list(ZEROS)), "takes": takes,
            "fails": rng.random() < 0.4, "value": value, "own": rng.random() < 0.25, "heard": heard,
            "leaves": rng.randint(0, d + takes) if heard != "no" and rng.random() < 0.3 else None,
            "cancels": sorted(rng.choice(some) for _ in range(rng.choice([0, 1, 1, 2, 3])))}


def some_case(rng):
    far = rng.randrange(16)  # one long delay in a case, or none: a second one would hide a timer the first left
    works = [some_work(rng, i, i == far) for i in range(rng.randint(1, 4))]
    return {"works": works, "events": timeline(works)}


def timeline(works):
    """What the program does, in order: [tick, when, what, which work]. When: 0 a hair before the timers
    of the tick, 1 at the tick, 2 after its timers. A cancel right after the call is a 1 as well."""
    events = []
    for i, w in enumerate(works):
        events.append([w["start"], 1, "start", i])
        events += [[w["start"] + h // 2, 1 if h == 0 else 2 * (h % 2), "cancel", i] for h in w["cancels"]]
        if w["leaves"] is not None:
            events.append([w["start"] + w["leaves"], 2, "leave", i])
    return sorted(events, key=lambda e: (e[0], e[1], e[3]))


def line(c):
    """Per work: start delay, how the delay is given, takes, when a waiter leaves, heard now, at the end or
    not at all, the value or error; the cancels in half ticks after the start, `o` before its own one."""
    def one(w):
        cancels = sorted([(h, "%d" % h) for h in w["cancels"]] + ([(2 * w["delay"] + 1, "o%d" % (2 * w["delay"] + 1))] if w["own"] else []))
        return "%d %d %s %d %s %s %s%d" % (w["start"], w["delay"], w["given"], w["takes"], "-" if w["leaves"] is None else w["leaves"], w["heard"],
                                           "e" if w["fails"] else "v", w["value"]) + "".join(" " + t for _, t in cancels)
    return " ; ".join(one(w) for w in c["works"])


def show(answer, settled, ran):
    return "%s@%s ran %s" % (answer, settled, ",".join("%s" % t for t in ran) or "-")


class Boom(Exception):
    pass


async def play(loop, module, c):
    works, problems = c["works"], []

    def told(_loop, context):
        error = context.get("exception")
        if not (isinstance(error, Boom) and works[error.args[0]]["heard"] == "no"):
            problems.append(repr(error or context["message"]))
    loop.set_exception_handler(told)
    made, ran, heard, leaving = {}, [[] for _ in works], {}, {}
    booms = [Boom(w["value"]) for w in works]

    def work(i):
        w = works[i]

        def end():
            if w["fails"]:
                raise booms[i]
            return w["value"]

        async def later():
            await asyncio.sleep(w["takes"] * TICK_MS / 1000.0)
            return end()

        def fn():
            ran[i].append(math.ceil(loop.now) - w["start"])
            if w["own"]:
                made[i].cancel()
            return later() if w["takes"] else end()
        return fn

    async def ask(i):
        try:
            return "v%s" % await made[i].promise
        except module.DeferCancelledError:
            return "x"
        except Boom as error:
            return "e%d" % works[i]["value"] if error is booms[i] else "another error"
        except asyncio.CancelledError:
            return "a waiter's end"

    async def hear(i):
        heard[i] = (await ask(i), math.ceil(loop.now))

    listeners = []
    for tick, when, what, i in c["events"]:
        if what == "start" or when != 1:
            await loop.at(tick, before=when == 0)
        if what == "start":
            made[i] = module.defer(work(i), *ZEROS.get(works[i]["given"], (works[i]["delay"] * TICK_MS,)))
            if works[i]["heard"] == "now":
                listeners.append(asyncio.ensure_future(hear(i)))
            if works[i]["leaves"] is not None:
                leaving[i] = asyncio.ensure_future(ask(i))
        elif what == "cancel":
            made[i].cancel()
        else:
            leaving[i].cancel()
    await loop.at(max(w["start"] + w["delay"] + w["takes"] for w in works) + 1)
    out = []
    for i, w in enumerate(works):
        if w["heard"] == "no":
            del made[i]  # asyncio tells the loop now if an error was never asked for
            out.append(show("?", "?", ran[i]))
            continue
        last = asyncio.ensure_future(ask(i))
        await loop.settle()
        answer, at = heard.get(i, (last.result() if last.done() else "never", None))
        if not last.done() or last.result() != answer:
            answer += ", then %s" % (last.result() if last.done() else "never")
        out.append(show(answer, "?" if at is None else at - w["start"] - (w["takes"] if ran[i] else 0), ran[i]))
    return " ; ".join(out) + "".join(" ! " + p for p in problems)


def run_python(cases):
    module = python_brick(1, "defer")
    return [run(lambda loop: play(loop, module, c)) for c in cases]


def run_lunna(cases):
    call = lunna_model(1, "defer")
    defer_run, returns, fails = call("defer_run"), call("returns"), call("fails")

    def one(w):
        cancels = sorted(w["cancels"] + ([2 * w["delay"] + 1] if w["own"] else []))
        r = defer_run(2 * w["delay"], (fails if w["fails"] else returns)(w["value"]), tuple(cancels))
        end = r["outcome"]
        answer = {"value": lambda: "v%d" % end["value"], "failed": lambda: "e%d" % end["error"], "cancelled": lambda: "x"}[end["kind"]]()
        return show("?" if w["heard"] == "no" else answer, r["at"] // 2 if w["heard"] == "now" else "?", [r["at"] // 2] * r["runs"])
    return [" ; ".join(one(w) for w in c["works"]) for c in cases]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261224)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "defer_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        near = [i for i, c in enumerate(cases) if all(w["delay"] < FAR[0] for w in c["works"])]
        got = dict(zip(near, run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "defer_diff_go"), [cases[i] for i in near])))
        langs["go"] = [got.get(i) for i in range(n)]
    if shutil.which("cargo"):
        langs["rust (model)"] = rust_example("uncode-level1", "defer_diff", "".join(x + "\n" for x in lines)).splitlines()
    langs["lunna (model)"] = run_lunna(cases)
    sys.exit(1 if report(langs, lean_rows("DeferDiff", lines), lines.__getitem__, "%d events" % (sum(len(c["events"]) for c in cases)), skipped=True) else 0)


if __name__ == "__main__":
    main()
