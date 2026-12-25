"""Compare scheduler with its Lean definitions, on random cases.

The rules of scheduler (proofs/lean/Uncode/Level2.lean: a one-time task runs once, at its delay; cancelled
in time it never runs and the waiter is told at once; a repeating task runs at every whole interval
strictly before the cancel; `immediate` adds one run at the start) are about `scheduleRun`, which is
`deferRun` of level 1, `repeatTimes` and `repeatTimesImmediate`. This runs those three, through Lean's
interpreter (proofs/lean/diff/SchedulerDiff.lean), beside the real scheduler in Python (the functions, and
the class `Scheduler`, which has code of its own), TypeScript and Go, and beside the models in Rust (the
functions and the machine `Repeating`) and lunna.
Compared for a one-time task: how it ended, with which value or whose error, the instant the waiter was
told, and the instants the task began. For a repeating task: the instants of all its runs.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/scheduler_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is one schedule. `once`: a delay of 0 to 5 ticks and up to three cancels, before, at and after the
instant the task is due. `every` and `atonce` (with `immediate`): an interval of 1 to 5 ticks and a cancel
at, just before or just after one of the first five runs, or anywhere; half of the time it is cancelled
again. A cancel at the instant a run is due comes first, as in the definitions. A cancel at 0 is the next
statement after the call. About one case in twelve has a delay or an interval near the longest wait of one
JavaScript timer (24.8 days), or more than twice that.
What the definitions do not know, and what the drivers do with it (it stands after the second `;`):
- A run may take time, but less than the interval. A one-time task's time is taken off the instant the
  waiter was told, as the definition's work takes none. Many cancels so come while the task runs. In
  TypeScript a plain function that takes time holds the thread, an async one does not.
- A run may cancel its own schedule. For the definitions that is a cancel one tick after the run began. It
  may work for longer than the interval before it does so, where no run can begin beside it: that is with a
  plain function, in every language.
- A run may fail, and the other runs of a repeating task must not move. The error is an ordinary one or one
  that is easily missed: `asyncio.CancelledError` or `SystemExit` in Python, a number thrown in TypeScript
  (it can be 0), a panic with a text in Go. The task is a plain function, an async one, or a plain one that
  hands back async work.
- Schedules must not disturb each other. Python plays two cases side by side on one clock where it can,
  TypeScript three, and Go nearly all.
Also looked at, though the definitions do not speak of it. What is wrong is added to the answer:
- In Python and TypeScript no timer of the brick is left when the schedules on its clock are over. Node does
  not end while one is left. In Go no goroutine is left at the very end.
- What `done()`, `isActive()` and the class's `cancel()` say at each cancel, what `get_active_tasks()` says
  when a run begins and at the end, and in Python that every failure is written to the log. Some cases of
  the class are cancelled with `cancel_all()`.
- In Python a timer that has run out can no longer be stopped, so at the instant of a run the brick itself
  must see that it was cancelled. With real threads that is a rare moment.
- In Go a dozen callers keep the only processor busy for a tick after the call: the wait counts from the call.
Left out:
- Other runs as slow as their interval or slower. The model says they are outside it, and the languages
  differ: TypeScript lets runs overlap, Python and Go skip the turns they missed.
- An interval of 0. The definition then gives no run at all. Python refuses it, TypeScript and Go count it as
  1 ms, as the spec says, and Rust counts it as 1.
- `immediate` in Python and Go, which do not have it. In TypeScript the first run is over before the
  caller holds anything to cancel, so `immediate` with a cancel at 0 (no run at all in the definition) is
  given to the models only.
- The long waits in Go, which runs on the real clock.
- The class `Scheduler` gives no result back. Its `cancel` says True or False: True is taken as "cancelled",
  and for a task that ran, the value or error is the task's own. A one-time `async def` task goes to a pool
  of threads, which no clock moved by hand can follow: here the work is done where it is handed over. The
  class gives up the id of such a task at once and does not write down its failure, so neither is asked for.
- Two tasks under one id of the class `Scheduler`. The spec says nothing about ids.
The clocks are those of scripts/diff_clock.py: moved by hand in Python and TypeScript, the real one in Go.
"""
import asyncio
import os
import random
import shutil
import sys
import threading
import types
from concurrent.futures import Future

