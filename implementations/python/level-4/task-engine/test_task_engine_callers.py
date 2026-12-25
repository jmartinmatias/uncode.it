"""Added 25 Dec 2026: what the caller's steps, and the caller, may do to a run. Each fails on the code
before."""

import asyncio
import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_callers_task_engine', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)
Step, Config = _mod.Step, _mod.TaskEngineConfig


def engine(steps, **config):
    e = _mod.task_engine(Config(**config))
    e.define('w', steps)
    return e


async def test_a_plain_function_that_gives_a_coroutine_is_waited_for():
    ran = []

    async def work(x):
        ran.append(x)
        return x + 1

    async def broken(_):
        raise OSError('no')

    result = await engine([Step('a', lambda x: work(x))]).run('w', 1)
    assert result.value == 2 and ran == [1]
    result = await engine([Step('a', lambda x: broken(x))]).run('w', 1)
    assert type(result).__name__ == 'Err'
    result = await engine([Step('a', lambda x: asyncio.get_running_loop().run_in_executor(None, str, x))]).run('w', 1)
    assert result.value == '1'


async def test_a_cancelled_run_stays_cancelled():
    e, told = engine([Step('a', lambda _: asyncio.sleep(60))]), []
    e.on('workflow:failed', told.append)
    run = asyncio.ensure_future(e.run('w'))
    await asyncio.sleep(0.01)
    status = e.list_runs()[0]
    e.cancel(status.id)
    result = await asyncio.wait_for(run, 5)
    assert type(result).__name__ == 'Err' and status.status == 'cancelled' and told == []


async def test_a_paused_run_starts_no_step_and_holds_no_place():
    started, gate = [], asyncio.Event()

    async def work(x):
        started.append(len(started))
        await gate.wait()
        return x

    e = engine([Step(f's{n}', work) for n in range(3)], concurrency=1)
    e.define('other', [Step('a', lambda x: x)])
    run = asyncio.ensure_future(e.run('w', 7))
    await asyncio.sleep(0.01)
    status = e.list_runs()[0]
    e.pause(status.id)
    gate.set()
    await asyncio.sleep(0.1)
    assert started == [0]
    assert (await asyncio.wait_for(e.run('other', 1), 5)).value == 1
    e.resume(status.id)
    result = await asyncio.wait_for(run, 5)
    assert result.value == 7 and started == [0, 1, 2] and status.status == 'completed'


async def test_a_step_that_waited_for_something_cancelled_failed_and_is_tried_again():
    tries = []

    async def work(x):
        tries.append(x)
        if len(tries) == 1:
            inner = asyncio.ensure_future(asyncio.sleep(60))
            await asyncio.sleep(0)
            inner.cancel()
            await inner
        return 'done'

    result = await asyncio.wait_for(engine([Step('a', work)], retries=1).run('w', 1), 5)
    assert result.value == 'done' and tries == [1, 1]
