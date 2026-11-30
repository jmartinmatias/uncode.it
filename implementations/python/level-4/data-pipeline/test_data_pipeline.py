"""Tests for data-pipeline — Level 4"""

import asyncio
import importlib.util
import os
import sys

import pytest

# ─── Load module ──────────────────────────────────────────────────────────────

_here = os.path.dirname(os.path.abspath(__file__))

def _load_module(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_mod = _load_module('test_l4_data_pipeline', os.path.join(_here, '__init__.py'))
data_pipeline = _mod.data_pipeline
DataPipeline = _mod.DataPipeline
DataPipelineConfig = _mod.DataPipelineConfig
StageConfig = _mod.StageConfig
SourceConfig = _mod.SourceConfig
DestConfig = _mod.DestConfig


def is_ok(x):
    return type(x).__name__ == 'Ok'

def is_err(x):
    return type(x).__name__ == 'Err'


# ─── Tests ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_simple_pipeline():
    """Process a single record through stages."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[
            StageConfig(name='double', fn=lambda x: x * 2),
            StageConfig(name='add_ten', fn=lambda x: x + 10),
        ],
    ))

    result = await dp.process_record(5)
    assert is_ok(result)
    assert result.value == 20  # (5 * 2) + 10


@pytest.mark.asyncio
async def test_batch_processing():
    """Process a batch of records."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='square', fn=lambda x: x ** 2)],
    ))

    results = await dp.process_batch([1, 2, 3, 4])
    values = [r.value for r in results if is_ok(r)]
    assert values == [1, 4, 9, 16]


@pytest.mark.asyncio
async def test_filter_stage():
    """Filtered records are skipped."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[
            StageConfig(name='even_only', fn=lambda x: x, filter_fn=lambda x: x % 2 == 0),
        ],
    ))

    r1 = await dp.process_record(2)
    assert is_ok(r1)
    assert r1.value == 2

    r2 = await dp.process_record(3)
    assert is_ok(r2)
    assert r2.value.get('skipped', False) is True


@pytest.mark.asyncio
async def test_error_policy_skip():
    """Skip error policy skips failed records."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='fail_on_zero', fn=lambda x: 10 / x)],
        error_policy='skip',
    ))

    results = await dp.process_batch([2, 0, 5])
    assert is_ok(results[0])
    assert results[0].value == 5.0
    assert is_ok(results[1])  # skipped
    assert results[1].value.get('skipped')
    assert is_ok(results[2])
    assert results[2].value == 2.0


@pytest.mark.asyncio
async def test_error_policy_stop():
    """Stop error policy halts on first error."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='fail', fn=lambda x: 10 / x)],
        error_policy='stop',
    ))

    results = await dp.process_batch([2, 0, 5])
    assert len(results) == 2  # stops after failure
    assert is_ok(results[0])
    assert is_err(results[1])


@pytest.mark.asyncio
async def test_error_policy_dead_letter():
    """Dead-letter policy captures failed records."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='fail', fn=lambda x: 10 / x)],
        error_policy='dead-letter',
    ))

    await dp.process_batch([2, 0, 5])
    dl = dp.dead_letter()
    assert len(dl) == 1
    assert dl[0]['record'] == 0


@pytest.mark.asyncio
async def test_destinations():
    """Records are loaded to destinations."""
    loaded = []
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='double', fn=lambda x: x * 2)],
        destinations={'mem': DestConfig(name='mem', load=lambda x: loaded.append(x))},
    ))

    await dp.process_batch([1, 2, 3])
    assert loaded == [2, 4, 6]


@pytest.mark.asyncio
async def test_deduplication():
    """Duplicate records are skipped when dedup is enabled."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='pass', fn=lambda x: x)],
        dedup=True,
    ))

    r1 = await dp.process_record('hello')
    assert is_ok(r1)
    assert r1.value == 'hello'

    r2 = await dp.process_record('hello')
    assert is_ok(r2)
    assert r2.value.get('skipped')


@pytest.mark.asyncio
async def test_replay_bypasses_dedup():
    """Replay processes records even if already seen."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='pass', fn=lambda x: x)],
        dedup=True,
    ))

    await dp.process_record('data')
    results = await dp.replay(['data'])
    assert is_ok(results[0])
    assert results[0].value == 'data'


@pytest.mark.asyncio
async def test_source_extraction():
    """Pipeline extracts from sources."""
    loaded = []
    dp = data_pipeline(DataPipelineConfig(
        sources={'mem': SourceConfig(name='mem', extract=lambda: [1, 2, 3])},
        stages=[StageConfig(name='double', fn=lambda x: x * 2)],
        destinations={'out': DestConfig(name='out', load=lambda x: loaded.append(x))},
    ))

    await dp.start()
    # Give the pipeline a moment to process
    await asyncio.sleep(0.1)
    await dp.stop()

    assert loaded == [2, 4, 6]