from diff_clock import TICK_MS, HandClock
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

LONG = [17179869, 17179870, 40000000]  # ticks: a JavaScript timer holds 2^31 - 1 ms, just above the first


def some_case(rng, n):
    form, long = rng.choice(["once", "once", "every", "every", "atonce"]), rng.random() < 1 / 12
    c = {"form": form, "n": n, "value": rng.choice([0, n, n]), "kind": rng.choice([0, 0, 1, 2]), "self": 0, "held": 0}
    if form == "once":
        d, takes = rng.choice(LONG if long else [0, 0, 1, 2, 3, 5]), 0 if long else rng.choice([0, 0, 1, 2, 3])
        some = [0, d, d, d + 1, d + takes, max(0, d - 1), rng.randint(0, d), rng.randint(d, d + 4)]
        if rng.random() < 0.4:  # every cancel comes too late, many while the task runs
            some = [d + 1, rng.randint(d + 1, d + 1 + takes), d + max(1, takes), rng.randint(d + 1, d + 5)]
        c.update(d=d, takes=takes, bad=[rng.choice([0, 0, 1, 2])], self=int(rng.random() < 0.25),
                 cancels=sorted(rng.choice(some) for _ in range(rng.choice([0, 0, 1, 1, 2, 3]))))
        c.update(over=c["cancels"][0] if c["cancels"] and c["cancels"][0] <= d else d + takes,
                 end=max(c["cancels"] + [d + takes]) + 2)
        return c
    d, runs = rng.choice(LONG) if long else rng.randint(1, 5), rng.randint(0, 5)
    first = max(0, rng.choice([runs * d, runs * d, runs * d - 1, runs * d + 1, rng.randint(0, 5 * d + 2)]))
    c.update(d=d, takes=0 if long else rng.choice([0, rng.randint(0, d - 1), d - 1]), bad=[rng.choice([0, 0, 1, 2]) for _ in range(8)])
    if runs > 0 and rng.random() < 0.4:
        c["self"], first = runs + (form == "atonce"), runs * d + 1
        slow = rng.randint(d + 1, 2 * d + 1)
        c["held"] = 0 if long else rng.randint(0, d - 1) if c["kind"] else rng.choice([0, rng.randint(1, d), d + 1, slow, slow])
    again = [first + rng.randint(0, 2 * d) for _ in range(rng.choice([0, 0, 1, 2]))]
    c["cancels"] = sorted(again + ([] if c["self"] else [first]))
    c.update(stop=first, over=first + c["held"], end=max([first] + again) + c["held"] + 3 * d + 2)
    return c


def line(c):
    told = [c["stop"]] if c["form"] != "once" else sorted(c["cancels"] + [c["d"] + 1] * c["self"])
    kind = ["plain", "async", "hands back async work"][c["kind"]]
    return "%s %d%s ; %s ; %s, takes %d%s%s, cancels %s" % (
        c["form"], c["d"], " %s%d" % ("e" if c["bad"][0] else "v", c["value"]) if c["form"] == "once" else "",
        " ".join(map(str, told)), kind, c["takes"], ", run %d cancels after %d" % (c["self"], c["held"]) if c["self"] else "",
        ", bad %s" % c["bad"] if any(c["bad"]) else "", c["cancels"])


def show_runs(ran):
    return "ran %s" % (" ".join(map(str, ran)) or "-")


def show(answer, at, ran):
    return "%s told %s %s" % (answer, at, show_runs(ran))


class Boom(Exception):
    pass


