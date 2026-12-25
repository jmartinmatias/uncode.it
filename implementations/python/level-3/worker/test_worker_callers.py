"""Added 25 Dec 2026: what the caller's task and callbacks may do to the worker. Each fails on the code
before."""

import asyncio
import importlib.util
import os
import sys

import pytest

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_callers_worker', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)
worker = _mod.worker


async def cancelled_inside():
    """What a task sees when something it waits for is cancelled."""
    inner = asyncio.ensure_future(asyncio.sleep(60))
    await asyncio.sleep(0)
    inner.cancel()
    await inner


@pytest.mark.parametrize('timeout_ms', [None, 5000])
async def test_a_task_that_waited_for_something_cancelled_has_failed(timeout_ms):
    tries = []

    async def work(n):
        tries.append(n)
        if n == 1:
            await cancelled_inside()
        return n

    w = worker(work, retries=1, timeout_ms=timeout_ms)
    w.start()
    first = await asyncio.wait_for(w.submit(1), 5)
    assert type(first).__name__ == 'Err' and isinstance(first.error, asyncio.CancelledError)
    assert (await asyncio.wait_for(w.submit(2), 5)).value == 2
    await asyncio.wait_for(w.stop(), 5)
    assert tries == [1, 1, 2] and w.metrics()['failed'] == 1 and w.status() == 'stopped'


async def test_a_killed_task_is_not_tried_nor_tried_again():
    tries, started = [], asyncio.Event()

    async def stubborn(n):
        tries.append(n)
        started.set()
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            raise OSError('cleaning up failed')

    w = worker(stubborn, retries=3)
    w.start()
    answer = asyncio.ensure_future(w.submit(1))
    await started.wait()
    w.kill()
    assert type(await answer).__name__ == 'Err'
    await asyncio.sleep(0.01)
    assert tries == [1]

    ran = []

    async def work(n):
        ran.append(n)

    w = worker(work)
    w.on('task:start', lambda _: w.kill())
    w.start()
    assert type(await w.submit(1)).__name__ == 'Err'
    assert ran == []


async def test_an_async_progress_callback_runs_and_its_error_is_dropped():
    told = []

    async def progress(task):
        await asyncio.sleep(0)
        told.append(task)
        raise OSError('no')

    w = worker(lambda n: n * 2, on_progress=progress)
    w.start()
    assert (await w.submit(1)).value == 2
    await asyncio.sleep(0.01)
    assert told == [1]
