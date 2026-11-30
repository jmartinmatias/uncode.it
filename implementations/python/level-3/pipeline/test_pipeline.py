"""
Test suite for pipeline primitive — Level 3
"""

import pytest
import asyncio
from pipeline import pipeline, PipelineError, StageOptions


class TestBasicPipeline:
    """Basic pipeline behavior."""

    @pytest.mark.asyncio
    async def test_basic_3_stage_pipeline(self):
        p = (
            pipeline()
            .stage('double', lambda n: n * 2)
            .stage('add10', lambda n: n + 10)
            .stage('stringify', lambda n: f'result:{n}')
            .build()
        )
        result = await p.run(5)
        assert result.is_ok()
        assert result.unwrap() == 'result:20'

    @pytest.mark.asyncio
    async def test_single_stage(self):
        p = pipeline().stage('noop', lambda x: x).build()
        result = await p.run(42)
        assert result.is_ok()
        assert result.unwrap() == 42

    @pytest.mark.asyncio
    async def test_async_stage(self):
        async def async_double(n):
            await asyncio.sleep(0)
            return n * 2

        p = pipeline().stage('double', async_double).build()
        result = await p.run(7)
        assert result.is_ok()
        assert result.unwrap() == 14


class TestPipelineFailure:
    """Pipeline failure handling."""

    @pytest.mark.asyncio
    async def test_stage_failure_stops_pipeline(self):
        executed = []

        def fail(_):
            raise ValueError('boom')

        p = (
            pipeline()
            .stage('s1', lambda n: executed.append('s1') or n)
            .stage('fail', fail)
            .stage('never', lambda n: executed.append('never') or n)
            .build()
        )
        result = await p.run(1)
        assert not result.is_ok()
        assert 'never' not in executed

    @pytest.mark.asyncio
    async def test_pipeline_error_contains_stage_info(self):
        (
            pipeline()
            .stage('double', lambda n: n * 2)
            .stage('fail', lambda _: (_ for _ in ()).throw(RuntimeError('fail here')))
            .build()
        )
        # Use a real raising function
        def raiser(n):
            raise RuntimeError('fail here')

        p2 = pipeline().stage('double', lambda n: n * 2).stage('fail', raiser).build()
        result = await p2.run(3)
        assert not result.is_ok()
        err = result.error
        assert isinstance(err, PipelineError)
        assert err.stage == 'fail'
        assert err.input == 6
        assert isinstance(err.error, RuntimeError)

    @pytest.mark.asyncio
    async def test_on_error_handler_called(self):
        caught = []

        def raiser(_):
            raise ValueError('oops')

        p = (
            pipeline()
            .stage('fail', raiser)
            .on_error(lambda e: caught.append(e))
            .build()
        )
        await p.run(0)
        assert len(caught) == 1
        assert caught[0].stage == 'fail'


class TestRollback:
    """Rollback behavior."""

    @pytest.mark.asyncio
    async def test_rollback_runs_in_reverse(self):
        log = []

        def raiser(_):
            raise RuntimeError('boom')

        p = (
            pipeline()
            .stage('s1', lambda n: n + 1, StageOptions(rollback=lambda i, o: log.append('rb:s1')))
            .stage('s2', lambda n: n + 1, StageOptions(rollback=lambda i, o: log.append('rb:s2')))
            .stage('s3', raiser, StageOptions(rollback=lambda i, o: log.append('rb:s3')))
            .build()
        )
        result = await p.run(0)
        assert not result.is_ok()
        # s1 and s2 completed; s3 failed so s3 rollback not run
        assert log == ['rb:s2', 'rb:s1']

    @pytest.mark.asyncio
    async def test_async_rollback(self):
        log = []

        async def async_rollback(i, o):
            await asyncio.sleep(0)
            log.append('rb:s1')

        def raiser(_):
            raise RuntimeError('boom')

        p = (
            pipeline()
            .stage('s1', lambda n: n + 1, StageOptions(rollback=async_rollback))
            .stage('fail', raiser)
            .build()
        )
        await p.run(0)
        assert log == ['rb:s1']


class TestValidation:
    """Stage validation."""

    @pytest.mark.asyncio
    async def test_validation_rejects_invalid_input(self):
        from pipeline import pipeline, StageOptions
        import importlib.util, os
        _ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
        _validator_mod = importlib.util.spec_from_file_location(
            'validator',
            os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'validator', '__init__.py')
        )
        _vm = importlib.util.module_from_spec(_validator_mod)
        _validator_mod.loader.exec_module(_vm)

        is_positive = _vm.validator(lambda x: isinstance(x, (int, float)) and x > 0, 'must be positive')

        p = (
            pipeline()
            .stage('check', lambda n: n, StageOptions(validate=is_positive))
            .build()
        )
        result = await p.run(-5)
        assert not result.is_ok()
        err = result.error
        assert isinstance(err, PipelineError)
        assert err.stage == 'check'

    @pytest.mark.asyncio
    async def test_validation_passes_valid_input(self):
        import importlib.util, os
        _ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
        spec = importlib.util.spec_from_file_location(
            'validator',
            os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'validator', '__init__.py')
        )
        _vm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_vm)

        is_positive = _vm.validator(lambda x: isinstance(x, (int, float)) and x > 0, 'must be positive')

        p = (
            pipeline()
            .stage('check', lambda n: n * 2, StageOptions(validate=is_positive))
            .build()
        )
        result = await p.run(5)
        assert result.is_ok()
        assert result.unwrap() == 10


