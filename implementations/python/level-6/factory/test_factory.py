"""Tests for factory -- Level 6 Primitive."""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys

import pytest

# -- Load module under test --------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_mod = _load_module('test_l6_factory', os.path.join(_here, '__init__.py'))

Factory = _mod.Factory
FactoryConfig = _mod.FactoryConfig
FactoryStatus = _mod.FactoryStatus
BuildTarget = _mod.BuildTarget
BuildResult = _mod.BuildResult
BuildPhase = _mod.BuildPhase
factory_fn = _mod.factory


# -- Helpers -----------------------------------------------------------------

def _ok(x):
    return type(x).__name__ == 'Ok'


def _err(x):
    return type(x).__name__ == 'Err'


# -- Tests -------------------------------------------------------------------

class TestFactoryBasic:
    """Factory creation and status."""

    def test_factory_function(self):
        f = factory_fn(FactoryConfig(name='test'))
        assert isinstance(f, Factory)

    def test_initial_status(self):
        f = Factory()
        s = f.status()
        assert isinstance(s, FactoryStatus)
        assert s.phase == 'idle'
        assert s.targets_total == 0

    @pytest.mark.asyncio
    async def test_context_manager(self):
        async with Factory(FactoryConfig(name='ctx')) as f:
            assert f.status().phase == 'idle'


class TestFactoryBuild:
    """Building targets."""

    @pytest.mark.asyncio
    async def test_build_single_target(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='widget',
                spec='build a widget',
                builder_fn=lambda spec: f'built:{spec}',
            )],
        )) as f:
            results = await f.build_all()
            assert len(results) == 1
            assert results[0].success is True
            assert results[0].output == 'built:build a widget'
            assert results[0].target == 'widget'

    @pytest.mark.asyncio
    async def test_build_multiple_targets(self):
        async with Factory(FactoryConfig(
            targets=[
                BuildTarget(name='a', spec='spec-a',
                            builder_fn=lambda s: f'A:{s}'),
                BuildTarget(name='b', spec='spec-b',
                            builder_fn=lambda s: f'B:{s}'),
            ],
        )) as f:
            results = await f.build_all()
            assert len(results) == 2
            names = {r.target for r in results}
            assert names == {'a', 'b'}
            assert all(r.success for r in results)

    @pytest.mark.asyncio
    async def test_build_with_dependencies(self):
        order = []

        def build_a(spec):
            order.append('a')
            return 'result-a'

        def build_b(spec):
            order.append('b')
            return 'result-b'

        async with Factory(FactoryConfig(
            targets=[
                BuildTarget(name='a', spec='a', builder_fn=build_a),
                BuildTarget(name='b', spec='b', builder_fn=build_b,
                            depends_on=['a']),
            ],
        )) as f:
            results = await f.build_all()
            assert all(r.success for r in results)
            # 'a' must complete before 'b'
            assert order.index('a') < order.index('b')

    @pytest.mark.asyncio
    async def test_build_one(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='single', spec='go',
                builder_fn=lambda s: 'done',
            )],
        )) as f:
            result = await f.build_one('single')
            assert result.success is True
            assert result.output == 'done'

    @pytest.mark.asyncio
    async def test_build_one_unknown(self):
        async with Factory() as f:
            result = await f.build_one('nope')
            assert result.success is False
            assert 'not found' in result.error.lower()

    @pytest.mark.asyncio
    async def test_async_builder(self):
        async def slow_builder(spec):
            await asyncio.sleep(0)
            return f'async:{spec}'

        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='async-t', spec='go',
                builder_fn=slow_builder,
            )],
        )) as f:
            results = await f.build_all()
            assert results[0].success is True
            assert results[0].output == 'async:go'


class TestFactoryValidation:
    """Builder validation and retry."""

    @pytest.mark.asyncio
    async def test_validator_pass(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='valid', spec='x',
                builder_fn=lambda s: 42,
                validator_fn=lambda out: out > 0,
            )],
        )) as f:
            results = await f.build_all()
            assert results[0].success is True

    @pytest.mark.asyncio
    async def test_validator_fail_all_retries(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='bad', spec='x',
                builder_fn=lambda s: -1,
                validator_fn=lambda out: out > 0,
            )],
            max_retries=2,
        )) as f:
            results = await f.build_all()
            assert results[0].success is False
            # Changed 29 Nov 2026: max_retries counts the tries after the first, as its name says
            # (and as the agent's does): 2 retries are 3 tries. It was 2 tries.
            assert results[0].attempts == 3

    @pytest.mark.asyncio
    async def test_retry_on_exception(self):
        call_count = 0

        def flaky(spec):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError('not yet')
            return 'ok'

        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='flaky', spec='go',
                builder_fn=flaky,
            )],
            max_retries=3,
        )) as f:
            results = await f.build_all()
            assert results[0].success is True
            assert results[0].attempts == 3


class TestFactoryLocking:
    """Target locking after successful builds."""

    @pytest.mark.asyncio
    async def test_locked_after_success(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='lockable', spec='x',
                builder_fn=lambda s: 'done',
            )],
        )) as f:
            await f.build_all()
            assert f.is_locked('lockable')

    @pytest.mark.asyncio
    async def test_not_locked_after_failure(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='broken', spec='x',
                builder_fn=lambda s: (_ for _ in ()).throw(ValueError('boom')),
            )],
            max_retries=1,
        )) as f:
            await f.build_all()
            assert not f.is_locked('broken')


