"""
council -- Level 6 Primitive

5-agent evaluation engine. Each council member is an L5 Agent with
a specialized lens (correctness, style, performance, security, UX).
Reads code + criteria, produces scores, synthesizes feedback.

Composes from L5: agent (each council member)
Composes from L4: task-engine (parallel evaluation),
                  event-bus (score aggregation)
Composes from L3: pipeline (evaluate -> synthesize -> retry flow)
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
from dataclasses import dataclass, field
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

# -- L5 imports --------------------------------------------------------------

_agent_mod = _load_module('l6_coun_agent', os.path.join(_l5, 'agent', '__init__.py'))
Agent = _agent_mod.Agent
AgentConfig = _agent_mod.AgentConfig
SimpleTool = _agent_mod.SimpleTool
PlanStep = _agent_mod.PlanStep
PlannerConfig = _agent_mod.PlannerConfig
SafetyConfig = _agent_mod.SafetyConfig

# -- L4 imports --------------------------------------------------------------

_te_mod = _load_module('l6_coun_te', os.path.join(_l4, 'task-engine', '__init__.py'))
TaskEngine = _te_mod.TaskEngine
TaskEngineConfig = _te_mod.TaskEngineConfig
task_engine = _te_mod.task_engine
Step = _te_mod.Step

_eb_mod = _load_module('l6_coun_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
EventBus = _eb_mod.EventBus
EventBusOptions = _eb_mod.EventBusOptions
event_bus = _eb_mod.event_bus
_settled = _eb_mod.settled  # an async operation ends with its plain listeners told (30 Nov 2026)

_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))
_result_mod = _load_module('l6_coun_result', os.path.join(_l2, 'result', '__init__.py'))


def _is_ok(x: Any) -> bool:
    return type(x).__name__ == 'Ok'


def _is_err(x: Any) -> bool:
    return type(x).__name__ == 'Err'


# -- Council types -----------------------------------------------------------

@dataclass
class Evaluation:
    """Score from a single council member."""
    member: str
    lens: str
    score: float        # 0.0 - 1.0
    passed: bool
    feedback: str = ''
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Verdict:
    """Synthesized output from the full council."""
    passed: bool
    score: float                            # aggregate 0.0 - 1.0
    evaluations: List[Evaluation] = field(default_factory=list)
    feedback: str = ''
    duration: float = 0.0


@dataclass
class CouncilMemberConfig:
    """Configuration for one council member."""
    name: str
    lens: str                                # e.g. 'correctness', 'style'
    evaluate_fn: Callable                    # (artifact, criteria) -> Evaluation
    weight: float = 1.0                      # weight in aggregate score
    threshold: Optional[float] = None        # pass threshold for this member (None: the council's lens_threshold)


@dataclass
class CouncilConfig:
    name: str = 'council'
    members: List[CouncilMemberConfig] = field(default_factory=list)
    pass_threshold: float = 0.7             # aggregate score to pass (the spec's aggregateThreshold; 0.6 until 29 Nov 2026)
    lens_threshold: float = 0.6             # a member's pass threshold when it gives none (0.5 until 29 Nov 2026)
    require_unanimous: bool = False          # all members must pass
    synthesize_fn: Optional[Callable] = None  # custom (evals) -> feedback


# -- Default lenses ----------------------------------------------------------

def _default_evaluate(artifact: Any, criteria: Any) -> Dict[str, Any]:
    """Trivial evaluator: always passes with score 1.0."""
    return {'score': 1.0, 'passed': True, 'feedback': 'ok'}


DEFAULT_LENSES = [
    CouncilMemberConfig(name='correctness', lens='correctness',
                        evaluate_fn=_default_evaluate, weight=2.0),
    CouncilMemberConfig(name='style', lens='style',
                        evaluate_fn=_default_evaluate, weight=1.0),
    CouncilMemberConfig(name='performance', lens='performance',
                        evaluate_fn=_default_evaluate, weight=1.0),
    CouncilMemberConfig(name='security', lens='security',
                        evaluate_fn=_default_evaluate, weight=1.5),
    CouncilMemberConfig(name='ux', lens='ux',
                        evaluate_fn=_default_evaluate, weight=1.0),
]


# -- Council -----------------------------------------------------------------

# Scores are compared with this slack, so a score that is its threshold up to float rounding passes.
_EPS = 1e-9


def _held(score: Any) -> float:
    """A score held between 0 and 1; anything that is not a number, or NaN, is 0."""
    if isinstance(score, bool) or not isinstance(score, (int, float)) or score != score:
        return 0.0
    return min(1.0, max(0.0, float(score)))


class Council:
    """
    Level 6 evaluation engine: 5 specialized agents score artifacts
    against criteria and synthesize a verdict.

    Usage::

        c = Council(CouncilConfig(members=[...]))
        verdict = await c.evaluate(artifact, criteria)
    """

    def __init__(self, config: Optional[CouncilConfig] = None):
        self._config = config or CouncilConfig(members=list(DEFAULT_LENSES))
        self._event_bus = event_bus(EventBusOptions(persistent=True))
        self._task_engine = task_engine(TaskEngineConfig())

        # Create an L5 Agent per council member
        self._agents: Dict[str, Agent] = {}
        for m in self._config.members:
            eval_fn = m.evaluate_fn

            def make_tool_fn(fn=eval_fn):
                def tool_fn(input_data):
                    artifact = input_data.get('artifact') if isinstance(input_data, dict) else input_data
                    criteria = input_data.get('criteria') if isinstance(input_data, dict) else None
                    # A coroutine is awaited by the tool (until 29 Nov 2026 an async
                    # evaluate_fn was refused).
                    return fn(artifact, criteria)
                return tool_fn

            tool = SimpleTool(
                name=f'evaluate-{m.lens}',
                description=f'Evaluate artifact through {m.lens} lens',
                _fn=make_tool_fn(),
            )

            def make_planner(tool_name=tool.name):
                def planner_fn(task):
                    return [PlanStep(name='eval', tool=tool_name, input_data=task)]
                return planner_fn

            self._agents[m.name] = Agent(AgentConfig(
                name=f'council-{m.name}',
                tools=[tool],
                planner=PlannerConfig(planner_fn=make_planner()),
                # One call per member: the agent's own retries would run a failing evaluator again.
                safety=SafetyConfig(max_retries=0, max_cost=float('inf')),
            ))

    # -- Core API ------------------------------------------------------------

    @_settled
    async def evaluate(self, artifact: Any,
                       criteria: Optional[Any] = None) -> Verdict:
        """Run all council members, aggregate scores, synthesize verdict."""
        start = time.monotonic()
        self._event_bus.publish('council.evaluating', {
            'members': [m.name for m in self._config.members],
        })

        input_data = {'artifact': artifact, 'criteria': criteria}

        # Each member once, in parallel through the task engine. Until 29 Nov 2026 every member ran
        # twice: once through the engine, whose results were thrown away, then again one by one.
        # The rules proved in Lean (Level6.lean, `council_*`): a score is held between 0 and 1 (a
        # value that is not a number is 0), a member that fails scores 0, a weight of 0 counts for
        # nothing, a score that reaches its threshold passes. Until then scores were not held (1.7
        # passed and raised the aggregate above 1).
        member_configs = {m.name: m for m in self._config.members}
        results: Dict[str, Evaluation] = {}

        def make_eval_fn(m):
            async def eval_fn(_input):
                try:
                    result = await self._agents[m.name].run(input_data)
                except Exception as e:  # the agent itself failed
                    result = _result_mod.err(e)
                if _is_ok(result):
                    raw = result.value
                    if isinstance(raw, Evaluation):
                        score, feedback, details = raw.score, raw.feedback, raw.details
                    elif isinstance(raw, dict):
                        score, feedback, details = raw.get('score', 0.0), raw.get('feedback', ''), raw
                    else:
                        score, feedback, details = raw, '', {}
                    results[m.name] = Evaluation(member=m.name, lens=m.lens, score=_held(score),
                                                 passed=False, feedback=feedback, details=details)
                else:
                    error = getattr(result, 'error', 'error')
                    results[m.name] = Evaluation(member=m.name, lens=m.lens, score=0.0, passed=False,
                                                 feedback=f'Evaluation failed: {error}')
                return None
            return eval_fn

        steps = [Step(name=f'eval-{m.name}', fn=make_eval_fn(m), depends_on=[]) for m in self._config.members]
        self._task_engine.define(f'council-eval-{id(self)}', steps)
        await self._task_engine.run(f'council-eval-{id(self)}', input_data)
        evaluations: List[Evaluation] = [results[m.name] for m in self._config.members if m.name in results]

        # Aggregate
        for ev in evaluations:
            mc = member_configs[ev.member]
            threshold = self._config.lens_threshold if mc.threshold is None else mc.threshold
            ev.passed = ev.score >= threshold - _EPS
        total_weight = sum(max(m.weight, 0.0) for m in self._config.members)
        weighted = sum(ev.score * max(member_configs[ev.member].weight, 0.0) for ev in evaluations)
        aggregate_score = weighted / total_weight if total_weight > 0 else 0.0

        # Determine overall pass
        if self._config.require_unanimous:
            passed = all(e.passed for e in evaluations)
        else:
            passed = aggregate_score >= self._config.pass_threshold - _EPS

        # Synthesize feedback
        if self._config.synthesize_fn:
            feedback = self._config.synthesize_fn(evaluations)
            if asyncio.iscoroutine(feedback):
                feedback = await feedback
        else:
            # Only the failing members, as the spec says (until 29 Nov 2026 every member was listed).
            failing = [e for e in evaluations if not e.passed]
            feedback = ('Improvements needed:\n' + '\n'.join(
                f'[{e.lens}] ({e.score * 100:.0f}%): {e.feedback}' for e in failing)) if failing else 'All evaluation criteria met.'

        duration = time.monotonic() - start

        verdict = Verdict(
            passed=passed,
            score=aggregate_score,
            evaluations=evaluations,
            feedback=feedback,
            duration=duration,
        )

        self._event_bus.publish('council.verdict', {
            'passed': passed,
            'score': aggregate_score,
        })

        return verdict

    # -- Query ---------------------------------------------------------------

    @property
    def members(self) -> List[str]:
        return [m.name for m in self._config.members]

    def on(self, event: str, fn: Callable) -> Callable:
        return self._event_bus.subscribe(event, fn)


# -- Factory function --------------------------------------------------------

def council(config: Optional[CouncilConfig] = None) -> Council:
    """Create a council instance."""
    return Council(config)


__all__ = [
    'council',
    'Council',
    'CouncilConfig',
    'CouncilMemberConfig',
    'Evaluation',
    'Verdict',
    'DEFAULT_LENSES',
]
