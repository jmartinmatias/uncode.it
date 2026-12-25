"""Compare timeout with its Lean definitions, on random cases.

The rules of timeout (proofs/lean/Uncode/Level1.lean: one outcome, the limit is a limit, the work's own
error is never renamed, a limit of zero or less does not start the work, late arrivals change nothing)
are about `timeoutStarts`, `timeoutTold`, `timeoutAt` and `settleAll` (with `settle`). This runs those definitions,
through Lean's interpreter (proofs/lean/diff/TimeoutDiff.lean), beside the real timeout in Python,
TypeScript, Go and Rust, and beside the model in lunna. Compared for every call: the answer (which
value, which error object, or the limit), the instant it came, whether the work was started, how
often the clean-up ran, and whether the work was told to stop, read when everything abandoned has ended too.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/timeout_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

A case is 1 to 4 calls, one after another or all at once (Python's synchronous forms: always one after
another), so abandoned work of one call ends while another waits. A limit is -3 to 6 ticks, now and then
25 days, 17 years or millions of years. A work never ends, ends at once, or ends near the limit, with a
value or with an error: a plain one, the platform's own timeout error, this brick's, or one that a
careless handler misses (Python: not an Exception; TypeScript: `undefined`). In Rust an error is a
number. A clean-up is absent, plain, or fails.
One case in four is a race of 1 to 3 works under one limit (`race_with_timeout`, only in Python),
compared with `settleAll`. Works that end at the same instant arrive one right after the other.

Every form of the brick plays every case: in Python `timeout`, `timeout_async`, `with_timeout` and
`timeout_with_cleanup` on plain functions, coroutine functions, coroutine functions that block their
event loop (the synchronous forms) and functions that give back a coroutine; in Go `Timeout` and `TimeoutWithContext`, whose work watches its context or does not; in
Rust `timeout` and `timeout_with`, and the two that give the work a `Cancel`. A form that answers differently is named in the row.

Not in the model, checked by the drivers against SPEC.md and shown in the row when wrong:
- How often the clean-up runs: once when the limit passed, else never. Where a clean-up fails, the call
  must end with the clean-up's error (Go, Rust: its panic); that is shown as T.
- The text of the limit's error: the caller's own message, given with every odd limit; without one, in
  Python, Go and Rust, a text that names the limit (Python: a limit above zero). Go takes no message.
- What is left behind: TypeScript's timers after the last answer; Go's goroutines and timers at the end.
- Go: `IsTimeout`, the value beside the error, and the deadline the work finds in its context. Rust:
  `is_timeout` and the limit the error carries. Python: the arguments of a decorated function.

Held to common ground:
- A tie goes to the limit. SPEC.md lets it go either way and the model counts it as late, so a work
  ends a hair after its tick (Go and Rust: the limit half a tick before).
- How work is told to stop differs: a coroutine is cancelled at the instant of the limit, a plain Python
  function asks `cancelled()` when it ends, TypeScript's work is given an AbortSignal, Go's a context,
  Rust's a `Cancel`. Go's `Timeout` and Rust's `timeout` and `timeout_with` give the work nothing to look
  at, so there it is not compared. Nor is it in a race: a loser that ends at the instant of the winner
  may be told or not.
- Python's `timeout_async`, and `with_timeout` on a coroutine function, are given no work that blocks its
  event loop (time.sleep in an async def): the caller waits on that very loop, so the call then ends when
  the work does, limit or not. In a race one coroutine at most blocks, and the others are plain functions.
- A limit of 25 days that passes is played on the clocks moved by hand only, not in Go and Rust.
The clock in Python and TypeScript is moved by hand (scripts/diff_clock.py, and `Stage` here for
threads and event loops); in Go and Rust it is the real one, and an answer counts when two playings
gave it.
"""
import asyncio
import builtins
import itertools
import math
import os
import random
import shutil
import sys
import threading
import warnings

from diff_clock import HAIR, TICK_MS, HandClock
from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

LONG = 17179870    # ticks: just above the 2^31 - 1 ms that one JavaScript timer holds
YEARS = 2 ** 32    # ticks: 17 years
LONGER = 2 ** 51   # ticks: above what Python's waits hold, and past the end of Go's durations


# -- cases ---------------------------------------------------------------------

