"""Added 25 Dec 2026: a handler in which something is cancelled. Fails on the code before."""

import asyncio
import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_callers_queue', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)


async def test_a_handler_that_waited_for_something_cancelled_has_failed():
    tried = []

    async def handle(n):
        tried.append(n)
        if n == 1:
            inner = asyncio.ensure_future(asyncio.sleep(60))
            await asyncio.sleep(0)
            inner.cancel()
            await inner

    q = _mod.queue(_mod.QueueOptions(max_retries=1, retry_delay_ms=1))
    q.consume(handle)
    q.push_batch([1, 2, 3])
    await asyncio.wait_for(q.drain(), 5)
    assert tried == [1, 1, 2, 3] and q.dead_letter() == [1]
    await asyncio.wait_for(q.drain(), 5)


def test_a_message_out_when_the_loop_ends_goes_back_to_its_place():
    q = _mod.queue()
    seen = []

    async def handle(n):
        seen.append(n)
        await asyncio.sleep(60)

    async def main():
        q.consume(handle)
        q.push_batch([1, 2])
        await asyncio.sleep(0.01)

    asyncio.run(main())
    assert seen == [1] and q.peek() == 1 and q.size() == 2