class TestFactoryEvents:
    """Event emission during builds."""

    @pytest.mark.asyncio
    async def test_build_events(self):
        events = []

        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='evented', spec='go',
                builder_fn=lambda s: 'done',
            )],
        )) as f:
            f.on('target.building', lambda e: events.append('building'))
            f.on('target.locked', lambda e: events.append('locked'))
            await f.build_all()

        assert 'building' in events
        assert 'locked' in events

    @pytest.mark.asyncio
    async def test_failure_events(self):
        events = []

        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='fail', spec='x',
                builder_fn=lambda s: (_ for _ in ()).throw(ValueError('boom')),
            )],
            max_retries=1,
        )) as f:
            f.on('target.failed', lambda e: events.append('failed'))
            await f.build_all()

        assert 'failed' in events


class TestFactoryHooks:
    """Build hooks."""

    @pytest.mark.asyncio
    async def test_on_build_hook(self):
        hook_calls = []

        def on_build(target, result):
            hook_calls.append((target.name, result.success))

        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='hooked', spec='x',
                builder_fn=lambda s: 'done',
            )],
            on_build=on_build,
        )) as f:
            await f.build_all()

        assert len(hook_calls) == 1
        assert hook_calls[0] == ('hooked', True)

    @pytest.mark.asyncio
    async def test_on_complete_hook(self):
        completions = []

        def on_complete(results):
            completions.append(len(results))

        async with Factory(FactoryConfig(
            targets=[
                BuildTarget(name='a', spec='x', builder_fn=lambda s: 'a'),
                BuildTarget(name='b', spec='x', builder_fn=lambda s: 'b'),
            ],
            on_complete=on_complete,
        )) as f:
            await f.build_all()

        assert completions == [2]


class TestFactoryStatus:
    """Status tracking."""

    @pytest.mark.asyncio
    async def test_status_after_build(self):
        async with Factory(FactoryConfig(
            targets=[
                BuildTarget(name='ok', spec='x', builder_fn=lambda s: 'y'),
            ],
        )) as f:
            await f.build_all()
            s = f.status()
            assert s.targets_total == 1
            assert s.targets_complete == 1
            assert s.targets_failed == 0

    @pytest.mark.asyncio
    async def test_result_query(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='q', spec='x', builder_fn=lambda s: 'val',
            )],
        )) as f:
            await f.build_all()
            r = f.result('q')
            assert r is not None
            assert r.output == 'val'
            assert f.result('nope') is None

    @pytest.mark.asyncio
    async def test_build_result_has_duration(self):
        async with Factory(FactoryConfig(
            targets=[BuildTarget(
                name='timed', spec='x', builder_fn=lambda s: 'v',
            )],
        )) as f:
            results = await f.build_all()
            assert results[0].duration >= 0.0


# ─── Found while writing the factory's rules (29 Nov 2026) ───

@pytest.mark.asyncio
async def test_a_locked_target_is_not_built_again():
    calls = []
    t = BuildTarget(name='w', spec='s', builder_fn=lambda s: calls.append(1) or 'code')
    async with Factory(FactoryConfig(targets=[t])) as f:
        await f.build_one('w')
        await f.build_one('w')
        await f.build_all()
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_what_depends_on_a_failed_target_is_not_built():
    built = []

    def bad(s):
        raise RuntimeError('no')
    targets = [BuildTarget(name='base', spec='s', builder_fn=bad),
               BuildTarget(name='top', spec='s', builder_fn=lambda s: built.append(1) or 'x', depends_on=['base'])]
    async with Factory(FactoryConfig(targets=targets, max_retries=1)) as f:
        await f.build_all()
    assert built == []


@pytest.mark.asyncio
async def test_no_retries_is_one_try():
    calls = []
    t = BuildTarget(name='w', spec='s', builder_fn=lambda s: calls.append(1) or 'code')
    async with Factory(FactoryConfig(targets=[t], max_retries=0)) as f:
        r = await f.build_one('w')
    assert r.success and len(calls) == 1


@pytest.mark.asyncio
async def test_a_score_below_the_lock_threshold_is_retried():
    scores = iter([0.5, 0.9])
    t = BuildTarget(name='w', spec='s', builder_fn=lambda s: 'code', validator_fn=lambda out: next(scores))
    async with Factory(FactoryConfig(targets=[t], max_retries=1, lock_threshold=0.8)) as f:
        r = await f.build_one('w')
    assert r.success and r.attempts == 2 and r.score == 0.9


def test_a_setting_nothing_read_is_gone_and_no_other_takes_its_place():
    """25 Dec 2026. The settings that stood after `max_parallel` are given by name: by position each would
    have moved one place up, and `FactoryConfig('f', [], 3, 0.8, 4)` would have set the config of the agent."""
    for call in (lambda: FactoryConfig('f', [], 3, 0.8, 4), lambda: FactoryConfig(max_parallel=4)):
        with pytest.raises(TypeError):
            call()
    assert FactoryConfig('f', [], 2).max_retries == 2