@pytest.mark.asyncio
async def test_status():
    """Status reports processing stats."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='pass', fn=lambda x: x)],
    ))

    await dp.process_batch([1, 2, 3])

    status = dp.status()
    assert status['processed'] == 3
    assert status['failed'] == 0


@pytest.mark.asyncio
async def test_event_emission():
    """Pipeline emits events."""
    events = []
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='pass', fn=lambda x: x)],
    ))
    dp.on('record:processed', lambda e: events.append('processed'))

    await dp.process_record(42)
    assert 'processed' in events


@pytest.mark.asyncio
async def test_async_stage():
    """Async stage functions work."""
    async def async_transform(x):
        await asyncio.sleep(0.001)
        return x * 3

    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='async_triple', fn=async_transform)],
    ))

    result = await dp.process_record(7)
    assert is_ok(result)
    assert result.value == 21


@pytest.mark.asyncio
async def test_context_manager():
    """Pipeline works as context manager."""
    loaded = []
    config = DataPipelineConfig(
        sources={'s': SourceConfig(name='s', extract=lambda: [10])},
        stages=[StageConfig(name='pass', fn=lambda x: x)],
        destinations={'d': DestConfig(name='d', load=lambda x: loaded.append(x))},
    )

    async with DataPipeline(config):
        await asyncio.sleep(0.1)

    assert loaded == [10]


@pytest.mark.asyncio
async def test_multi_stage_pipeline():
    """Multi-stage pipeline transforms data through all stages."""
    dp = data_pipeline(DataPipelineConfig(
        stages=[
            StageConfig(name='add_1', fn=lambda x: x + 1),
            StageConfig(name='multiply_3', fn=lambda x: x * 3),
            StageConfig(name='subtract_2', fn=lambda x: x - 2),
        ],
    ))

    result = await dp.process_record(5)
    assert is_ok(result)
    assert result.value == 16  # ((5 + 1) * 3) - 2


# ─── Found while writing the data pipeline's rules (29 Nov 2026) ───

def _dp(stages, policy='skip', load=None, sources=None, dedup=False):
    loaded = []
    dest = DestConfig(name='d', load=load or loaded.append)
    return data_pipeline(DataPipelineConfig(sources=sources or {}, stages=stages, destinations={'d': dest},
                                            error_policy=policy, dedup=dedup)), loaded


@pytest.mark.asyncio
async def test_stop_policy_ends_the_run_at_the_first_failure():
    def boom(r):
        if r == 2:
            raise ValueError('x')
        return r
    dp, loaded = _dp([StageConfig('a', boom)], 'stop', sources={'s': SourceConfig('s', lambda: [1, 2, 3, 4])})
    await dp.start()
    await asyncio.sleep(0.05)
    assert loaded == [1]
    assert dp.status()['failed'] == 1 and dp.status()['running'] is False


@pytest.mark.asyncio
async def test_a_failed_load_is_a_failure_not_a_success():
    def bad(x):
        raise IOError('disk')
    dp, _ = _dp([StageConfig('a', lambda r: r)], 'dead-letter', load=bad)
    r = await dp.process_record(1)
    assert type(r).__name__ == 'Err'
    s = dp.status()
    assert (s['processed'], s['failed'], s['dead_letter_count']) == (0, 1, 1)


@pytest.mark.asyncio
async def test_a_filter_that_raises_is_a_failure():
    dp, loaded = _dp([StageConfig('a', lambda r: r, filter_fn=lambda r: r['x'] > 0)], 'dead-letter')
    await dp.process_record({'y': 1})
    assert loaded == [] and dp.status()['failed'] == 1


@pytest.mark.asyncio
async def test_a_record_seen_in_a_replay_is_not_loaded_again():
    loaded = []
    dp = data_pipeline(DataPipelineConfig(stages=[StageConfig(name='same', fn=lambda r: r)],
                                          destinations={'out': DestConfig(name='out', load=loaded.append)}, dedup=True))
    await dp.process_batch([1, 2])
    await dp.replay([3])
    await dp.process_batch([1, 2, 3])
    assert loaded == [1, 2, 3]


@pytest.mark.asyncio
async def test_replay_takes_positions_in_the_records_given():
    """Decision 12, 30 Nov 2026: the spec's replay(from, to) is start and end, positions from 0."""
    loaded = []
    dp = data_pipeline(DataPipelineConfig(
        stages=[StageConfig(name='pass', fn=lambda x: loaded.append(x) or x)],
        dedup=True,
    ))
    records = ['a', 'b', 'c', 'd', 'e']
    await dp.process_batch(records)
    results = await dp.replay(records, 1, 3)
    assert [r.value for r in results] == ['b', 'c'] and ''.join(loaded) == 'abcdebc'
    with pytest.raises(ValueError):
        await dp.replay(records, -1, 2)
