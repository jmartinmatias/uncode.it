"""At the limit the work is told to stop (25 Dec 2026, the owner's decision; SPEC.md, S14 to S16).

Until then a coroutine was cancelled and everything else ran on: a plain function had no way to
know, a coroutine that a plain function handed back was left running, and a limit inside another
one kept its own work going after the outer limit had passed.
"""
import asyncio
import importlib.util
import os
import sys
import threading
import time

import pytest

_spec = importlib.util.spec_from_file_location("timeout_cancel_brick", os.path.join(os.path.dirname(os.path.abspath(__file__)), "__init__.py"))
t = sys.modules[_spec.name] = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)


class Watching:
    """Plain work that looks: it ends when it is told to stop, or by itself after `seconds`."""

    def __init__(self, seconds=5.0):
        self.seconds, self.over, self.told, self.ran = seconds, threading.Event(), None, None

    def __call__(self):
        began = time.monotonic()
        while not t.cancelled() and time.monotonic() - began < self.seconds:
            time.sleep(0.002)
        self.told, self.ran = t.cancelled(), time.monotonic() - began
        self.over.set()
        return "late" if self.told else "in time"

    def stopped(self):
        """Told to stop, and stopped long before its own end."""
        assert self.over.wait(4), "the work was not told to stop"
        return self.told and self.ran < 2


class Sleeping:
    """Async work that sleeps for 5 seconds unless it is cancelled."""

    def __init__(self):
        self.over, self.told = threading.Event(), False

    async def coroutine(self):
        try:
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            self.told = True
            raise
        finally:
            self.over.set()

    def gives(self):
        return self.coroutine()

    def stopped(self):
        return self.over.wait(2) and self.told


def limit_passes(call):
    began = time.monotonic()
    with pytest.raises(t.TimeoutError):
        call()
    assert time.monotonic() - began < 2


def test_s14_a_plain_function_can_see_that_the_limit_has_passed():
    work = Watching()
    limit_passes(lambda: t.timeout(work, 50))
    assert work.stopped()


def test_s14_also_in_the_async_form_the_decorator_and_with_a_cleanup_that_fails():
    work = Watching()
    limit_passes(lambda: asyncio.run(t.timeout_async(work, 50)))
    assert work.stopped()

    work = Watching()
    limit_passes(t.with_timeout(50)(lambda: work()))
    assert work.stopped()

    def failing():
        raise RuntimeError("the clean-up failed")

    work = Watching()
    with pytest.raises(RuntimeError):
        t.timeout_with_cleanup(work, 50, failing)
    assert work.stopped()


def test_s14_a_coroutine_that_a_plain_function_hands_back_is_cancelled():
    for call in (t.timeout, lambda op, ms: asyncio.run(t.timeout_async(op, ms))):
        for form in ("gives", "coroutine"):
            work = Sleeping()
            limit_passes(lambda: call(getattr(work, form), 50))
            assert work.stopped(), form


def test_s15_work_that_ends_in_time_is_never_told():
    for call in (t.timeout, lambda op, ms: asyncio.run(t.timeout_async(op, ms))):
        work = Watching(0.03)
        assert call(work, 2000) == "in time" and work.told is False
        seen = []

        def leaves_a_thread():  # what the work leaves behind is its own business
            stop = t._STOP.get()
            seen.append(stop)
            return "ok"

        assert call(leaves_a_thread, 2000) == "ok" and seen[0].told is False


def test_outside_a_limit_nothing_is_cancelled():
    assert t.cancelled() is False
    assert t.timeout(lambda: 1, 500) == 1 and t.cancelled() is False
    with pytest.raises(t.TimeoutError):
        t.timeout(lambda: time.sleep(0.2), 20)
    assert t.cancelled() is False  # it is said to the work, not to whoever set the limit


def test_only_the_work_whose_limit_passed_is_told():
    slow, quick = Watching(0.5), Watching()

    async def both():
        return await asyncio.gather(t.timeout_async(slow, 5000), t.timeout_async(quick, 50), return_exceptions=True)

    got = asyncio.run(both())
    assert got[0] == "in time" and isinstance(got[1], t.TimeoutError)
    assert slow.told is False and quick.stopped()


def test_s16_a_limit_inside_a_limit_passes_it_on():
    """The outer limit passes; the inner one, of 5 seconds, does not."""
    async def awaits(op):
        return await t.timeout_async(op, 5000)

    def calls(op):
        return t.timeout(op, 5000)

    def races(op):
        return t.race_with_timeout(op, ms=5000)

    outer = {
        "sync in sync": lambda op: t.timeout(lambda: calls(op), 50),
        "race in sync": lambda op: t.timeout(lambda: races(op), 50),
        "async handed back": lambda op: t.timeout(lambda: awaits(op), 50),
        "async in async": lambda op: asyncio.run(t.timeout_async(lambda: awaits(op), 50)),
        "sync in async": lambda op: asyncio.run(t.timeout_async(lambda: calls(op), 50)),
        "own loop in sync": lambda op: t.timeout(lambda: asyncio.run(awaits(op)), 50),
    }
    for name, call in outer.items():
        for work in (Watching(), Sleeping()):
            op = work if isinstance(work, Watching) else work.coroutine
            limit_passes(lambda: call(op))
            assert work.stopped(), (name, type(work).__name__)


def test_a_call_that_is_cancelled_stops_its_work():
    """asyncio.wait leaves what it waits for running when it is cancelled itself."""
    for work in (Watching(), Sleeping()):
        op = work if isinstance(work, Watching) else work.coroutine

        async def main():
            call = asyncio.ensure_future(t.timeout_async(op, 5000))
            await asyncio.sleep(0.05)
            call.cancel()
            with pytest.raises(asyncio.CancelledError):
                await call
            for _ in range(200):  # told while the loop goes on, not when it is closed
                if work.over.is_set():
                    return True
                await asyncio.sleep(0.01)
            return False

        assert asyncio.run(main()) and work.stopped()


def test_a_race_stops_those_that_lost_and_all_of_them_at_the_limit():
    works = [Watching(), Sleeping(), Sleeping()]
    ops = [works[0], works[1].coroutine, works[2].gives]
    assert t.race_with_timeout(lambda: "first", *ops, ms=4000) == "first"
    assert all(w.stopped() for w in works)
    works = [Watching(), Sleeping(), Sleeping()]
    ops = [works[0], works[1].coroutine, works[2].gives]
    limit_passes(lambda: t.race_with_timeout(*ops, ms=50))
    assert all(w.stopped() for w in works)


def test_a_thread_that_async_work_hands_its_blocking_part_to_can_look_too():
    work = Watching()

    async def main():
        with pytest.raises(t.TimeoutError):
            await t.timeout_async(hands_over, 50)
        return await asyncio.to_thread(work.over.wait, 3)

    async def hands_over():
        return await asyncio.to_thread(work)

    assert asyncio.run(main()) and work.stopped()


def test_a_long_work_with_many_limits_inside_keeps_nothing_of_them():
    left = []

    def many():
        for n in range(50):
            t.timeout(lambda: n, 1000)
        left.append(len(t._STOP.get()._also))

    t.timeout(many, 5000)
    assert left == [0]
