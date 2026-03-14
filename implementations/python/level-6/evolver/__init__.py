"""
evolver -- Level 6 Primitive

Self-improvement engine. Forks workflows, A/B tests build strategies,
measures compound effects, selects winners. The system that optimizes
the factory itself.

Composes from L5: agent (strategy exploration)
Composes from L4: task-engine (experiment orchestration),
                  data-pipeline (metrics collection),
                  bug-detector (regression detection)
Composes from L3: store (experiment state and results)
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional


# -- Module loader -----------------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_here = os.path.dirname(os.path.abspath(__file__))
_l5 = os.path.normpath(os.path.join(_here, '..', '..', 'level-5'))
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))

# -- L5 imports --------------------------------------------------------------

_agent_mod = _load_module('l6_evo_agent', os.path.join(_l5, 'agent', '__init__.py'))
Agent = _agent_mod.Agent
AgentConfig = _agent_mod.AgentConfig
SimpleTool = _agent_mod.SimpleTool
PlanStep = _agent_mod.PlanStep
PlannerConfig = _agent_mod.PlannerConfig

# -- L4 imports --------------------------------------------------------------

_te_mod = _load_module('l6_evo_te', os.path.join(_l4, 'task-engine', '__init__.py'))
TaskEngine = _te_mod.TaskEngine
TaskEngineConfig = _te_mod.TaskEngineConfig
task_engine = _te_mod.task_engine
Step = _te_mod.Step

_eb_mod = _load_module('l6_evo_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
event_bus = _eb_mod.event_bus
EventBusOptions = _eb_mod.EventBusOptions

_bd_mod = _load_module('l6_evo_bd', os.path.join(_l4, 'bug-detector', '__init__.py'))
BugDetector = _bd_mod.BugDetector
BugDetectorOptions = _bd_mod.BugDetectorOptions
bug_detector_fn = _bd_mod.bug_detector

# -- L3 imports --------------------------------------------------------------

_store_mod = _load_module('l6_evo_store', os.path.join(_l3, 'store', '__init__.py'))
Store = _store_mod.Store
store_factory = _store_mod.store

_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))
_result_mod = _load_module('l6_evo_result', os.path.join(_l2, 'result', '__init__.py'))


def _is_ok(x: Any) -> bool:
    return type(x).__name__ == 'Ok'


def _is_err(x: Any) -> bool:
    return type(x).__name__ == 'Err'


# -- Types -------------------------------------------------------------------

class ExperimentState(Enum):
    PENDING = 'pending'
    RUNNING = 'running'
    MEASURING = 'measuring'
    COMPLETE = 'complete'
    FAILED = 'failed'


@dataclass
class Strategy:
    """A candidate strategy to evaluate."""
    name: str
    fn: Callable                    # (input) -> output
    description: str = ''
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Measurement:
    """Metrics from running a strategy."""
    strategy: str
    score: float                    # higher is better
    duration: float = 0.0
    metrics: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


@dataclass
class Experiment:
    """An A/B test between strategies."""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str = ''
    strategies: List[Strategy] = field(default_factory=list)
    state: str = ExperimentState.PENDING.value
    measurements: List[Measurement] = field(default_factory=list)
    winner: Optional[str] = None
    created_at: float = field(default_factory=time.time)


@dataclass
class EvolverConfig:
    name: str = 'evolver'
    score_fn: Optional[Callable] = None    # custom (output) -> float
    compare_fn: Optional[Callable] = None  # custom (measurements) -> winner name
    max_experiments: int = 100
    regression_threshold: float = 0.05     # tolerable score drop


# -- Evolver -----------------------------------------------------------------

class Evolver:
    """
    Level 6 self-improvement engine. Runs experiments comparing
    strategies, detects regressions, selects winners.

    Usage::

        evo = Evolver(EvolverConfig())
        exp = await evo.experiment(
            'optimize-build',
            strategies=[
                Strategy(name='fast', fn=fast_build),
                Strategy(name='careful', fn=careful_build),
            ],
            input_data='some spec',
        )
        print(exp.winner)
    """

    def __init__(self, config: Optional[EvolverConfig] = None):
        self._config = config or EvolverConfig()
        self._event_bus = event_bus(EventBusOptions(persistent=True))
        self._task_engine = task_engine(TaskEngineConfig())
        self._bug_detector = None  # lazy-init when regression checks needed
        self._store = store_factory({})
        self._experiments: Dict[str, Experiment] = {}
        self._baseline: Dict[str, float] = {}  # name -> best score

    # -- Core API ------------------------------------------------------------

    async def experiment(
        self,
        name: str,
        strategies: List[Strategy],
        input_data: Any = None,
        score_fn: Optional[Callable] = None,
    ) -> Experiment:
        """
        Run an A/B experiment: execute each strategy, measure,
        compare, select winner.
        """
        exp = Experiment(name=name, strategies=strategies)
        self._experiments[exp.id] = exp
        exp.state = ExperimentState.RUNNING.value

        self._event_bus.publish('evolver.experiment.start', {
            'id': exp.id,
            'name': name,
            'strategies': [s.name for s in strategies],
        })

        scorer = score_fn or self._config.score_fn or self._default_score

        # Run each strategy and measure
        for strat in strategies:
            measurement = await self._run_strategy(strat, input_data, scorer)
            exp.measurements.append(measurement)

        # Compare and select winner
        exp.state = ExperimentState.MEASURING.value
        exp.winner = self._select_winner(exp.measurements)

        # Check for regression against baseline
        if exp.winner and name in self._baseline:
            winner_m = next(
                (m for m in exp.measurements if m.strategy == exp.winner), None
            )
            if winner_m:
                baseline_score = self._baseline[name]
                drop = baseline_score - winner_m.score
                if drop > self._config.regression_threshold:
                    self._event_bus.publish('evolver.regression', {
                        'experiment': name,
                        'baseline': baseline_score,
                        'current': winner_m.score,
                        'drop': drop,
                    })

        # Update baseline with best score
        if exp.winner:
            winner_m = next(
                (m for m in exp.measurements if m.strategy == exp.winner), None
            )
            if winner_m and winner_m.score > self._baseline.get(name, 0.0):
                self._baseline[name] = winner_m.score

        exp.state = ExperimentState.COMPLETE.value

        # Store result
        self._store[f'experiment:{exp.id}'] = {
            'name': exp.name,
            'winner': exp.winner,
            'measurements': [
                {'strategy': m.strategy, 'score': m.score, 'duration': m.duration}
                for m in exp.measurements
            ],
        }

        self._event_bus.publish('evolver.experiment.complete', {
            'id': exp.id,
            'winner': exp.winner,
        })

        return exp

    async def _run_strategy(
        self, strategy: Strategy, input_data: Any, score_fn: Callable,
    ) -> Measurement:
        """Execute a strategy and measure its output."""
        start = time.monotonic()
        try:
            output = strategy.fn(input_data)
            if asyncio.iscoroutine(output):
                output = await output

            duration = time.monotonic() - start

            score = score_fn(output)
            if asyncio.iscoroutine(score):
                score = await score

            return Measurement(
                strategy=strategy.name,
                score=float(score),
                duration=duration,
                metrics={'output': output},
            )

        except Exception as e:
            duration = time.monotonic() - start
            return Measurement(
                strategy=strategy.name,
                score=0.0,
                duration=duration,
                error=str(e),
            )

    def _select_winner(self, measurements: List[Measurement]) -> Optional[str]:
        """Select winner from measurements."""
        if self._config.compare_fn:
            return self._config.compare_fn(measurements)

        # Default: highest score wins
        valid = [m for m in measurements if m.error is None]
        if not valid:
            return None
        best = max(valid, key=lambda m: m.score)
        return best.strategy

    @staticmethod
    def _default_score(output: Any) -> float:
        """Default scoring: truthy outputs score 1.0."""
        if output is None:
            return 0.0
        if isinstance(output, (int, float)):
            return float(output)
        if isinstance(output, bool):
            return 1.0 if output else 0.0
        return 1.0 if output else 0.0

    # -- Query ---------------------------------------------------------------

    def experiments(self) -> List[Experiment]:
        return list(self._experiments.values())

    def get_experiment(self, experiment_id: str) -> Optional[Experiment]:
        return self._experiments.get(experiment_id)

    def baseline(self, name: str) -> Optional[float]:
        return self._baseline.get(name)

    def on(self, event: str, fn: Callable) -> Callable:
        return self._event_bus.subscribe(event, fn)


# -- Factory function --------------------------------------------------------

def evolver(config: Optional[EvolverConfig] = None) -> Evolver:
    """Create an evolver instance."""
    return Evolver(config)


__all__ = [
    'evolver',
    'Evolver',
    'EvolverConfig',
    'Experiment',
    'ExperimentState',
    'Strategy',
    'Measurement',
]
