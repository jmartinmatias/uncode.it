"""The limit holds for a coroutine that blocks its event loop too (25 Dec 2026, BUGS.md row 789).

A coroutine function given to `timeout` or `race_with_timeout` ran on an event loop on the caller's own
thread: a `time.sleep` in it, or a thread it had started with `asyncio.to_thread`, held the caller up.
"""
import asyncio
import contextvars
import importlib.util
import os
import subprocess
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("timeout_blocking_brick", os.path.join(_HERE, "__init__.py"))
t = sys.modules[_spec.name] = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)


async def blocks():
    time.sleep(1.5)
    return "late"


async def blocks_a_thread():
    return await asyncio.to_thread(time.sleep, 1.5)


@pytest.mark.parametrize("work", [blocks, blocks_a_thread])
def test_a_coroutine_that_blocks_is_limited(work):
    forms = {
        "timeout": lambda: t.timeout(work, 50),
        "with a cleanup": lambda: t.timeout_with_cleanup(work, 50, lambda: None),
        "race": lambda: t.race_with_timeout(work, ms=50),
        "handed back": lambda: t.timeout(lambda: work(), 50),
    }
    for name, call in forms.items():
        began = time.monotonic()
        with pytest.raises(t.TimeoutError):
            call()
        assert time.monotonic() - began < 0.7, name


def test_a_coroutine_that_blocks_can_look_too():
    over, seen = threading.Event(), []

    async def looks():
        until = time.monotonic() + 3
        while not t.cancelled() and time.monotonic() < until:
            time.sleep(0.002)
        seen.append(t.cancelled())
        over.set()

    with pytest.raises(t.TimeoutError):
        t.timeout(looks, 50)
    assert over.wait(1) and seen == [True]


def test_a_race_is_won_beside_a_coroutine_that_blocks():
    began = time.monotonic()
    assert t.race_with_timeout(blocks, lambda: time.sleep(0.05) or "quick", ms=1000) == "quick"
    assert time.monotonic() - began < 0.7


def test_the_coroutines_of_a_race_share_a_loop():
    """They may wait for each other, which asyncio allows on one loop only."""
    ready = asyncio.Event()

    async def waits():
        await ready.wait()
        return "woken"

    async def wakes():
        await asyncio.sleep(0.01)
        ready.set()
        await asyncio.sleep(5)

    assert t.race_with_timeout(waits, wakes, ms=2000) == "woken"


def test_a_coroutine_sees_the_context_of_the_caller():
    who = contextvars.ContextVar("who", default="nobody")
    who.set("ana")

    async def coroutine():
        return who.get()

    assert t.timeout(coroutine, 1000) == "ana" and t.race_with_timeout(coroutine, ms=1000) == "ana"


def test_async_work_is_refused_where_a_loop_runs():
    """As before: there it would hold up the caller's loop. `timeout_async` is for that."""
    async def quick():
        return 1

    async def main():
        for call in (lambda: t.timeout(quick, 500), lambda: t.race_with_timeout(quick, ms=500)):
            with pytest.raises(RuntimeError, match="timeout_async"):
                call()
        assert t.timeout(lambda: 1, 500) == 1  # a plain function is not
        return await t.timeout_async(quick, 500)

    assert asyncio.run(main()) == 1


def test_on_the_callers_own_thread_when_asked():
    """The way out that the SPEC names for work that is tied to the caller's thread."""
    mine = threading.get_ident()

    async def where():
        return threading.get_ident()

    assert t.timeout(where, 500) != mine
    assert asyncio.run(t.timeout_async(where, 500)) == mine


def test_what_a_coroutine_leaves_behind_is_cleaned_up_before_its_answer():
    """As on the caller's own thread: what it started and did not wait for is cancelled, and that is over."""
    for form in (lambda work: t.timeout(work, 2000), lambda work: t.race_with_timeout(work, ms=2000)):
        cleaned = []

        async def left_behind():
            try:
                await asyncio.sleep(60)
            finally:
                await asyncio.sleep(0.05)
                cleaned.append(True)

        async def work():
            work.task = asyncio.create_task(left_behind())
            await asyncio.sleep(0.01)
            return "done"

        assert form(work) == "done" and cleaned == [True]


def test_the_errors_of_a_coroutine_come_out_as_they_are():
    for error in (ValueError("own"), TimeoutError("the platform's"), SystemExit(3), asyncio.CancelledError("own")):
        async def fails():
            raise error

        for call in (lambda: t.timeout(fails, 1000), lambda: t.race_with_timeout(fails, ms=1000)):
            with pytest.raises(type(error)) as got:
                call()
            assert got.value is error


def test_ctrl_c_and_the_end_of_the_program_do_not_wait_for_it():
    program = f"""
import importlib.util, os, signal, sys, threading, time
spec = importlib.util.spec_from_file_location("brick", {os.path.join(_HERE, "__init__.py")!r})
t = sys.modules["brick"] = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
async def blocks():
    time.sleep(30)
threading.Timer(0.2, lambda: os.kill(os.getpid(), signal.SIGINT)).start()
try:
    t.timeout(blocks, 20000)
except KeyboardInterrupt:
    print("interrupted")
"""
    began = time.monotonic()
    out = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=20)
    assert out.stdout == "interrupted\n" and out.stderr == "" and time.monotonic() - began < 10
