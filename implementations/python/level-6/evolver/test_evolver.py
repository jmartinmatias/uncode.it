"""Tests for evolver -- Level 6 Primitive."""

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
_mod = _load_module('test_l6_evolver', os.path.join(_here, '__init__.py'))

Evolver = _mod.Evolver
EvolverConfig = _mod.EvolverConfig
Experiment = _mod.Experiment
ExperimentState = _mod.ExperimentState
Strategy = _mod.Strategy
Measurement = _mod.Measurement
evolver_fn = _mod.evolver


# -- Helpers -----------------------------------------------------------------

def _strategy(name, fn=None):
    return Strategy(name=name, fn=fn or (lambda x: x))


# -- Tests -------------------------------------------------------------------

class TestEvolverBasic:
    """Evolver creation."""

    def test_factory_function(self):
        e = evolver_fn()
        assert isinstance(e, Evolver)

    def test_no_experiments_initially(self):
        e = Evolver()
        assert e.experiments() == []


class TestEvolverExperiment:
    """Running experiments."""

    @pytest.mark.asyncio
    async def test_single_strategy(self):
        e = Evolver()
        exp = await e.experiment(
            'test',
            strategies=[_strategy('only', fn=lambda x: 42)],
            score_fn=lambda out: float(out),
        )
        assert isinstance(exp, Experiment)
        assert exp.state == ExperimentState.COMPLETE.value
        assert exp.winner == 'only'
        assert len(exp.measurements) == 1
        assert exp.measurements[0].score == 42.0

    @pytest.mark.asyncio
    async def test_two_strategies_picks_better(self):
        e = Evolver()
        exp = await e.experiment(
            'compare',
            strategies=[
                _strategy('weak', fn=lambda x: 10),
                _strategy('strong', fn=lambda x: 90),
            ],
            score_fn=lambda out: float(out),
        )
        assert exp.winner == 'strong'

    @pytest.mark.asyncio
    async def test_strategy_with_error(self):
        def bad_fn(x):
            raise ValueError('boom')

        e = Evolver()
        exp = await e.experiment(
            'err-test',
            strategies=[
                _strategy('good', fn=lambda x: 1.0),
                _strategy('bad', fn=bad_fn),
            ],
            score_fn=lambda out: float(out),
        )
        assert exp.winner == 'good'
        bad_m = next(m for m in exp.measurements if m.strategy == 'bad')
        assert bad_m.error is not None
        assert bad_m.score == 0.0

    @pytest.mark.asyncio
    async def test_all_strategies_fail(self):
        def fail(x):
            raise RuntimeError('nope')

        e = Evolver()
        exp = await e.experiment(
            'all-fail',
            strategies=[
                _strategy('a', fn=fail),
                _strategy('b', fn=fail),
            ],
        )
        assert exp.winner is None

    @pytest.mark.asyncio
    async def test_async_strategy(self):
        async def async_fn(x):
            await asyncio.sleep(0)
            return 100

        e = Evolver()
        exp = await e.experiment(
            'async',
            strategies=[_strategy('fast', fn=async_fn)],
            score_fn=lambda out: float(out),
        )
        assert exp.winner == 'fast'
        assert exp.measurements[0].score == 100.0

    @pytest.mark.asyncio
    async def test_input_data_passed(self):
        def echo(x):
            return x

        e = Evolver()
        exp = await e.experiment(
            'echo',
            strategies=[_strategy('echo', fn=echo)],
            input_data='hello',
            score_fn=lambda out: 1.0 if out == 'hello' else 0.0,
        )
        assert exp.winner == 'echo'
        assert exp.measurements[0].score == 1.0


class TestEvolverScoring:
    """Scoring and comparison."""

    @pytest.mark.asyncio
    async def test_default_score_numeric(self):
        e = Evolver()
        exp = await e.experiment(
            'num',
            strategies=[_strategy('s', fn=lambda x: 0.75)],
        )
        assert exp.measurements[0].score == 0.75

    @pytest.mark.asyncio
    async def test_default_score_truthy(self):
        e = Evolver()
        exp = await e.experiment(
            'truthy',
            strategies=[_strategy('s', fn=lambda x: 'non-empty')],
        )
        assert exp.measurements[0].score == 1.0

    @pytest.mark.asyncio
    async def test_default_score_none(self):
        e = Evolver()
        exp = await e.experiment(
            'none',
            strategies=[_strategy('s', fn=lambda x: None)],
        )
        assert exp.measurements[0].score == 0.0

    @pytest.mark.asyncio
    async def test_custom_compare(self):
        def compare(measurements):
            # Pick the one with the lowest score (unusual)
            return min(measurements, key=lambda m: m.score).strategy

        e = Evolver(EvolverConfig(compare_fn=compare))
        exp = await e.experiment(
            'custom',
            strategies=[
                _strategy('high', fn=lambda x: 100),
                _strategy('low', fn=lambda x: 1),
            ],
            score_fn=lambda out: float(out),
        )
        assert exp.winner == 'low'


