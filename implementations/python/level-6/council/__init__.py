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
    threshold: float = 0.5                   # pass threshold for this member


@dataclass
class CouncilConfig:
    name: str = 'council'
    members: List[CouncilMemberConfig] = field(default_factory=list)
    pass_threshold: float = 0.6             # aggregate score to pass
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
                    result = fn(artifact, criteria)
                    if asyncio.iscoroutine(result):
                        raise RuntimeError('Use async evaluate_fn via agent')
                    return result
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
            ))

    # -- Core API ------------------------------------------------------------

    async def evaluate(self, artifact: Any,
                       criteria: Optional[Any] = None) -> Verdict:
        """Run all council members, aggregate scores, synthesize verdict."""
        start = time.monotonic()
        self._event_bus.publish('council.evaluating', {
            'members': [m.name for m in self._config.members],
        })

        input_data = {'artifact': artifact, 'criteria': criteria}

        # Run each member agent in parallel via task engine
        evaluations: List[Evaluation] = []
        member_configs = {m.name: m for m in self._config.members}

        te_steps = []
        for m in self._config.members:
            captured_m = m
            captured_agent = self._agents[m.name]

            async def make_eval_fn(_input, _m=captured_m, _ag=captured_agent):
                result = await _ag.run(input_data)
                if _is_ok(result):
                    raw = result.value
                    if isinstance(raw, dict):
                        return Evaluation(
                            member=_m.name,
                            lens=_m.lens,
                            score=raw.get('score', 0.0),
                            passed=raw.get('passed', False),
                            feedback=raw.get('feedback', ''),
                            details=raw,
                        )
                    return Evaluation(
                        member=_m.name, lens=_m.lens,
                        score=1.0, passed=True,
                        feedback=str(raw),
                    )
                return Evaluation(
                    member=_m.name, lens=_m.lens,
                    score=0.0, passed=False,
                    feedback=str(result.error) if hasattr(result, 'error') else 'error',
                )

            te_steps.append(Step(
                name=f'eval-{captured_m.name}',
                fn=make_eval_fn,
                depends_on=[],
            ))

        # Collect step to gather results
        async def collect_fn(input_data):
            return input_data

        te_steps.append(Step(
            name='collect',
            fn=collect_fn,
            depends_on=[f'eval-{m.name}' for m in self._config.members],
        ))

        wf_name = f'council-eval-{id(artifact) % 10000}'
        self._task_engine.define(wf_name, te_steps)
        wf_result = await self._task_engine.run(wf_name, input_data)

        # Extract evaluations from individual step results
        for m in self._config.members:
            step_name = f'eval-{m.name}'
            # The task engine stores per-step results; each eval step
            # returns an Evaluation directly.
            # We need to run them manually if the workflow doesn't
            # return individual step outputs.
            pass

        # Fallback: run sequentially if we couldn't extract per-step results
        if not evaluations:
            for m in self._config.members:
                ag = self._agents[m.name]
                result = await ag.run(input_data)
                if _is_ok(result):
                    raw = result.value
                    if isinstance(raw, Evaluation):
                        evaluations.append(raw)
                    elif isinstance(raw, dict):
                        evaluations.append(Evaluation(
                            member=m.name,
                            lens=m.lens,
                            score=raw.get('score', 0.0),
                            passed=raw.get('passed', False),
                            feedback=raw.get('feedback', ''),
                            details=raw,
                        ))
                    else:
                        evaluations.append(Evaluation(
                            member=m.name, lens=m.lens,
                            score=1.0, passed=True,
                            feedback=str(raw),
                        ))
                else:
                    evaluations.append(Evaluation(
                        member=m.name, lens=m.lens,
                        score=0.0, passed=False,
                        feedback='Agent returned error',
                    ))

        # Aggregate
        total_weight = sum(m.weight for m in self._config.members) or 1.0
        weighted_score = 0.0
        eval_map = {e.member: e for e in evaluations}
        for m in self._config.members:
            ev = eval_map.get(m.name)
            if ev:
                weighted_score += ev.score * m.weight

        aggregate_score = weighted_score / total_weight

        # Check pass threshold per member
        for ev in evaluations:
            mc = member_configs.get(ev.member)
            if mc:
                ev.passed = ev.score >= mc.threshold

        # Determine overall pass
        if self._config.require_unanimous:
            passed = all(e.passed for e in evaluations)
        else:
            passed = aggregate_score >= self._config.pass_threshold

        # Synthesize feedback
        if self._config.synthesize_fn:
            feedback = self._config.synthesize_fn(evaluations)
            if asyncio.iscoroutine(feedback):
                feedback = await feedback
        else:
            lines = []
            for e in evaluations:
                status = 'PASS' if e.passed else 'FAIL'
                lines.append(f'[{status}] {e.lens}: {e.score:.2f} - {e.feedback}')
            feedback = '\n'.join(lines)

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
