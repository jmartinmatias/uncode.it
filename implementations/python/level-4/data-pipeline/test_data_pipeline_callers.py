"""Added 25 Dec 2026: what the caller's own functions may do to a run. Each test but the last two
fails on the code before."""

import asyncio
import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_callers_data_pipeline', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)
DestConfig, SourceConfig, StageConfig = _mod.DestConfig, _mod.SourceConfig, _mod.StageConfig


async def run(records, stages=(), runs=1, load=None, **config):
    """Runs the pipeline over the records; gives what was loaded, and the pipeline."""
    loaded, ended = [], []
    extract = records if callable(records) else lambda: list(records)
    dp = _mod.data_pipeline(_mod.DataPipelineConfig(
        sources={'s': SourceConfig('s', extract)}, stages=list(stages),
        destinations={'d': DestConfig('d', load or loaded.append)}, **config))
    dp.on('pipeline:complete', ended.append)
    for n in range(runs):
        await dp.start()
        for _ in range(500):
            if len(ended) > n:
                break
            await asyncio.sleep(0.01)
        assert len(ended) == n + 1, f'the run never ended: {dp.status()}'
    return loaded, dp


async def cancelled_inside():
    """What a stage sees when something it waits for is cancelled."""
    inner = asyncio.ensure_future(asyncio.sleep(60))
    await asyncio.sleep(0)
    inner.cancel()
    await inner


async def test_no_record_goes_in_twice_however_many_there_are():
    loaded, dp = await run(range(10_001), dedup=True, runs=2)
    assert len(loaded) == 10_001 and dp.status()['skipped'] == 10_001


async def test_dedup_size_bounds_what_is_remembered():
    loaded, _ = await run([1, 2, 3, 1, 3], dedup=True, dedup_size=2)
    assert loaded == [1, 2, 3, 1]


class Order:  # no repr of its own: Python shows its address
    def __init__(self, number):
        self.number = number


async def test_objects_without_a_repr_of_their_own_are_told_apart_by_what_they_hold():
    # Python gives a new object the address of one that is gone, so the repr of these repeats.
    numbers = iter(range(1000))

    async def orders():
        for _ in range(200):
            yield Order(next(numbers))

    seen = []
    await run(orders, dedup=True, runs=3, load=lambda order: seen.append(order.number))
    assert seen == list(range(600))
    loaded, _ = await run([Order(1), Order(1), Order(2)], dedup=True)
    assert [order.number for order in loaded] == [1, 2]


async def test_dedup_key():
    records = [{'id': 1, 'at': 10}, {'id': 1, 'at': 11}, {'at': 12}, {'id': 2, 'at': 13}]
    loaded, dp = await run(records, dedup=True, dedup_key=lambda r: r['id'], error_policy='dead-letter')
    assert [r['at'] for r in loaded] == [10, 13]
    assert [d['stage'] for d in dp.dead_letter()] == ['dedup_key']


async def test_an_async_filter_is_waited_for():
    async def odd(n):
        return n % 2 == 1

    loaded, dp = await run([1, 2, 3, 4], [StageConfig('odd', lambda n: n, filter_fn=odd)])
    assert loaded == [1, 3] and dp.status()['skipped'] == 2


async def test_a_future_is_waited_for_like_a_coroutine():
    def in_a_thread(fn):
        return lambda x: asyncio.get_running_loop().run_in_executor(None, fn, x)

    loaded, _ = await run([1, 2], [StageConfig('double', in_a_thread(lambda n: n * 2))])
    assert loaded == [2, 4]

    def refuse(_):
        raise OSError('disk full')

    _, dp = await run([1], load=in_a_thread(refuse), error_policy='dead-letter')
    assert dp.status()['processed'] == 0 and dp.status()['failed'] == 1


async def test_an_async_iterable_gives_its_records_one_by_one():
    async def rows():
        for n in range(3):
            yield n

    loaded, _ = await run(rows)
    assert loaded == [0, 1, 2]


async def test_a_stage_that_waited_for_something_cancelled_fails_that_record_only():
    async def stage(n):
        if n == 2:
            await cancelled_inside()
        return n

    loaded, dp = await run([1, 2, 3], [StageConfig('s', stage)])
    assert loaded == [1, 3] and dp.status()['failed'] == 1 and not dp.status()['running']


async def test_a_replay_beside_a_run_leaves_the_runs_deduplication_alone():
    gate, loaded = asyncio.Event(), []

    async def load(n):
        if n == 'replayed':
            gate.set()
            await asyncio.sleep(0.05)
        loaded.append(n)

    async def source():
        await gate.wait()
        for n in (1, 1, 2):
            yield n

    dp = _mod.data_pipeline(_mod.DataPipelineConfig(
        sources={'s': SourceConfig('s', source)}, destinations={'d': DestConfig('d', load)}, dedup=True))
    ended = asyncio.Event()
    dp.on('pipeline:complete', lambda _: ended.set())
    await dp.start()
    await dp.replay(['replayed'])
    await asyncio.wait_for(ended.wait(), 5)
    assert loaded == [1, 2, 'replayed']


async def test_stop_still_ends_a_stage_that_waits():
    async def stage(_):
        await asyncio.sleep(60)

    dp = _mod.data_pipeline(_mod.DataPipelineConfig(
        sources={'s': SourceConfig('s', lambda: [1])}, stages=[StageConfig('s', stage)]))
    await dp.start()
    await asyncio.sleep(0.01)
    await asyncio.wait_for(dp.stop(), 5)
    assert dp.status()['failed'] == 0 and not dp.status()['running']


async def test_a_record_that_nothing_tells_from_another_is_never_a_duplicate():
    here = [lambda: 1, lambda: 1]
    loaded, _ = await run(here, dedup=True)
    assert len(loaded) == 2