class TestEvolverBaseline:
    """Baseline tracking and regression detection."""

    @pytest.mark.asyncio
    async def test_baseline_set_after_experiment(self):
        e = Evolver()
        await e.experiment(
            'baseline-test',
            strategies=[_strategy('s', fn=lambda x: 0.8)],
        )
        assert e.baseline('baseline-test') == 0.8

    @pytest.mark.asyncio
    async def test_baseline_improves(self):
        e = Evolver()
        await e.experiment(
            'improve',
            strategies=[_strategy('v1', fn=lambda x: 0.5)],
        )
        await e.experiment(
            'improve',
            strategies=[_strategy('v2', fn=lambda x: 0.9)],
        )
        assert e.baseline('improve') == 0.9

    @pytest.mark.asyncio
    async def test_regression_event(self):
        events = []
        e = Evolver(EvolverConfig(regression_threshold=0.1))
        e.on('evolver.regression', lambda ev: events.append(ev.payload))

        # First run sets baseline
        await e.experiment(
            'regress',
            strategies=[_strategy('good', fn=lambda x: 0.9)],
        )
        # Second run regresses
        await e.experiment(
            'regress',
            strategies=[_strategy('bad', fn=lambda x: 0.5)],
        )
        assert len(events) == 1
        assert events[0]['drop'] > 0.1


class TestEvolverQuery:
    """Experiment querying."""

    @pytest.mark.asyncio
    async def test_list_experiments(self):
        e = Evolver()
        await e.experiment('exp1', strategies=[_strategy('s', fn=lambda x: 1)])
        await e.experiment('exp2', strategies=[_strategy('s', fn=lambda x: 1)])
        assert len(e.experiments()) == 2

    @pytest.mark.asyncio
    async def test_get_experiment(self):
        e = Evolver()
        exp = await e.experiment('find-me', strategies=[_strategy('s', fn=lambda x: 1)])
        found = e.get_experiment(exp.id)
        assert found is not None
        assert found.name == 'find-me'

    @pytest.mark.asyncio
    async def test_get_missing_experiment(self):
        e = Evolver()
        assert e.get_experiment('nonexistent') is None


class TestEvolverEvents:
    """Event emission during experiments."""

    @pytest.mark.asyncio
    async def test_start_event(self):
        events = []
        e = Evolver()
        e.on('evolver.experiment.start', lambda ev: events.append('start'))
        await e.experiment('ev', strategies=[_strategy('s', fn=lambda x: 1)])
        assert 'start' in events

    @pytest.mark.asyncio
    async def test_complete_event(self):
        events = []
        e = Evolver()
        e.on('evolver.experiment.complete', lambda ev: events.append(ev.payload))
        await e.experiment('ev', strategies=[_strategy('s', fn=lambda x: 1)])
        assert len(events) == 1
        assert 'winner' in events[0]


class TestEvolverMeasurement:
    """Measurement details."""

    @pytest.mark.asyncio
    async def test_measurement_has_duration(self):
        e = Evolver()
        exp = await e.experiment(
            'timed',
            strategies=[_strategy('s', fn=lambda x: 1)],
        )
        assert exp.measurements[0].duration >= 0.0

    @pytest.mark.asyncio
    async def test_measurement_has_metrics(self):
        e = Evolver()
        exp = await e.experiment(
            'metrics',
            strategies=[_strategy('s', fn=lambda x: 'result')],
        )
        m = exp.measurements[0]
        assert isinstance(m.metrics, dict)


# ─── Found while writing the evolver's rules (29 Nov 2026) ───

def _b(score):
    return [_mod.ABBuild(primitive='p', ok=True, score=score)]


def test_the_variant_must_beat_the_control_by_more_than_the_threshold():
    evo = Evolver(EvolverConfig())
    assert evo.record('h', _b(0.7), _b(0.8)).winner == 'tie'  # 0.1 exactly: not more
    assert evo.record('h', _b(0.5), _b(0.8)).winner == 'variant'
    assert evo.record('h', _b(0.8), _b(0.5)).regressions == ['p']


def test_apply_needs_the_last_experiment_to_be_a_win():
    evo = Evolver(EvolverConfig())
    evo.record('h', _b(0.2), _b(0.9), strategy='S')
    assert evo.apply('h') == 'S'
    evo.record('h', _b(0.5), _b(0.5), strategy='S')
    assert evo.apply('h') is None


def test_the_default_threshold_is_the_specs():
    assert EvolverConfig().regression_threshold == 0.1


def test_the_win_rate_counts_the_variant_wins():
    # found by a mutation sweep (29 Nov 2026): no test looked at win_rate
    ev = Evolver(EvolverConfig())
    build = lambda s: [_mod.ABBuild(primitive='p', ok=True, score=s)]
    ev.record('h', build(0.5), build(0.9))   # variant wins
    ev.record('h', build(0.5), build(0.5))   # tie
    ev.record('h', build(0.9), build(0.2))   # control wins
    [rec] = ev.analyze()
    assert abs(rec.win_rate - 1 / 3) < 1e-9


def test_a_setting_nothing_read_is_gone_and_no_other_takes_its_place():
    """25 Dec 2026. The settings that stood after `max_experiments` are given by name: by position each would
    have moved one place up, and `EvolverConfig('e', None, None, 100)` would have set the drop in score that counts as a regression."""
    for call in (lambda: EvolverConfig('e', None, None, 100), lambda: EvolverConfig(max_experiments=100)):
        with pytest.raises(TypeError):
            call()
    assert EvolverConfig('e', None, None, regression_threshold=0.2).regression_threshold == 0.2
