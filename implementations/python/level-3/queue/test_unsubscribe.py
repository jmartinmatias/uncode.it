"""Added 29 Nov 2026. The emitter's rule (level 2, proved in Lean on a model): unsubscribing touches
no one else, and doing it twice changes nothing more. Until this day the queue's consume gave an
unsubscribe that removed the first consumer entry holding the same function, so with one function
consuming twice, calling one unsubscribe twice removed both."""

import asyncio
import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_unsub_queue', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)


def test_one_unsubscribe_called_twice_leaves_the_other_consumer():
    async def go():
        q = _mod.Queue()
        got = []

        def f(msg):
            got.append(msg)

        unsub = q.consume(f)
        q.consume(f)
        unsub()
        unsub()
        q.push('m')
        for _ in range(50):
            if got:
                break
            await asyncio.sleep(0.01)
        return got
    assert asyncio.run(go()) == ['m']
