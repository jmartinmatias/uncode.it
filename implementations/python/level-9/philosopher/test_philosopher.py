"""Tests for philosopher -- Level 9 Primitive."""

from __future__ import annotations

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
_mod = _load_module('test_l9_philosopher', os.path.join(_here, '__init__.py'))

Philosopher = _mod.Philosopher
PhilosopherConfig = _mod.PhilosopherConfig
PhilosopherStatus = _mod.PhilosopherStatus
SystemDescription = _mod.SystemDescription
SystemPrimitive = _mod.SystemPrimitive
SystemRule = _mod.SystemRule
Question = _mod.Question
QuestionKind = _mod.QuestionKind
SimulationKind = _mod.SimulationKind
SimulationResult = _mod.SimulationResult
SimulationEffect = _mod.SimulationEffect
ImpactLevel = _mod.ImpactLevel
Proposal = _mod.Proposal
ProposalStatus = _mod.ProposalStatus
philosopher_fn = _mod.philosopher


# -- Helpers -----------------------------------------------------------------

def _sample_system():
    return SystemDescription(
        name='uncode',
        levels=5,
        primitives=(
            SystemPrimitive('identity', level=0, dependencies=(), dependents=('pipe', 'map'), essential=True),
            SystemPrimitive('compose', level=0, dependencies=(), dependents=('pipe', 'map')),
            SystemPrimitive('pipe', level=1, dependencies=('identity', 'compose'), dependents=('router',)),
            SystemPrimitive('map', level=1, dependencies=('identity', 'compose'), dependents=('pipeline',)),
            SystemPrimitive('filter', level=1, dependencies=('identity',), dependents=()),
            SystemPrimitive('router', level=2, dependencies=('pipe',), dependents=()),
            SystemPrimitive('pipeline', level=2, dependencies=('map',), dependents=()),
            SystemPrimitive('orphan', level=3, dependencies=(), dependents=()),
        ),
        rules=(
            SystemRule('no-orphans', 'All primitives must have dependents', applies_to=('orphan',)),
            SystemRule('valid-deps', 'Dependencies must exist', applies_to=('ghost-prim',)),
        ),
    )


# -- Tests -------------------------------------------------------------------

class TestPhilosopherBasic:
    def test_factory_function(self):
        phil = philosopher_fn()
        assert isinstance(phil, Philosopher)

    def test_initial_status(self):
        phil = Philosopher()
        s = phil.status()
        assert isinstance(s, PhilosopherStatus)
        assert s.system_loaded is False
        assert s.questions_generated == 0

    def test_no_system_raises(self):
        phil = Philosopher()
        with pytest.raises(RuntimeError):
            phil.generate_questions()


class TestSystemLoading:
    def test_load_system(self):
        phil = Philosopher()
        sys_desc = phil.load_system(_sample_system())
        assert sys_desc.name == 'uncode'
        assert phil.status().system_loaded is True

    def test_load_emits_event(self):
        events = []
        phil = Philosopher()
        phil.on('system:loaded', lambda e: events.append(e))
        phil.load_system(_sample_system())
        assert len(events) == 1
        assert events[0]['name'] == 'uncode'

    def test_load_empty_name_raises(self):
        phil = Philosopher()
        with pytest.raises(ValueError):
            phil.load_system(SystemDescription(name=''))


class TestQuestionGeneration:
    def test_generates_questions(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        questions = phil.generate_questions()
        assert len(questions) > 0

    def test_generates_necessity_questions(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        questions = phil.generate_questions()
        necessity = [q for q in questions if q.kind == QuestionKind.NECESSITY]
        # 'orphan' and 'filter' have no dependents and are not essential
        assert len(necessity) >= 1

    def test_generates_dependency_questions(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        questions = phil.generate_questions()
        dep_qs = [q for q in questions if q.kind == QuestionKind.DEPENDENCY]
        assert len(dep_qs) > 0

    def test_generates_redundancy_questions(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        questions = phil.generate_questions()
        redundancy = [q for q in questions if q.kind == QuestionKind.REDUNDANCY]
        # pipe and map share identity+compose deps
        assert len(redundancy) > 0

    def test_generates_coherence_questions(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        questions = phil.generate_questions()
        coherence = [q for q in questions if q.kind == QuestionKind.COHERENCE]
        # 'valid-deps' rule targets 'ghost-prim' which doesn't exist
        assert len(coherence) >= 1

    def test_filter_by_kind(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        phil.generate_questions()
        dep_only = phil.questions(kind=QuestionKind.DEPENDENCY)
        all_qs = phil.questions()
        assert len(dep_only) <= len(all_qs)

    def test_question_emits_event(self):
        events = []
        phil = Philosopher()
        phil.on('question:generated', lambda e: events.append(e))
        phil.load_system(_sample_system())
        phil.generate_questions()
        assert len(events) > 0


class TestSimulations:
    def test_simulate_removal(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        result = phil.simulate_removal('identity')
        assert result.kind == SimulationKind.REMOVAL
        assert result.target == 'identity'
        assert len(result.effects) > 0

    def test_removal_not_found_raises(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        with pytest.raises(ValueError):
            phil.simulate_removal('nonexistent')

    def test_simulate_merge(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        result = phil.simulate_merge('pipe', 'map')
        assert result.kind == SimulationKind.MERGE
        assert 'pipe' in result.target
        assert 'map' in result.target

    def test_simulate_restructure(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        result = phil.simulate_restructure('pipe', 3)
        assert result.kind == SimulationKind.RESTRUCTURE
        assert result.target == 'pipe'

    def test_restructure_detects_violations(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        # Moving pipe to level 0 means its deps (identity at 0) would be at same level
        result = phil.simulate_restructure('router', 0)
        assert len(result.effects) > 0

    def test_simulation_emits_event(self):
        events = []
        phil = Philosopher()
        phil.on('simulation:completed', lambda e: events.append(e))
        phil.load_system(_sample_system())
        phil.simulate_removal('filter')
        assert len(events) == 1


class TestProposals:
    def test_create_proposal(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        sim = phil.simulate_removal('orphan')
        proposal = phil.propose('Remove orphan', sim, benefits=['Cleaner system'])
        assert proposal.title == 'Remove orphan'
        assert proposal.status == ProposalStatus.DRAFT

    def test_empty_title_raises(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        sim = phil.simulate_removal('orphan')
        with pytest.raises(ValueError):
            phil.propose('', sim)

    def test_proposal_lifecycle(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        sim = phil.simulate_removal('orphan')
        p = phil.propose('Remove orphan', sim)
        phil.analyze_proposal(p.id)
        assert p.status == ProposalStatus.ANALYZED
        phil.accept_proposal(p.id)
        assert p.status == ProposalStatus.ACCEPTED

    def test_reject_proposal(self):
        phil = Philosopher()
        phil.load_system(_sample_system())
        sim = phil.simulate_removal('orphan')
        p = phil.propose('Remove orphan', sim)
        phil.reject_proposal(p.id)
        assert p.status == ProposalStatus.REJECTED

    def test_unknown_proposal_raises(self):
        phil = Philosopher()
        with pytest.raises(KeyError):
            phil.get_proposal('no-such-id')


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        phil = Philosopher()
        unsub = phil.on('system:loaded', lambda e: events.append(1))
        phil.load_system(_sample_system())
        unsub()
        phil.load_system(_sample_system())
        assert len(events) == 1
