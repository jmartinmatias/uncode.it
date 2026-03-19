"""Tests for discoverer -- Level 8 Primitive."""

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
_mod = _load_module('test_l8_discoverer', os.path.join(_here, '__init__.py'))

Discoverer = _mod.Discoverer
DiscovererConfig = _mod.DiscovererConfig
DiscovererStatus = _mod.DiscovererStatus
RegistryPrimitive = _mod.RegistryPrimitive
Gap = _mod.Gap
GapKind = _mod.GapKind
Proposal = _mod.Proposal
ProposalStatus = _mod.ProposalStatus
CouncilVerdict = _mod.CouncilVerdict
discoverer_fn = _mod.discoverer


# -- Helpers -----------------------------------------------------------------

def _prim(name, level=0, lang='python', composes_from=(), tags=(), score=4.0):
    return RegistryPrimitive(
        name=name, level=level, lang=lang,
        composes_from=tuple(composes_from), tags=tuple(tags), score=score,
    )


def _sample_registry():
    return [
        _prim('identity', level=0, lang='python'),
        _prim('identity', level=0, lang='typescript'),
        _prim('pipe', level=1, lang='python', composes_from=('identity',)),
        _prim('compose', level=1, lang='python'),
        _prim('store', level=3, lang='python', composes_from=('identity',)),
    ]


def _approving_evaluator(proposal):
    return CouncilVerdict(approved=True, score=4.5, feedback='Looks good')


def _rejecting_evaluator(proposal):
    return CouncilVerdict(approved=False, score=2.0, feedback='Not needed')


# -- Tests -------------------------------------------------------------------

class TestDiscovererBasic:
    def test_factory_function(self):
        d = discoverer_fn()
        assert isinstance(d, Discoverer)

    def test_initial_status(self):
        d = Discoverer()
        s = d.status()
        assert isinstance(s, DiscovererStatus)
        assert s.gaps_found == 0
        assert s.proposals_total == 0

    def test_no_gaps_initially(self):
        d = Discoverer()
        assert d.gaps() == []


class TestAnalysis:
    def test_detects_missing_level(self):
        d = Discoverer(DiscovererConfig(
            supported_levels=[0, 1, 2],
            supported_langs=['python'],
        ))
        prims = [_prim('identity', level=0), _prim('pipe', level=1)]
        gaps = d.analyze(prims)
        level_gaps = [g for g in gaps if g.kind == GapKind.MISSING_LEVEL]
        assert any(g.level == 2 for g in level_gaps)

    def test_detects_missing_lang(self):
        d = Discoverer(DiscovererConfig(
            supported_levels=[0],
            supported_langs=['python', 'typescript'],
        ))
        prims = [_prim('identity', level=0, lang='python')]
        gaps = d.analyze(prims)
        lang_gaps = [g for g in gaps if g.kind == GapKind.MISSING_LANG]
        assert len(lang_gaps) >= 1
        assert any(g.lang == 'typescript' for g in lang_gaps)

    def test_detects_composition_gap(self):
        d = Discoverer(DiscovererConfig(
            supported_levels=[0],
            supported_langs=['python'],
        ))
        prims = [_prim('pipe', composes_from=('nonexistent',))]
        gaps = d.analyze(prims)
        comp_gaps = [g for g in gaps if g.kind == GapKind.COMPOSITION_GAP]
        assert len(comp_gaps) == 1

    def test_gap_emits_event(self):
        events = []
        d = Discoverer(DiscovererConfig(
            supported_levels=[0, 1],
            supported_langs=['python'],
        ))
        d.on('gap:detected', lambda e: events.append(e))
        d.analyze([_prim('identity', level=0)])
        assert len(events) > 0

    def test_no_gaps_when_complete(self):
        d = Discoverer(DiscovererConfig(
            supported_levels=[0],
            supported_langs=['python'],
        ))
        gaps = d.analyze([_prim('identity', level=0, lang='python')])
        assert len(gaps) == 0


