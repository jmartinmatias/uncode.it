"""Tests for discoverer -- Level 8 Primitive.

Rewritten 7 Dec 2026 with the brick: the 23 tests before were of another design (levels with no
primitive, languages missing), which the spec does not ask for. These follow the rules proved in
Lean on a model (Level8.lean, `discoverer_*`) and the TypeScript tests."""

from __future__ import annotations

import importlib.util
import os
import sys

import pytest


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
DiscovererRegistry = _mod.DiscovererRegistry
RegistryPrimitive = _mod.RegistryPrimitive
ProposalStatus = _mod.ProposalStatus
CouncilVerdict = _mod.CouncilVerdict


def P(name, level, deps):
    return RegistryPrimitive(name=name, level=level, composes_from=tuple(deps))


def D(prims, **cfg):
    d = Discoverer(DiscovererConfig(**cfg))
    d.add_registry(DiscovererRegistry('r', lambda: prims))
    return d


def pairs(gaps):
    return ' '.join(f'{g.pair[0]}+{g.pair[1]}:{g.frequency}' for g in gaps)


TWO = [P('x', 1, ['a', 'b', 'c']), P('y', 1, ['a', 'b', 'd'])]


def accept(_p):
    return CouncilVerdict(True, 1.0, 'Approved')


def reject(_p):
    return CouncilVerdict(False, 0.2, 'Not convincing')


# -- registries ---------------------------------------------------------------

def test_a_registry_needs_an_id_and_only_one_of_each():
    d = Discoverer()
    with pytest.raises(ValueError, match='non-empty'):
        d.add_registry(DiscovererRegistry('', lambda: []))
    d.add_registry(DiscovererRegistry('r', lambda: []))
    with pytest.raises(ValueError, match='already registered'):
        d.add_registry(DiscovererRegistry('r', lambda: []))
    assert d.status().registries == 1
    assert d.remove_registry('r') is True and d.remove_registry('r') is False


def test_the_primitives_of_every_registry_are_counted_together():
    d = Discoverer()
    d.add_registry(DiscovererRegistry('one', lambda: [TWO[0]]))
    assert pairs(d.scan()) == ''
    d.add_registry(DiscovererRegistry('two', lambda: [TWO[1]]))
    assert pairs(d.scan()) == 'a+b:2'


# -- gaps (dsGaps) --------------------------------------------------------------

def test_a_gap_is_a_pair_enough_primitives_compose_from():
    assert pairs(D(TWO).scan()) == 'a+b:2'
    assert pairs(D(TWO, gap_threshold=3).scan()) == ''


def test_a_name_listed_twice_is_one_sighting_and_no_pair_with_itself():
    assert pairs(D([P('x', 1, ['a', 'a', 'b', 'd'])]).scan()) == ''
    assert pairs(D([P('x', 1, ['a', 'a', 'b', 'd']), P('y', 1, ['b', 'a', 'c'])]).scan()) == 'a+b:2'


def test_gaps_come_most_frequent_first_ties_in_the_order_of_the_names():
    d = D([P('x', 1, ['m', 'n', 'q1']), P('y', 1, ['m', 'n', 'q2']), P('z', 1, ['c', 'd', 'q3']),
           P('w', 1, ['c', 'd', 'q4']), P('v', 1, ['c', 'd', 'q5']), P('u', 1, ['a', 'b', 'q6']),
           P('t', 1, ['b', 'a', 'q7'])])
    assert pairs(d.scan()) == 'c+d:3 a+b:2 m+n:2'


def test_a_pair_some_primitive_composes_from_alone_is_no_gap():
    assert pairs(D(TWO + [P('ab', 2, ['b', 'a', 'a'])]).scan()) == ''


def test_a_pair_whose_joined_name_is_taken_is_no_gap():
    assert pairs(D(TWO + [P('a-b', 2, [])]).scan()) == ''


def test_the_suggested_level_is_one_above_the_highest_of_the_two():
    d = D(TWO + [P('a', 3, []), P('b', 5, []), P('b', 2, [])])
    g = d.scan()[0]
    assert (g.suggested_level, g.suggested_name) == (6, 'a-b')
    assert D(TWO).scan()[0].suggested_level == 1


def test_the_gaps_follow_the_registries():
    prims = list(TWO)
    d = D(prims)
    told = []
    d.on('gap:detected', told.append)
    assert pairs(d.scan()) == 'a+b:2' and len(told) == 1
    prims.append(P('z', 1, ['a', 'b', 'e']))
    assert pairs(d.scan()) == '' and pairs(d.gaps()) == 'a+b:3' and len(told) == 1
    prims.append(P('ab', 2, ['a', 'b']))
    d.scan()
    assert d.gaps() == [] and d.status().gaps == 0


def test_a_threshold_below_one_or_not_a_whole_number_counts_as_one():
    one = [P('x', 1, ['a', 'b', 'c'])]
    for t in (0, -3, 1.5, True, None, 'x'):
        assert pairs(D(one, gap_threshold=t).scan()) == 'a+b:1 a+c:1 b+c:1', t