class HereAndNow:
    """In place of the thread pool of the class: does the work where it is handed over."""
    def __init__(self, max_workers=None):
        pass

    def submit(self, work, *args):
        future = Future()
        try:
            future.set_result(work(*args))
        except BaseException as error:
            future.set_exception(error)
        return future


def play(module, group, owner=None):
    """Some cases side by side on one clock: on the functions, or on the class when its Scheduler is given."""
    clock, timers, logged, failed = HandClock().install(module), [], [], []
    timer = clock.threading.Timer

    class Timer(timer):
        """A timer of the brick. Once it has run out nobody can stop it, as with a real one."""
        def start(self):
            self.due = clock.now_s + max(0.0, self.interval)
            timers.append(self)
            super().start()

        def cancel(self):
            if self.due > clock.now_s:
                super().cancel()

    clock.threading.Timer = Timer
    module.logger = types.SimpleNamespace(warning=lambda text, *about: logged.append(about[-1]))

    def begin(c):
        ran, told, odd, plan, once = [], [], [], {}, c["form"] == "once"
        in_the_pool = owner is not None and once and c["kind"] == 1

        class Heard(threading.Event):
            """Who waits for a one-time task waits for this: what it is told, and when."""
            def set(self):
                super().set()
                told.append((answer(), clock.now))

        def answer():
            try:
                return "value %s" % plan["it"].result(0)
            except TimeoutError:
                return "nothing"
            except module.TaskCancelledException:
                return "cancelled"
            except (Boom, asyncio.CancelledError, SystemExit) as error:
                return "failed %s" % error.args

        def ask():
            """What the one-time task says now must be what the waiter has been told by now."""
            said = (answer(), plan["it"].done())
            if said != (told[0][0] if told else "nothing", bool(told)):
                odd.append(" and at %s it says %s, done %s" % ((clock.now,) + said))

        def cancel():
            if owner is None:
                ask() if once else None
                plan["it"].cancel() if once else plan["it"]()
                return
            if len(group) == 1 and c["n"] % 3 == 0:  # nobody else to disturb
                said = plan["it"] in owner.get_active_tasks() and not (once and ran)
                owner.cancel_all()
            else:
                said = owner.cancel(plan["it"])
            if said != (not (once and ran) and "stopped" not in plan):
                odd.append(" and at %s cancel says %s" % (clock.now, said))
            if said:
                plan["stopped"] = True
                told.append(("cancelled", clock.now))

        def work(ticks):
            if ticks:  # no time is no wait: a wait would let the others in
                clock.time.sleep(ticks * TICK_MS / 1000.0)

        def body():
            bad = c["bad"][len(ran) % len(c["bad"])]
            ran.append(clock.now)
            if owner is not None and not in_the_pool and plan["it"] not in owner.get_active_tasks():
                odd.append(" and at %s it is not active" % clock.now)
            if c["self"] == len(ran):
                work(c["held"])
                cancel()
            work(c["takes"])
            if owner is not None:
                told.append(("failed %d" % c["value"] if bad else "value %d" % c["value"], clock.now))
            if not bad:
                return c["value"]
            failed.append(c["n"])
            raise (Boom if bad == 1 else asyncio.CancelledError if c["n"] % 2 else SystemExit)(c["value"])

        async def later():
            return body()

        def result():
            if not once:
                return show_runs(ran) + "".join(odd)
            if owner is None:
                ask()
            said, at = told[0] if told else ("nothing", 0)
            return show(said, at - (c["takes"] if ran else 0), ran) + "".join(odd)

        clock.threading.Event = Heard if owner is None else threading.Event
        for t in c["cancels"]:
            if t > 0:  # set before the schedule, so at one instant the cancel comes first
                timer(t * TICK_MS / 1000.0, cancel).start()
        make = getattr(owner or module, "schedule" if once else "schedule_repeating")
        plan["it"] = make([body, later, lambda: later()][c["kind"]], c["d"] * TICK_MS,
                          *(["job %d" % c["n"]] if owner is not None and c["n"] % 2 else []))
        for _ in range(c["cancels"].count(0)):
            cancel()
        return result

    def go_on(tick):
        while True:
            try:
                return clock.run_to(tick)
            except (Boom, asyncio.CancelledError, SystemExit) as error:  # it ends the timer's thread, and only that
                left.append(" and %s left the timer" % type(error).__name__)

    left, results = [], [begin(c) for c in group]
    go_on(max(c["over"] for c in group))
    waiting = sum(not t.finished.is_set() for t in timers)
    left += [" and %d timers wait on" % waiting] if waiting else []
    go_on(max(c["end"] for c in group))
    left += [" and still has %s" % owner.get_active_tasks()] if owner is not None and owner.get_active_tasks() else []
    left += [" and %d failures, %d in the log" % (len(failed), len(logged))] if len(failed) != len(logged) else []
    return [result() + "".join(left) for result in results]