class TestRetry:
    """Stage retry behavior."""

    @pytest.mark.asyncio
    async def test_retry_succeeds_eventually(self):
        attempts = []

        def flaky(n):
            attempts.append(1)
            if len(attempts) < 3:
                raise RuntimeError('not yet')
            return 'done'

        p = pipeline().stage('flaky', flaky, StageOptions(retry=3)).build()
        result = await p.run(0)
        assert result.is_ok()
        assert result.unwrap() == 'done'
        assert len(attempts) == 3

    @pytest.mark.asyncio
    async def test_retry_exhausted_returns_error(self):
        attempts = []

        def always_fail(n):
            attempts.append(1)
            raise RuntimeError('always')

        p = pipeline().stage('fail', always_fail, StageOptions(retry=2)).build()
        result = await p.run(0)
        assert not result.is_ok()
        assert len(attempts) == 3  # 1 initial + 2 retries


class TestRunDry:
    """runDry behavior."""

    def test_run_dry_returns_stage_names(self):
        p = (
            pipeline()
            .stage('parse', lambda x: x)
            .stage('transform', lambda x: x)
            .stage('output', lambda x: x)
            .build()
        )
        names = p.run_dry(42)
        assert names == ['parse', 'transform', 'output']

    def test_run_dry_no_side_effects(self):
        side_effect = []

        p = (
            pipeline()
            .stage('s1', lambda x: side_effect.append('ran') or x)
            .build()
        )
        p.run_dry(0)
        assert side_effect == []


class TestEvents:
    """Pipeline events."""

    @pytest.mark.asyncio
    async def test_events_fired_for_successful_pipeline(self):
        events = []

        p = (
            pipeline()
            .stage('s1', lambda n: n + 1)
            .stage('s2', lambda n: n + 1)
            .build()
        )
        p.on('stage:start', lambda d: events.append('stage:start'))
        p.on('stage:complete', lambda d: events.append('stage:complete'))
        p.on('pipeline:complete', lambda d: events.append('pipeline:complete'))

        await p.run(0)

        assert events.count('stage:start') == 2
        assert events.count('stage:complete') == 2
        assert events.count('pipeline:complete') == 1

    @pytest.mark.asyncio
    async def test_events_fired_for_failed_pipeline(self):
        events = []

        def raiser(_):
            raise RuntimeError('fail')

        p = (
            pipeline()
            .stage('s1', lambda n: n + 1)
            .stage('fail', raiser)
            .build()
        )
        p.on('stage:start', lambda d: events.append('stage:start'))
        p.on('stage:complete', lambda d: events.append('stage:complete'))
        p.on('stage:error', lambda d: events.append('stage:error'))
        p.on('pipeline:error', lambda d: events.append('pipeline:error'))

        await p.run(0)

        assert events.count('stage:start') == 2
        assert events.count('stage:complete') == 1
        assert events.count('stage:error') == 1
        assert events.count('pipeline:error') == 1


class TestImmutability:
    """Pipeline builder immutability."""

    @pytest.mark.asyncio
    async def test_stage_returns_new_builder(self):
        base = pipeline().stage('s1', lambda x: x)
        extended = base.stage('s2', lambda x: x + 100)

        base_built = base.build()
        ext_built = extended.build()

        assert base_built.run_dry(0) == ['s1']
        assert ext_built.run_dry(0) == ['s1', 's2']


class TestFixed29Nov2026:
    """Faults found while writing the pipeline's rules (BUGS rows 213-216)."""

    @pytest.mark.asyncio
    async def test_pipelines_from_one_builder_do_not_share_listeners(self):
        base = pipeline().stage('a', lambda x: x + 1)
        p1 = base.build()
        p2 = base.stage('b', lambda x: x).build()
        heard = []
        p1.on('pipeline:complete', lambda d: heard.append('p1'))
        await p2.run(1)
        assert heard == []
        await p1.run(1)
        assert heard == ['p1']

    @pytest.mark.asyncio
    async def test_retry_below_zero_counts_as_none(self):
        tries = []
        def f(x):
            tries.append(x)
            raise ValueError('no')
        result = await pipeline().stage('f', f, StageOptions(retry=-1)).build().run(1)
        assert result.is_err() and tries == [1]
        tries.clear()
        await pipeline().stage('f', f, StageOptions(retry=1.5)).build().run(1)
        assert tries == [1, 1]

    @pytest.mark.asyncio
    async def test_timeout_zero_means_none(self):
        result = await pipeline().stage('a', lambda x: x + 1, StageOptions(timeout=0)).build().run(1)
        assert result.is_ok() and result.unwrap() == 2


class TestRollbackArguments:
    """Decision 5, 30 Nov 2026 (BUGS row 218): a rollback gets the input and the error, as the spec
    says; one with a parameter named `output` also gets the stage's output;
    a third parameter of its own (a default, as closures are written) is left alone."""

    @pytest.mark.asyncio
    async def test_rollback_gets_input_and_error_and_may_take_the_output(self):
        seen = []

        def raiser(n):
            raise ValueError('boom')
        p = (
            pipeline()
            .stage('s1', lambda n: n + 1, StageOptions(rollback=lambda i, e, mark='two': seen.append((mark, i, type(e).__name__, e.stage))))
            .stage('s2', lambda n: n * 10, StageOptions(rollback=lambda i, e, output: seen.append(('three', i, e.stage, output))))
            .stage('s3', raiser)
            .build()
        )
        result = await p.run(1)
        assert result.is_err()
        assert seen == [('three', 2, 's3', 20), ('two', 1, 'PipelineError', 's3')]