# -- proposals (dsPropose) ------------------------------------------------------

def test_a_gap_gets_one_proposal_a_draft_numbered_by_its_discoverer():
    d = D(TWO, council=reject)
    told = []
    d.on('proposal:created', told.append)
    first = d.propose()
    assert [(p.id, p.name, p.level, p.composes_from, p.status) for p in first] == [
        ('proposal-1', 'a-b', 1, ('a', 'b'), ProposalStatus.DRAFT)]
    assert len(told) == 1 and told[0]['proposal'] is first[0]
    d.submit('proposal-1')
    assert d.propose() == [] and len(d.proposals()) == 1  # rejected: still no second one
    assert D(TWO).propose()[0].id == 'proposal-1'           # another discoverer counts for itself


# -- the council (dsSubmit) -----------------------------------------------------

def test_with_no_council_a_submit_is_refused_and_the_proposal_stays_a_draft():
    d = D(TWO)
    pid = d.propose()[0].id
    with pytest.raises(ValueError, match='no council'):
        d.submit(pid)
    assert d.proposals()[0].status is ProposalStatus.DRAFT and d.proposals()[0].evaluation_score is None
    assert d.submit(pid, accept).status is ProposalStatus.ACCEPTED


def test_the_council_accepts_or_rejects_and_that_is_final():
    for council, want in ((accept, ProposalStatus.ACCEPTED), (reject, ProposalStatus.REJECTED)):
        d = D(TWO, council=council)
        heard = []
        for e in ('proposal:submitted', 'proposal:accepted', 'proposal:rejected'):
            d.on(e, lambda data, e=e: heard.append(e))
        d.propose()
        p = d.submit_all()[0]
        assert p.status is want and heard == ['proposal:submitted', 'proposal:' + want.value]
        with pytest.raises(ValueError, match='not in draft status'):
            d.submit(p.id, accept if council is reject else reject)
        assert d.proposals()[0].status is want
    assert d.proposals()[0].rejection_reason == 'Not convincing'


def test_a_score_below_the_threshold_rejects_whatever_the_council_says():
    d = D(TWO, acceptance_threshold=0.8)
    pid = d.propose()[0].id
    p = d.submit(pid, lambda _p: CouncilVerdict(True, 0.79))
    assert p.status is ProposalStatus.REJECTED and p.evaluation_score == 0.79 and 'below threshold' in p.rejection_reason


def test_a_score_that_is_not_a_number_does_not_accept():
    for bad in (float('nan'), float('inf'), None, 'high', True):
        d = D(TWO)
        p = d.submit(d.propose()[0].id, lambda _p, bad=bad: CouncilVerdict(True, bad))
        assert p.status is ProposalStatus.REJECTED and p.evaluation_score is None, bad


def test_a_council_that_raises_decides_nothing_and_the_proposal_is_a_draft_again():
    d = D(TWO)
    pid = d.propose()[0].id

    def down(_p):
        raise RuntimeError('council is down')

    with pytest.raises(RuntimeError, match='council is down'):
        d.submit(pid, down)
    assert d.proposals()[0].status is ProposalStatus.DRAFT
    with pytest.raises(ValueError, match='no verdict'):
        d.submit(pid, lambda _p: {'accepted': True, 'score': 1})
    assert d.proposals()[0].status is ProposalStatus.DRAFT

    async def later(_p):
        return CouncilVerdict(True, 1.0)

    with pytest.raises(ValueError, match='no verdict'):
        d.submit(pid, later)
    assert d.submit(pid, accept).status is ProposalStatus.ACCEPTED


def test_a_council_may_be_an_object_with_evaluate():
    class Council:
        def evaluate(self, proposal):
            return CouncilVerdict(True, 0.9)

    d = D(TWO, council=Council())
    d.propose()
    assert d.submit_all()[0].evaluation_score == 0.9


def test_an_unknown_proposal_is_a_key_error():
    with pytest.raises(KeyError):
        D(TWO).submit('proposal-9', accept)


def test_the_status_adds_up():
    d = D(TWO + [P('z', 1, ['c', 'd', 'q']), P('w', 1, ['c', 'd', 'r'])])
    a, b = d.propose()
    d.submit(a.id, accept)
    s = d.status()
    assert (s.registries, s.gaps, s.proposals, s.draft, s.submitted, s.accepted, s.rejected) == (1, 2, 2, 1, 0, 1, 0)
    d.submit(b.id, reject)
    s = d.status()
    assert s.draft + s.submitted + s.accepted + s.rejected == s.proposals == 2 and s.rejected == 1


def test_destroy_forgets_everything():
    d = D(TWO, council=accept)
    d.submit_all() if d.propose() else None
    d.destroy()
    s = d.status()
    assert (s.registries, s.gaps, s.proposals) == (0, 0, 0) and d.propose() == []
