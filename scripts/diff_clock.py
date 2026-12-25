"""Clocks for the comparison scripts whose brick waits (scripts/*_diff.py), so that hours of waiting
take no time and every wait ends exactly when it should.

The Lean models count time in whole ticks. In Python and TypeScript the brick runs on a clock the test
moves by hand (here, and scripts/diff_clock.ts); the brick's own code is not changed. In Go there is
no such clock before Go 1.25, so the brick runs on the real one, in short ticks, and a case that ran
late is played again (scripts/diff_clock_go).

One tick is TICK_MS = 125 ms, an eighth of a second, because a float holds it exactly: a brick that
divides by 1000 and subtracts two times gets the very number, and a wait that ends at the instant of
the next event ends there in every language.

Which comes first when a timer runs out at the instant of an event? `run_to(t)` and `at(t)` run every
timer due at `t` before they return, so the timer comes first, as in the Lean models. For the other
order give `before=True`: the clock stops a hair before `t`.
"""
import asyncio
import heapq
import itertools
import threading
import time
import types

TICK_MS = 125
HAIR = 1.0 / 1024  # seconds; far below a tick, and exact in a float


class HandClock:
    """For a brick built on `threading.Timer` and `time`: `clock.install(module)` gives that module a
    `threading` and a `time` of its own, which run on this clock. The thread that moves the clock runs
    the timers, one at a time, in the order they are due."""

    def __init__(self):
        self.now_s, self._due, self._ids = 0.0, [], itertools.count()
        clock = self

        class Timer:
            daemon = True

            def __init__(self, interval, function, args=None, kwargs=None):
                self.interval, self.function, self.args, self.kwargs = interval, function, args or (), kwargs or {}
                self.finished = threading.Event()

            def start(self):
                heapq.heappush(clock._due, (clock.now_s + max(0.0, self.interval), next(clock._ids), self))

            def cancel(self):
                self.finished.set()

            def is_alive(self):
                return not self.finished.is_set()

            def join(self, timeout=None):
                pass

        self.threading = types.SimpleNamespace(**{k: getattr(threading, k) for k in dir(threading) if not k.startswith("__")})
        self.threading.Timer = Timer
        self.time = types.SimpleNamespace(**{k: getattr(time, k) for k in dir(time) if not k.startswith("__")})
        self.time.time = self.time.monotonic = self.time.perf_counter = lambda: self.now_s
        self.time.sleep = lambda s: self._to(self.now_s + max(0.0, s))

    def install(self, module):
        for name in ("threading", "time"):
            if hasattr(module, name):
                setattr(module, name, getattr(self, name))
        return self

    @property
    def now(self):
        """The time in ticks: a whole number when the clock stands on a tick."""
        t = self.now_s * 1000 / TICK_MS
        return int(t) if t == int(t) else t

    def run_to(self, tick, before=False):
        self._to(tick * TICK_MS / 1000.0 - (HAIR if before else 0.0))

    def _to(self, end):
        while self._due and self._due[0][0] <= end:
            when, _, timer = heapq.heappop(self._due)
            if not timer.finished.is_set():
                self.now_s = max(self.now_s, when)
                timer.finished.set()
                timer.function(*timer.args, **timer.kwargs)
        self.now_s = max(self.now_s, end)

    def run_out(self, most=10000):
        """Run until no timer is left."""
        for _ in range(most):
            self._due = [d for d in self._due if not d[2].finished.is_set()]
            heapq.heapify(self._due)
            if not self._due:
                return
            self._to(self._due[0][0])
        raise RuntimeError("timers without end")


class HandLoop(asyncio.SelectorEventLoop):
    """For a brick built on asyncio: an event loop whose clock jumps to the next timer as soon as
    nothing else is ready. `run(main)` runs `await main(loop)` on a new one."""

    def __init__(self):
        super().__init__()
        self._now_s = 0.0
        # asyncio's own 1e-9 s is lost in the float once the clock stands beyond about 194 days: a timer
        # due now would then never run, and the loop would spin for ever.
        self._clock_resolution = HAIR
        real = self._selector.select

        def select(timeout=None):
            events = real(0)
            if events or timeout == 0:
                return events
            if timeout is None:
                raise RuntimeError("diff_clock: every task waits for something that will never come")
            self._now_s += timeout
            return []
        self._selector.select = select

    def time(self):
        return self._now_s

    @property
    def now(self):
        t = self._now_s * 1000 / TICK_MS
        return int(t) if t == int(t) else t

    async def settle(self, turns=20):
        for _ in range(turns):
            await asyncio.sleep(0)

    async def at(self, tick, before=False):
        """Wait until `tick`, then let everything due by then run."""
        left = tick * TICK_MS / 1000.0 - (HAIR if before else 0.0) - self._now_s
        if left > 0:
            await asyncio.sleep(left)
        await self.settle()


def run(main):
    loop = HandLoop()
    try:
        return loop.run_until_complete(main(loop))
    finally:
        for task in asyncio.all_tasks(loop):
            task.cancel()
        loop.run_until_complete(asyncio.sleep(0))
        loop.close()