def run_python(cases, by_id=False):
    module = python_brick(2, "scheduler")
    module.ThreadPoolExecutor = HereAndNow
    owner = module.Scheduler() if by_id else None  # one for all cases
    # Two at a time: a case, and one whose runs take no time and are plain functions, as they may fall into
    # a run of the first, which on this clock is one thread. A long wait is played alone.
    mine = [i for i, c in enumerate(cases) if c["form"] != "atonce"]
    quick = [i for i in mine if not cases[i]["takes"] + cases[i]["held"] + cases[i]["kind"] and cases[i]["d"] < LONG[0]]
    others, rows = [i for i in mine if i not in quick], [None] * len(cases)
    while others or quick:
        group = [(others or quick).pop()]
        group += [quick.pop()] if quick and cases[group[0]]["d"] < LONG[0] else []
        for i, row in zip(group, play(module, [cases[i] for i in group], owner)):
            rows[i] = row
    return rows


def run_lunna(cases):
    f = lunna_model(2, "scheduler")

    def one(c):
        if c["form"] != "once":
            return show_runs(f("repeat_times" if c["form"] == "every" else "repeat_times_immediate")(c["d"], c["stop"]))
        r = f("schedule_run")(c["d"], f("fails" if c["bad"][0] else "returns")(c["value"]), tuple(sorted(c["cancels"] + [c["d"] + 1] * c["self"])))
        end = r["outcome"]
        said = {"value": lambda: "value %d" % end["value"], "failed": lambda: "failed %d" % end["error"], "cancelled": lambda: "cancelled"}[end["kind"]]()
        return show(said, r["at"], [r["at"]] * r["runs"])
    return [one(c) for c in cases]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261224)
    cases = [some_case(rng, i) for i in range(n)]
    lines = [line(c) for c in cases]

    def ask(command, folder, given):
        rows = iter(run_json(command, folder, [c for c in cases if given(c)]))
        return [next(rows) if given(c) else None for c in cases]

    langs = {"python": run_python(cases), "python (class)": run_python(cases, by_id=True)}
    if shutil.which("node"):
        langs["typescript"] = ask(["npx", "tsx", os.path.join(ROOT, "scripts", "scheduler_diff_ts.ts")], ROOT,
                                  lambda c: c["form"] != "atonce" or c["stop"] > 0)
    if shutil.which("go"):
        langs["go"] = ask(["go", "run", "."], os.path.join(ROOT, "scripts", "scheduler_diff_go"),
                          lambda c: c["form"] != "atonce" and c["d"] < LONG[0])
    if shutil.which("cargo"):
        langs["rust (model)"] = rust_example("uncode-level2", "scheduler_diff", "".join(x + "\n" for x in lines)).splitlines()
    langs["lunna (model)"] = run_lunna(cases)
    sys.exit(1 if report(langs, lean_rows("SchedulerDiff", lines), lines.__getitem__, "%d events" % (sum(1 + len(c["cancels"]) for c in cases)), skipped=True) else 0)


if __name__ == "__main__":
    main()