def some_work(rng, limit, value):
    if limit < LONG:
        end = rng.choice([None, None, 0, 0, limit - 1, limit - 1, limit, limit + 1, limit + 1, rng.randint(0, 7)])
    else:
        end = rng.choice([0, 1, 3] + [None, limit + 1] * (limit == LONG))
    return ["n", 0, 0] if end is None else [rng.choice("ve"), max(end, 0), value]


def some_limit(rng):
    return rng.choice([-3, -1, 0, 0, 1, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6] * 4 + [LONG, LONG, YEARS, LONGER])


def some_case(rng):
    if rng.random() < 0.25:
        limit = some_limit(rng)
        works = [some_work(rng, limit, n) for n in range(rng.choice([1, 2, 3, 3]))]
        for w in works[1:]:
            if works[0][0] != "n" and w[0] != "n" and rng.random() < 0.5:
                w[1] = max(works[0][1] - rng.choice([0, 0, 1]), 0)  # at the same instant, or just before
        return {"race": True, "limit": limit, "works": works}
    limits = [some_limit(rng) for _ in range(rng.randint(1, 4))]
    return {"race": False, "together": rng.random() < 0.4,
            "calls": [{"limit": l, "work": some_work(rng, l, rng.randint(0, 5)), "cleanup": rng.randint(0, 2)} for l in limits]}


def word(w):
    return "n" if w[0] == "n" else "%s%d,%d" % tuple(w)


def line(c):
    if c["race"]:
        return "race %d %s" % (c["limit"], " ".join(map(word, c["works"])))
    return "calls " + " ".join("%d:%s:%d" % (x["limit"], word(x["work"]), x["cleanup"]) for x in c["calls"])


def real_clock_can(c):
    """A limit of 25 days cannot be seen to pass on a real clock."""
    return not c["race"] and all(x["limit"] < LONG or x["work"][0] != "n" and x["work"][1] < x["limit"] for x in c["calls"])


# -- Python --------------------------------------------------------------------

class Stage(HandClock):
    """The clock moved by hand for a brick that starts threads, waits on an Event and runs event loops.
    One thread runs at a time: `Thread.start` comes back when the new thread has ended or sleeps on this
    clock, and whoever waits (an Event, an idle event loop) moves the clock from one timer to the next.
    A wait that ends at the instant of a timer ends first."""

    def __init__(self):
        super().__init__()
        self._here, self._stuck, self.loud = threading.local(), [], []
        stage = self

        class Thread:
            def __init__(self, target, daemon=None):
                self.target, self.rests, self.daemon, self.wake = target, threading.Semaphore(0), daemon, lambda: None

            def start(self):
                threading.Thread(target=self._run, daemon=True).start()
                self.rests.acquire()

            def _run(self):
                stage._here.thread = self
                try:
                    self.target()
                except BaseException as err:  # what a real thread would print
                    stage.loud.append(repr(err))
                self.rests.release()

        class Event(threading.Event):
            def wait(self, timeout=None):
                if timeout is not None and timeout > threading.TIMEOUT_MAX:
                    raise OverflowError("timeout value is too large")  # as the real one does
                stage.until(self.is_set, timeout)
                return self.is_set()

        self.threading.Thread, self.threading.Event = Thread, Event
        self.asyncio = type(self.threading)(**{k: getattr(asyncio, k) for k in dir(asyncio) if not k.startswith("__")})
        self.asyncio.run = self.run

    def install(self, module):
        module.asyncio = self.asyncio
        return super().install(module)

    def run(self, coroutine):
        """asyncio.run, on a loop that lives by this clock."""
        with asyncio.Runner(loop_factory=lambda: Loop(self)) as runner:
            return runner.run(coroutine)

    def sleep(self, seconds):
        """Sleep on this clock; None: until the case is over. `wake` ends it before its time: the thread
        then runs until it rests again."""
        me, go, woken = self._here.thread, threading.Semaphore(0), []

        def go_on():
            go.release()
            me.rests.acquire()
        timer = self.threading.Timer(seconds or 0, go_on)
        if seconds is None:
            self._stuck.append(go_on)
        else:
            timer.start()

        def wake():
            woken.append(True)
            timer.cancel()
            if seconds is None:
                self._stuck.remove(go_on)
            go_on()
        me.wake = wake
        me.rests.release()
        go.acquire()
        me.wake = lambda: None
        if seconds is None and not woken:
            raise SystemExit

    def until(self, ready, seconds):
        if getattr(self._here, "thread", None):
            return self.sleep(seconds)  # a thread of its own: nothing wakes it but the clock
        end = math.inf if seconds is None else self.now_s + seconds
        while not ready() and self._due and self._due[0][0] < end:
            self._to(self._due[0][0])
        if not ready():
            if end == math.inf:
                raise RuntimeError("waits for something that will never come")
            self.now_s = end

    def over(self):
        """Let all that was abandoned end, then what never ends by itself."""
        self.run_out()
        for go_on in self._stuck:
            go_on()


