"""Tests for mirror -- Level 10 Primitive.

Rewritten 7 Dec 2026 with the brick: the 31 tests before were of another design (a register of
capabilities and limitations, assessments, snapshots), which the spec does not ask for. These
follow the rules proved in Lean on a model (Level10.lean, `mirror_*`) and the TypeScript tests."""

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
_mod = _load_module('test_l10_mirror', os.path.join(_here, '__init__.py'))

Mirror = _mod.Mirror
MirrorConfig = _mod.MirrorConfig
AttachableSystem = _mod.AttachableSystem
ReasoningStep = _mod.ReasoningStep
BiasKind = _mod.BiasKind
BlindSpotKind = _mod.BlindSpotKind
find_biases = _mod.find_biases
find_blind_spots_in = _mod.find_blind_spots_in
outcome_key = _mod.outcome_key

SYSTEM = AttachableSystem('sys-1', 'uncode-core', 'programming-primitives')


def attached(**cfg):
    """A mirror attached to the sample system, with a clock that says 1, 2, 3 and so on."""
    t = [0]

    def now():
        t[0] += 1
        return t[0]

    m = Mirror(MirrorConfig(now=now, **cfg))
    m.attach(SYSTEM)
    return m


def trace(m, outcome, first='look', evidence=(), alternatives=(), confidence=0.8):
    return m.trace_decision(f'about {outcome}', outcome, [ReasoningStep(first, tuple(evidence), confidence)], list(alternatives))


def show_biases(bs):
    return ' | '.join(f'{b.kind.value}:{b.pattern}:{b.frequency}' for b in bs)


def show_spots(ss):
    return ' | '.join(f'{s.kind.value}:{s.subject}' for s in ss)


# -- Creation and attaching ----------------------------------------------------

def test_a_new_mirror_is_attached_to_nothing_and_holds_nothing():
    s = Mirror().status()
    assert (s.attached, s.system_id, s.decisions_traced, s.biases_detected, s.blind_spots_found, s.journal_entries) == (False, '', 0, 0, 0, 0)


def test_everything_but_attaching_is_refused_before_attaching():
    m = Mirror()
    with pytest.raises(RuntimeError):
        m.trace_decision('d', 'o', [ReasoningStep('s')])
    with pytest.raises(RuntimeError):
        m.detect_biases()
    with pytest.raises(RuntimeError):
        m.find_blind_spots()
    with pytest.raises(RuntimeError):
        m.write_journal('t')


def test_a_system_without_id_or_name_is_refused():
    m = Mirror()
    for bad in (AttachableSystem('', 'n'), AttachableSystem('i', ''), None):
        with pytest.raises(ValueError):
            m.attach(bad)
    assert not m.status().attached


def test_attaching_is_told_of_and_a_second_attach_is_refused():
    m = Mirror()
    heard = []
    m.on('system:attached', lambda e: heard.append(e['system'].id))
    m.attach(SYSTEM)
    assert m.status().attached and m.status().system_id == 'sys-1' and heard == ['sys-1']
    with pytest.raises(RuntimeError):
        m.attach(AttachableSystem('sys-2', 'other'))
    assert m.status().system_id == 'sys-1' and heard == ['sys-1']


# -- Decision tracing ----------------------------------------------------------

def test_a_decision_is_kept_as_it_was_given_and_numbered():
    m = attached()
    heard = []
    m.on('decision:traced', lambda e: heard.append(e['decision'].id))
    d = m.trace_decision('Pick framework', 'chose React',
                         [ReasoningStep('compare', ('benchmarks',), 0.9), ReasoningStep('decide')], ['Vue', 'Svelte'])
    assert (d.description, d.outcome, len(d.chain), d.alternatives, d.system_id) == ('Pick framework', 'chose React', 2, ('Vue', 'Svelte'), 'sys-1')
    assert d.id == 'dec-1' and d.timestamp == 1
    assert trace(m, 'x').id == 'dec-2'
    assert attached().trace_decision('d', 'o', [ReasoningStep('s')]).id == 'dec-1'
    assert heard == ['dec-1', 'dec-2'] and [x.id for x in m.decisions()] == ['dec-1', 'dec-2']
    assert m.trace_decision('d', 'o', [ReasoningStep('s')]).alternatives == ()


