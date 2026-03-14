"""Tests for council -- Level 6 Primitive."""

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
_mod = _load_module('test_l6_council', os.path.join(_here, '__init__.py'))

Council = _mod.Council
CouncilConfig = _mod.CouncilConfig
CouncilMemberConfig = _mod.CouncilMemberConfig
Evaluation = _mod.Evaluation
Verdict = _mod.Verdict
DEFAULT_LENSES = _mod.DEFAULT_LENSES
council_fn = _mod.council


# -- Helpers -----------------------------------------------------------------

def _make_member(name, lens=None, score=1.0, passed=True, weight=1.0,
                 threshold=0.5):
    """Create a council member with a fixed evaluation result."""
    def evaluate_fn(artifact, criteria):
        return {'score': score, 'passed': passed, 'feedback': f'{name}: ok'}

    return CouncilMemberConfig(
        name=name,
        lens=lens or name,
        evaluate_fn=evaluate_fn,
        weight=weight,
        threshold=threshold,
    )


# -- Tests -------------------------------------------------------------------

class TestCouncilBasic:
    """Council creation and structure."""

    def test_factory_function(self):
        c = council_fn()
        assert isinstance(c, Council)

    def test_default_members(self):
        c = Council()
        assert len(c.members) == 5
        assert 'correctness' in c.members
        assert 'style' in c.members
        assert 'performance' in c.members
        assert 'security' in c.members
        assert 'ux' in c.members

    def test_custom_members(self):
        c = Council(CouncilConfig(
            members=[_make_member('alpha'), _make_member('beta')],
        ))
        assert c.members == ['alpha', 'beta']


class TestCouncilEvaluation:
    """Evaluation and scoring."""

    @pytest.mark.asyncio
    async def test_all_pass(self):
        c = Council(CouncilConfig(
            members=[
                _make_member('a', score=0.9),
                _make_member('b', score=0.8),
            ],
            pass_threshold=0.5,
        ))
        verdict = await c.evaluate('some code', 'be good')
        assert isinstance(verdict, Verdict)
        assert verdict.passed is True
        assert verdict.score > 0.5
        assert len(verdict.evaluations) == 2

    @pytest.mark.asyncio
    async def test_all_fail(self):
        c = Council(CouncilConfig(
            members=[
                _make_member('a', score=0.1),
                _make_member('b', score=0.2),
            ],
            pass_threshold=0.5,
        ))
        verdict = await c.evaluate('bad code')
        assert verdict.passed is False
        assert verdict.score < 0.5

    @pytest.mark.asyncio
    async def test_weighted_scoring(self):
        c = Council(CouncilConfig(
            members=[
                _make_member('heavy', score=1.0, weight=10.0),
                _make_member('light', score=0.0, weight=1.0),
            ],
            pass_threshold=0.5,
        ))
        verdict = await c.evaluate('code')
        # Weighted: (1.0*10 + 0.0*1) / 11 = 0.909...
        assert verdict.score > 0.8
        assert verdict.passed is True

    @pytest.mark.asyncio
    async def test_unanimous_required_all_pass(self):
        c = Council(CouncilConfig(
            members=[
                _make_member('a', score=0.9),
                _make_member('b', score=0.8),
            ],
            require_unanimous=True,
        ))
        verdict = await c.evaluate('code')
        assert verdict.passed is True

    @pytest.mark.asyncio
    async def test_unanimous_required_one_fails(self):
        c = Council(CouncilConfig(
            members=[
                _make_member('a', score=0.9),
                _make_member('b', score=0.2, threshold=0.5),
            ],
            require_unanimous=True,
        ))
        verdict = await c.evaluate('code')
        assert verdict.passed is False

    @pytest.mark.asyncio
    async def test_per_member_threshold(self):
        c = Council(CouncilConfig(
            members=[
                _make_member('strict', score=0.6, threshold=0.8),
                _make_member('lenient', score=0.6, threshold=0.3),
            ],
        ))
        verdict = await c.evaluate('code')
        evals = {e.member: e for e in verdict.evaluations}
        assert evals['strict'].passed is False
        assert evals['lenient'].passed is True


class TestCouncilFeedback:
    """Feedback synthesis."""

    @pytest.mark.asyncio
    async def test_default_feedback(self):
        c = Council(CouncilConfig(
            members=[_make_member('checker', lens='correctness', score=0.9)],
        ))
        verdict = await c.evaluate('code')
        assert 'correctness' in verdict.feedback
        assert 'PASS' in verdict.feedback

    @pytest.mark.asyncio
    async def test_custom_synthesize(self):
        def synthesize(evals):
            return f'Reviewed by {len(evals)} members'

        c = Council(CouncilConfig(
            members=[_make_member('a'), _make_member('b')],
            synthesize_fn=synthesize,
        ))
        verdict = await c.evaluate('code')
        assert verdict.feedback == 'Reviewed by 2 members'


class TestCouncilEvents:
    """Event emission."""

    @pytest.mark.asyncio
    async def test_evaluating_event(self):
        events = []
        c = Council(CouncilConfig(
            members=[_make_member('a')],
        ))
        c.on('council.evaluating', lambda e: events.append('eval'))
        await c.evaluate('code')
        assert 'eval' in events

    @pytest.mark.asyncio
    async def test_verdict_event(self):
        events = []
        c = Council(CouncilConfig(
            members=[_make_member('a')],
        ))
        c.on('council.verdict', lambda e: events.append(e.payload))
        await c.evaluate('code')
        assert len(events) == 1
        assert 'passed' in events[0]
        assert 'score' in events[0]


class TestCouncilTiming:
    """Verdict includes timing."""

    @pytest.mark.asyncio
    async def test_verdict_has_duration(self):
        c = Council(CouncilConfig(
            members=[_make_member('fast')],
        ))
        verdict = await c.evaluate('code')
        assert verdict.duration >= 0.0


class TestCouncilEvaluationDetails:
    """Evaluation detail structures."""

    @pytest.mark.asyncio
    async def test_evaluation_fields(self):
        c = Council(CouncilConfig(
            members=[_make_member('detail', lens='style', score=0.75)],
        ))
        verdict = await c.evaluate('code')
        ev = verdict.evaluations[0]
        assert isinstance(ev, Evaluation)
        assert ev.member == 'detail'
        assert ev.lens == 'style'
        assert ev.score == 0.75