asyncio.base_events.MAXIMUM_SELECT_TIMEOUT = math.inf  # asyncio looks up once a day; on this clock there is no need


class Loop(asyncio.SelectorEventLoop):
    def __init__(self, stage):
        super().__init__()
        self._stage, self._thread, real = stage, None, self._selector.select  # _thread: the one that sleeps in select

        def select(timeout=None):
            events = real(0)
            if not events and timeout != 0:
                self._thread = getattr(stage._here, "thread", None)
                stage.until(lambda: events or events.extend(real(0)) or events, timeout)
                self._thread = None
                # A timer runs when it is due before the time plus this; asyncio's own billionth of a second is
                # lost in rounding once the time is years, and the timer would never run.
                self._clock_resolution = math.ulp(stage.now_s)
            return events
        self._selector.select = select
        self.set_exception_handler(lambda _, context: stage.loud.append(context["message"]))

    def time(self):
        return self._stage.now_s

    def call_soon_threadsafe(self, *args, **kwargs):
        handle = super().call_soon_threadsafe(*args, **kwargs)
        if self._thread:  # else a coroutine runs, or blocks: that is not ended from outside
            self._thread.wake()
        return handle


class Stop(BaseException):
    """An error that `except Exception` does not catch, as SystemExit is."""


class Played:
    """One work and one clean-up, and what became of them. `plain`, `coroutine`, `blocks` and
    `gives_coroutine` are the four kinds of function a work can be."""
    VALUES = [0, None, False, "", ValueError("given back, not raised"), "five"]

    def __init__(self, stage, module, work, limit, cleanup=0, message=None):
        self.stage, self.module, self.work, self.ms, self.cleanup, self.message = stage, module, work, limit * TICK_MS, cleanup, message
        self.started = self.cleaned = self.told = self.turns = 0
        self.own = [ValueError("own"), builtins.TimeoutError("the platform's"), module.TimeoutError("the work's"), Stop()][work[2] % 4]
        self.failing = RuntimeError("the clean-up failed")
        self.begin()

    def _seconds(self):
        kind, end, _ = self.work
        return None if kind == "n" else end * TICK_MS / 1000.0 + HAIR if end else 0

    def _end(self):
        if self.work[0] == "e":
            raise self.own
        return self.VALUES[self.work[2]]

    def plain(self):
        self.started += 1
        seconds = self._seconds()
        try:
            if seconds != 0:
                self.stage.sleep(seconds)
        finally:
            self.told = self.module.cancelled()
        return self._end()

    async def coroutine(self):
        self.started += 1
        await self._run()
        return self._end()

    async def blocks(self):
        return self.plain()

    async def _given(self):
        await self._run()
        return self._end()

    async def _run(self):
        seconds = self._seconds()
        try:
            if seconds is None:
                await asyncio.get_running_loop().create_future()
            elif seconds:
                await asyncio.sleep(seconds)
            for _ in range(self.turns):
                await asyncio.sleep(0)
        except asyncio.CancelledError:
            self.told = (self.stage.now_s - self.began) * 1000 == self.ms  # not later, when its loop is closed
            raise

    def gives_coroutine(self):
        self.started += 1  # its coroutine may not begin: another work of the race can win before that
        return self._given()

    def plain_with(self, a, b=None):
        """For the decorator: its arguments must come through."""
        return self.plain() if (a, b) == (1, 2) else "the arguments are lost"

    async def coroutine_with(self, a, b=None):
        return await self.coroutine() if (a, b) == (1, 2) else "the arguments are lost"

    def options(self):
        return self.module.TimeoutOptions(on_timeout=self._clean if self.cleanup else None, message=self.message)

    def _clean(self):
        self.cleaned += 1
        if self.cleanup == 2:
            raise self.failing

    def begin(self):
        self.began, self.answer = self.stage.now_s, "no answer"

    def value(self, v):
        self._answer("v%d" % self.work[2] if self.work[0] == "v" and v is self.VALUES[self.work[2]] else "the value %r" % (v,))

    def error(self, err):
        limit = err is self.failing if self.cleanup == 2 else isinstance(err, self.module.TimeoutError) and (
            str(err) == self.message if self.message else "%dms" % self.ms in str(err) or self.ms <= 0)
        self._answer("e%d" % self.work[2] if err is self.own else "T" if limit else "the error %r" % (err,))

    def _answer(self, answer):
        self.answer = "%s@%d" % (answer, (self.stage.now_s - self.began) * 1000 // TICK_MS)


SYNC = {
    "timeout(plain)": lambda m, p, ms: m.timeout(p.plain, ms, p.options()),
    "timeout(coroutine function)": lambda m, p, ms: m.timeout(p.coroutine, ms, p.options()),
    "timeout(coroutine function that blocks)": lambda m, p, ms: m.timeout(p.blocks, ms, p.options()),
    "timeout(gives a coroutine)": lambda m, p, ms: m.timeout(p.gives_coroutine, ms, p.options()),
    "with_timeout or timeout_with_cleanup": lambda m, p, ms: m.timeout_with_cleanup(p.plain, ms, p._clean, p.message) if p.cleanup else m.with_timeout(ms, p.message)(p.plain_with)(1, b=2),
}
ASYNC = {
    "timeout_async(plain)": lambda m, p, ms: m.timeout_async(p.plain, ms, p.options()),
    "timeout_async(coroutine function)": lambda m, p, ms: m.timeout_async(p.coroutine, ms, p.options()),
    "timeout_async(gives a coroutine)": lambda m, p, ms: m.timeout_async(p.gives_coroutine, ms, p.options()),
    "with_timeout(coroutine function)": lambda m, p, ms: m.timeout_async(p.coroutine, ms, p.options()) if p.cleanup else m.with_timeout(ms, p.message)(p.coroutine_with)(1, b=2),
}


def play_calls(module, c, name):
    stage = Stage().install(module)
    played = [Played(stage, module, x["work"], x["limit"], x["cleanup"], "too slow" if x["limit"] % 2 else None) for x in c["calls"]]

    async def call(p):
        p.begin()
        try:
            p.value(await ASYNC[name](module, p, p.ms))
        except BaseException as err:
            p.error(err)

    async def calls():
        if c["together"]:
            await asyncio.gather(*map(call, played))
        else:
            for p in played:
                await call(p)

    if name in ASYNC:
        try:
            stage.run(calls())
        except Exception as err:
            stage.loud.append("; the event loop ended with %r" % (err,))
    else:
        for p in played:
            p.begin()
            try:
                p.value(SYNC[name](module, p, p.ms))
            except BaseException as err:
                p.error(err)
    stage.over()
    return " ; ".join("%s %d %d %d" % (p.answer, p.started, p.cleaned, p.told) for p in played) + "".join(stage.loud)


def play_race(module, c, turn):
    """The works' kinds change with the turn; two that end at the same instant are of one kind, so that the
    one listed first ends first. In turn 3 they are listed the other way round, and the n-th ends n turns
    of the event loop after its instant: it is still the first to end that wins. From turn 4 on, one is a
    coroutine that blocks its loop, and the others are plain."""
    stage = Stage().install(module)
    works = [Played(stage, module, w, c["limit"]) for w in c["works"]]
    kinds = [lambda p: p.plain, lambda p: p.coroutine, lambda p: p.gives_coroutine]
    ends = [w[1] for w in c["works"] if w[0] != "n"]
    mixed = len(set(ends)) == len(ends)
    if turn == 3:
        for n, p in enumerate(works):
            p.turns = n
        given = [p.coroutine for p in reversed(works)]
    elif turn > 3:
        given = [p.blocks if mixed and n == turn - 4 else p.plain for n, p in enumerate(works)]
    else:
        given = [kinds[(turn + n * mixed) % 3](p) for n, p in enumerate(works)]
    began = stage.now_s
    try:
        got = ("value", module.race_with_timeout(*given, ms=c["limit"] * TICK_MS))
    except BaseException as err:
        got = ("error", err.with_traceback(None))  # which would keep the losers, and asyncio's word on them, alive
    answers = set()
    for p in works:  # which of them, if any, ended so?
        p.began = began
        getattr(p, got[0])(got[1])
        answers.add(p.answer)
    # one that says "mine" comes before "the limit": a work's own error can be of the brick's kind
    known = sorted((a for a in answers if not a.startswith("the ")), key=lambda a: a[0] == "T")
    started = {p.started for p in works}
    stage.over()
    return "%s %s" % ((known or sorted(answers))[0], started.pop() if len(started) == 1 else "some") + "".join(stage.loud)


def one_row(rows):
    """The row all forms agree on, or the first form that says something else, by name."""
    first = next(iter(rows.values()))
    return next(("%s: %s (but %s: %s)" % (name, row, next(iter(rows)), first) for name, row in rows.items() if row != first), first)


def run_python(cases):
    warnings.filterwarnings("ignore", "coroutine .* was never awaited", RuntimeWarning)  # the same: a race won before
    module = python_brick(1, "timeout")
    return [one_row({"race, turn %d" % n: play_race(module, c, n) for n in range(4 + len(c["works"]))} if c["race"] else
                    {name: play_calls(module, c, name) for name in itertools.chain(SYNC, ASYNC)}) for c in cases]


# -- lunna ---------------------------------------------------------------------

def run_lunna(cases):
    fn = lunna_model(1, "timeout")
    starts, told, timeout_at, settle_all = fn("starts"), fn("told"), fn("timeout_at"), fn("settle_all")
    limit_passed = {"kind": "timed_out"}

    def show(o):
        return {"value": "v%s" % o.get("value"), "failed": "e%s" % o.get("error"), "timed_out": "T"}[o["kind"]]

    def answered(ms, works):
        ends = [(t, {"kind": "value", "value": x} if k == "v" else {"error": x, "kind": "failed"}) for k, t, x in works if k != "n"]
        come = sorted([(max(ms, 0), limit_passed)] + (ends if starts(ms) else []), key=lambda a: a[0])
        first = next(t for n, (t, _) in enumerate(come) if settle_all(tuple(o for _, o in come[:n + 1])) is not None)
        return "%s@%d" % (show(settle_all(tuple(o for _, o in come))["outcome"]), first)

    def call(x):
        (k, t, v), ms = x["work"], x["limit"]
        run = None if k == "n" else {"at": t, "ok": k == "v", "value": v}
        out, got = show(timeout_at(ms, run)), answered(ms, [x["work"]])
        if got.split("@")[0] != out:
            return "the two models differ: %s, %s" % (out, got)
        return "%s %d %d %d" % (got, starts(ms), x["cleanup"] != 0 and out == "T", told(ms, run))

    return ["%s %d" % (answered(c["limit"], c["works"]), starts(c["limit"])) if c["race"] else " ; ".join(map(call, c["calls"])) for c in cases]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    lines = [line(c) for c in cases]

    def only(given, run):
        rows = iter(run([i for i, c in enumerate(cases) if given(c)]))
        return [next(rows) if given(c) else None for c in cases]

    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = only(lambda c: not c["race"], lambda some: run_json(
            ["npx", "tsx", os.path.join(ROOT, "scripts", "timeout_diff_ts.ts")], ROOT, [cases[i] for i in some]))
    if shutil.which("go"):
        langs["go"] = only(real_clock_can, lambda some: run_json(
            ["go", "run", "."], os.path.join(ROOT, "scripts", "timeout_diff_go"), [cases[i] for i in some]))
    if shutil.which("cargo"):
        langs["rust"] = only(real_clock_can, lambda some: rust_example(
            "uncode-level1", "timeout_diff", "".join("%d %s\n" % (cases[i]["together"], lines[i]) for i in some)).splitlines())
    langs["lunna (model)"] = run_lunna(cases)
    sys.exit(1 if report(langs, lean_rows("TimeoutDiff", lines), lines.__getitem__, "%d events" % (sum(1 if c["race"] else len(c["calls"]) for c in cases)), skipped=True) else 0)


if __name__ == "__main__":
    main()