def test_writing_to_the_lists_given_changes_nothing_traced():
    m = attached()
    chain = [ReasoningStep('first', ('e1',), 0.5)]
    alts = ['a1']
    kept = m.trace_decision('d', 'o', chain, alts)
    chain.append(ReasoningStep('later'))
    alts.append('a2')
    now = m.decisions()[0]
    assert now is kept and len(now.chain) == 1 and now.alternatives == ('a1',)
    with pytest.raises(Exception):
        now.outcome = 'other'  # frozen
    m.decisions().clear()
    assert len(m.decisions()) == 1


def test_what_is_traced_is_checked_when_it_is_traced():
    m = attached()
    bad = [
        lambda: m.trace_decision('d', 'o', []),
        lambda: m.trace_decision('d', None, [ReasoningStep('s')]),
        lambda: m.trace_decision(None, 'o', [ReasoningStep('s')]),
        lambda: m.trace_decision('d', 'o', [ReasoningStep('s', (), float('nan'))]),
        lambda: m.trace_decision('d', 'o', [ReasoningStep('s', (), 1.5)]),
        lambda: m.trace_decision('d', 'o', [ReasoningStep('s', (), -0.1)]),
        lambda: m.trace_decision('d', 'o', [ReasoningStep('s', 'one string')]),
        lambda: m.trace_decision('d', 'o', [ReasoningStep('s')], 'one string'),
        lambda: m.trace_decision('d', 'o', [ReasoningStep('s')], [1]),
        lambda: m.trace_decision('d', 'o', ['not a step']),
    ]
    for call in bad:
        with pytest.raises(ValueError):
            call()
    assert m.decisions() == [] and m.detect_biases() == []
    assert trace(m, 'fine').id == 'dec-1'  # a refused decision takes no number


# -- Biases --------------------------------------------------------------------

def test_the_key_of_an_outcome_is_its_first_three_words_in_lower_case():
    assert outcome_key('Chose Option A now') == 'chose option a'
    assert outcome_key('GO') == 'go' and outcome_key('') == ''
    assert outcome_key('a  b c') == 'a  b'  # words are split at single spaces


def test_a_confirmation_bias_needs_the_threshold_of_decisions_of_one_key():
    m = attached()
    trace(m, 'ship it now', 'a'); trace(m, 'ship it now', 'b'); trace(m, 'wait', 'c')
    assert show_biases(m.detect_biases()) == ''
    trace(m, 'Ship it NOW please', 'd')
    bs = m.detect_biases()
    assert show_biases(bs) == 'confirmation:ship it now:3'
    assert bs[0].affected_decisions == ('dec-1', 'dec-2', 'dec-4')


def test_the_threshold_can_be_two_and_a_bad_one_counts_as_three():
    two = attached(bias_threshold=2)
    trace(two, 'x', 'a'); trace(two, 'x', 'b')
    assert show_biases(two.detect_biases()) == 'confirmation:x:2'
    for bad in (1, 0, -3, 2.5, float('nan'), '2', None, True):
        m = attached(bias_threshold=bad)
        trace(m, 'x', 'a'); trace(m, 'x', 'b')
        assert show_biases(m.detect_biases()) == '', bad
        trace(m, 'x', 'c')
        assert show_biases(m.detect_biases()) == 'confirmation:x:3', bad


def test_every_pattern_is_reported_most_frequent_first():
    m = attached(bias_threshold=2)
    for i, o in enumerate(['p', 'q', 'p', 'q', 'q']):
        trace(m, o, f'step {i}')
    assert show_biases(m.detect_biases()) == 'confirmation:q:3 | confirmation:p:2'


def test_an_anchoring_bias_needs_the_threshold_of_chains_from_one_premise():
    m = attached()
    trace(m, 'o1', 'same premise'); trace(m, 'o2', 'same premise'); trace(m, 'o3', 'other')
    assert show_biases(m.detect_biases()) == ''
    trace(m, 'o4', 'same premise')
    assert show_biases(m.detect_biases()) == 'anchoring:same premise:3'