class TestProposalGeneration:
    def test_generates_proposals_from_gaps(self):
        d = Discoverer(DiscovererConfig(
            supported_levels=[0, 1],
            supported_langs=['python'],
        ))
        gaps = d.analyze([_prim('identity', level=0)])
        proposals = d.generate_proposals(gaps)
        assert len(proposals) > 0

    def test_proposal_is_draft(self):
        d = Discoverer(DiscovererConfig(
            supported_levels=[0, 1],
            supported_langs=['python'],
        ))
        gaps = d.analyze([_prim('identity', level=0)])
        proposals = d.generate_proposals(gaps)
        assert all(p.status == ProposalStatus.DRAFT for p in proposals)

    def test_proposal_emits_event(self):
        events = []
        d = Discoverer(DiscovererConfig(
            supported_levels=[0, 1],
            supported_langs=['python'],
        ))
        d.on('proposal:created', lambda e: events.append(e))
        gaps = d.analyze([_prim('identity', level=0)])
        d.generate_proposals(gaps)
        assert len(events) > 0

    def test_uses_last_analysis_if_no_gaps_given(self):
        d = Discoverer(DiscovererConfig(
            supported_levels=[0, 1],
            supported_langs=['python'],
        ))
        d.analyze([_prim('identity', level=0)])
        proposals = d.generate_proposals()
        assert len(proposals) > 0


class TestProposalLifecycle:
    def test_submit_changes_status(self):
        d = Discoverer()
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        proposals = d.generate_proposals()
        submitted = d.submit(proposals[0].id)
        assert submitted.status == ProposalStatus.SUBMITTED

    def test_submit_non_draft_raises(self):
        d = Discoverer()
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        proposals = d.generate_proposals()
        d.submit(proposals[0].id)
        with pytest.raises(ValueError):
            d.submit(proposals[0].id)

    def test_submit_unknown_raises(self):
        d = Discoverer()
        with pytest.raises(KeyError):
            d.submit('nonexistent')

    def test_submit_with_approving_council(self):
        d = Discoverer(DiscovererConfig(
            council_evaluator=_approving_evaluator,
        ))
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        proposals = d.generate_proposals()
        result = d.submit(proposals[0].id)
        assert result.status == ProposalStatus.APPROVED
        assert result.council_score == 4.5

    def test_submit_with_rejecting_council(self):
        d = Discoverer(DiscovererConfig(
            council_evaluator=_rejecting_evaluator,
        ))
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        proposals = d.generate_proposals()
        result = d.submit(proposals[0].id)
        assert result.status == ProposalStatus.REJECTED

    def test_mark_implemented(self):
        d = Discoverer(DiscovererConfig(
            council_evaluator=_approving_evaluator,
        ))
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        proposals = d.generate_proposals()
        d.submit(proposals[0].id)
        result = d.mark_implemented(proposals[0].id)
        assert result.status == ProposalStatus.IMPLEMENTED

    def test_mark_implemented_non_approved_raises(self):
        d = Discoverer()
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        proposals = d.generate_proposals()
        with pytest.raises(ValueError):
            d.mark_implemented(proposals[0].id)


class TestQueries:
    def test_filter_proposals_by_status(self):
        d = Discoverer(DiscovererConfig(
            council_evaluator=_approving_evaluator,
        ))
        d.analyze([_prim('a', composes_from=('x',)), _prim('b', composes_from=('y',))])
        proposals = d.generate_proposals()
        d.submit(proposals[0].id)
        assert len(d.proposals(status=ProposalStatus.APPROVED)) == 1
        assert len(d.proposals(status=ProposalStatus.DRAFT)) >= 1

    def test_get_proposal_by_id(self):
        d = Discoverer()
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        proposals = d.generate_proposals()
        fetched = d.get_proposal(proposals[0].id)
        assert fetched.id == proposals[0].id

    def test_status_counts(self):
        d = Discoverer(DiscovererConfig(
            council_evaluator=_approving_evaluator,
        ))
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        d.generate_proposals()
        s = d.status()
        assert s.proposals_total >= 1
        assert s.proposals_draft >= 1


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        d = Discoverer()
        unsub = d.on('gap:detected', lambda e: events.append(1))
        d.analyze([_prim('pipe', composes_from=('ghost',))])
        count_before = len(events)
        unsub()
        d.analyze([_prim('pipe', composes_from=('ghost2',))])
        assert len(events) == count_before