def test_a_recency_bias_is_evidence_in_two_of_the_last_three():
    m = attached()
    trace(m, 'o1', 's1', ['old']); trace(m, 'o2', 's2', ['x']); trace(m, 'o3', 's3', ['y', 'z', 'y']); trace(m, 'o4', 's4', ['z', 'y'])
    bs = m.detect_biases()
    assert show_biases(bs) == 'recency:y, z:3' and bs[0].affected_decisions == ('dec-2', 'dec-3', 'dec-4')
    trace(m, 'o5', 's5', ['w'])
    assert show_biases(m.detect_biases()) == 'recency:y, z:3'
    trace(m, 'o6', 's6'); trace(m, 'o7', 's7')
    assert show_biases(m.detect_biases()) == ''


def test_the_order_of_the_biases():
    m = attached()
    for _ in range(3):
        trace(m, 'same', 'premise', ['e'])
    assert [b.kind for b in m.detect_biases()] == [BiasKind.CONFIRMATION, BiasKind.RECENCY, BiasKind.ANCHORING]
    trace(m, 'same', 'premise')
    assert show_biases(m.detect_biases()) == 'confirmation:same:4 | anchoring:premise:4 | recency:e:3'
    assert show_biases(find_biases(m.decisions(), 4)) == 'confirmation:same:4 | anchoring:premise:4 | recency:e:3'
    assert find_biases([], 3) == []


def test_with_fewer_decisions_than_the_threshold_there_is_no_bias():
    m = attached(bias_threshold=5)
    for i in range(4):
        trace(m, f'o{i}', f's{i}', ['e'])
    assert m.detect_biases() == []


# -- Detections do not pile up ---------------------------------------------------

def test_a_bias_is_listed_once_and_told_of_once():
    m = attached()
    told = []
    m.on('bias:detected', lambda e: told.append(f"{e['bias'].kind.value}:{e['bias'].pattern}"))
    for i in range(3):
        trace(m, 'same', f's{i}')
    m.detect_biases(); m.detect_biases(); m.detect_biases()
    assert len(m.biases()) == 1 and m.status().biases_detected == 1
    assert told == ['confirmation:same']
    trace(m, 'same', 's3')
    m.detect_biases()
    assert told == ['confirmation:same'] and m.biases()[0].frequency == 4
    for i in range(3):
        trace(m, 'other thing', f't{i}')
    m.detect_biases()
    assert told == ['confirmation:same', 'confirmation:other thing'] and len(m.biases()) == 2


def test_a_blind_spot_is_listed_once_and_told_of_once():
    m = attached()
    spotted = []
    m.on('blindspot:found', lambda e: spotted.append(f"{e['blind_spot'].kind.value}:{e['blind_spot'].subject}"))
    trace(m, 'a', 'guess', [], ['b'], 0.1); trace(m, 'c', 'guess', [], ['b'], 0.2)
    m.find_blind_spots(); m.find_blind_spots()
    assert show_spots(m.blind_spots()) == 'assumed:guess | unexplored:b' and m.status().blind_spots_found == 2
    assert spotted == ['assumed:guess', 'unexplored:b']
    trace(m, 'b', 'sure', ['proof'])
    m.find_blind_spots()
    assert show_spots(m.blind_spots()) == 'assumed:guess'


# -- Blind spots -----------------------------------------------------------------

def test_an_assumption_is_a_step_below_the_line_with_no_evidence():
    m = attached()
    trace(m, 'a', 'weak with evidence', ['e'], [], 0.1)
    trace(m, 'b', 'at the line', [], [], 0.3)
    trace(m, 'c', 'just below', [], [], 0.29)
    ss = m.find_blind_spots()
    assert show_spots(ss) == 'assumed:just below' and ss[0].severity == 'high'


def test_an_unexplored_area_is_an_alternative_never_chosen():
    m = attached()
    trace(m, 'a', 's', ['e'], ['b', 'c', 'b']); trace(m, 'c', 's', ['e'], ['a', 'd'])
    ss = m.find_blind_spots()
    assert show_spots(ss) == 'unexplored:b | unexplored:d' and "'b'" in ss[0].reason and ss[0].severity == 'medium'


def test_a_neglected_topic_is_of_the_first_half_and_not_of_the_second():
    m = attached()
    trace(m, 'o1', 'security', ['e']); trace(m, 'o2', 'cost', ['e']); trace(m, 'o3', 'speed', ['e'])
    assert show_spots(m.find_blind_spots()) == ''
    trace(m, 'o4', 'cost', ['e'])
    assert show_spots(m.find_blind_spots()) == 'neglected:security'
    again = attached()
    for i, t in enumerate(['security', 'cost', 'security', 'speed', 'cost', 'speed']):
        trace(again, f'o-{i}', t, ['e'])
    sp = again.find_blind_spots()
    assert show_spots(sp) == 'neglected:security' and sp[0].last_considered == 3 and sp[0].severity == 'low'


def test_the_blind_spots_come_most_severe_first():
    m = attached()
    trace(m, 'o1', 'dropped', ['e'], ['never']); trace(m, 'o2', 'kept', ['e']); trace(m, 'o3', 'kept', ['e']); trace(m, 'o4', 'hunch', [], [], 0)
    ss = m.find_blind_spots()
    assert show_spots(ss) == 'assumed:hunch | unexplored:never | neglected:dropped'
    assert [s.severity for s in ss] == ['high', 'medium', 'low']
    assert find_blind_spots_in(m.decisions()) == ss and find_blind_spots_in([]) == []


# -- Journal -----------------------------------------------------------------------

def test_an_entry_holds_what_was_last_found():
    m = attached()
    empty = m.write_journal('Before anything')
    assert empty.id == 'jrn-1' and empty.reflection.startswith('No decisions traced yet') and empty.insight_count == 0
    with pytest.raises(ValueError):
        m.write_journal('')
    for i in range(4):
        trace(m, 'same', 'premise', ['e'], [f'alt{i}', f'more{i}'])
    quiet = m.write_journal('Not looked yet')
    assert quiet.insight_count == 0 and '4 decision(s)' in quiet.reflection and 'none detected' in quiet.reflection
    m.detect_biases(); m.find_blind_spots()
    e = m.write_journal('Daily reflection')
    assert (e.title, e.id, e.timestamp) == ('Daily reflection', 'jrn-3', 7)
    assert (len(e.biases_found), len(e.blind_spots_found), e.insight_count) == (3, 8, 11)
    assert e.reflection == 'Reflected on 4 decision(s). Found 3 bias(es) and 8 blind spot(s). Key patterns: confirmation, anchoring, recency.'
    assert [x.id for x in m.journal()] == ['jrn-1', 'jrn-2', 'jrn-3'] and m.status().journal_entries == 3


def test_the_journal_keeps_the_last_entries_up_to_its_capacity():
    m = attached(max_journal_entries=2)
    heard = []
    m.on('journal:written', lambda e: heard.append(e['entry'].title))
    for t in ['Entry 1', 'Entry 2', 'Entry 3']:
        m.write_journal(t)
    assert [x.title for x in m.journal()] == ['Entry 2', 'Entry 3'] and len(heard) == 3
    for bad in (0, -1, float('nan'), 1.5, None, 'many'):
        j = attached(max_journal_entries=bad)
        j.write_journal('a'); j.write_journal('b')
        assert len(j.journal()) == 2, bad


# -- Lifecycle -----------------------------------------------------------------------

def test_after_destroy_the_mirror_is_as_new():
    m = attached()
    heard = []
    m.on('decision:traced', lambda e: heard.append(1))
    for _ in range(3):
        trace(m, 'same', 'premise', ['e'], ['alt'])
    m.detect_biases(); m.find_blind_spots(); m.write_journal('j')
    m.destroy()
    s = m.status()
    assert (s.attached, s.decisions_traced, s.biases_detected, s.blind_spots_found, s.journal_entries) == (False, 0, 0, 0, 0)
    assert m.journal() == [] and m.decisions() == []
    m.attach(AttachableSystem('sys-2', 'second'))
    told = []
    m.on('bias:detected', lambda e: told.append(e['bias'].kind.value))
    for _ in range(3):
        trace(m, 'same', 'premise')
    m.detect_biases()
    assert len(heard) == 3 and m.decisions()[0].id == 'dec-1' and m.decisions()[0].system_id == 'sys-2'
    assert told == ['confirmation', 'anchoring']
