"""Tests for synthesizer -- Level 9 Primitive."""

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
_mod = _load_module('test_l9_synthesizer', os.path.join(_here, '__init__.py'))

Synthesizer = _mod.Synthesizer
SynthesizerConfig = _mod.SynthesizerConfig
SynthesizerStatus = _mod.SynthesizerStatus
Domain = _mod.Domain
Primitive = _mod.Primitive
Relationship = _mod.Relationship
Isomorphism = _mod.Isomorphism
IsomorphismKind = _mod.IsomorphismKind
SynthesisGap = _mod.SynthesisGap
GapKind = _mod.GapKind
HybridAbstraction = _mod.HybridAbstraction
AbstractionQuality = _mod.AbstractionQuality
PrimitiveMapping = _mod.PrimitiveMapping
synthesizer_fn = _mod.synthesizer


# -- Helpers -----------------------------------------------------------------

def _domain_a():
    return Domain(
        name='music',
        primitives=(
            Primitive('note', tags=('sound', 'pitch'), properties=('frequency',)),
            Primitive('chord', tags=('sound', 'harmony'), properties=('notes',)),
            Primitive('melody', tags=('sound', 'sequence'), properties=('notes', 'rhythm')),
        ),
        relationships=(
            Relationship('chord', 'note', 'contains'),
            Relationship('melody', 'note', 'contains'),
        ),
    )


def _domain_b():
    return Domain(
        name='color',
        primitives=(
            Primitive('hue', tags=('visual', 'pitch'), properties=('wavelength',)),
            Primitive('palette', tags=('visual', 'harmony'), properties=('hues',)),
            Primitive('gradient', tags=('visual', 'sequence'), properties=('hues', 'stops')),
        ),
        relationships=(
            Relationship('palette', 'hue', 'contains'),
            Relationship('gradient', 'hue', 'contains'),
        ),
    )


def _domain_c():
    return Domain(
        name='cooking',
        primitives=(
            Primitive('ingredient', tags=('food',), properties=('flavor',)),
            Primitive('recipe', tags=('food', 'process'), properties=('steps',)),
        ),
        relationships=(
            Relationship('recipe', 'ingredient', 'uses'),
        ),
    )


# -- Tests -------------------------------------------------------------------

class TestSynthesizerBasic:
    def test_factory_function(self):
        syn = synthesizer_fn()
        assert isinstance(syn, Synthesizer)

    def test_initial_status(self):
        syn = Synthesizer()
        s = syn.status()
        assert isinstance(s, SynthesizerStatus)
        assert s.domains_loaded == 0
        assert s.isomorphisms_found == 0

    def test_no_domains(self):
        syn = Synthesizer()
        assert syn.domain_names() == []


class TestDomainManagement:
    def test_add_domain(self):
        syn = Synthesizer()
        d = syn.add_domain(_domain_a())
        assert d.name == 'music'
        assert syn.status().domains_loaded == 1

    def test_add_emits_event(self):
        events = []
        syn = Synthesizer()
        syn.on('domain:added', lambda e: events.append(e))
        syn.add_domain(_domain_a())
        assert len(events) == 1
        assert events[0]['name'] == 'music'

    def test_add_empty_name_raises(self):
        syn = Synthesizer()
        with pytest.raises(ValueError):
            syn.add_domain(Domain(name=''))

    def test_remove_domain(self):
        syn = Synthesizer()
        syn.add_domain(_domain_a())
        assert syn.remove_domain('music') is True
        assert syn.status().domains_loaded == 0

    def test_remove_unknown(self):
        syn = Synthesizer()
        assert syn.remove_domain('nope') is False


class TestIsomorphismDetection:
    def test_finds_isomorphisms(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        isos = syn.find_isomorphisms()
        assert len(isos) > 0

    def test_isomorphism_has_mappings(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        isos = syn.find_isomorphisms()
        assert len(isos[0].mappings) > 0

    def test_isomorphism_strength(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        isos = syn.find_isomorphisms()
        assert isos[0].strength > 0

    def test_isomorphism_emits_event(self):
        events = []
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1))
        syn.on('isomorphism:found', lambda e: events.append(e))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        syn.find_isomorphisms()
        assert len(events) > 0

    def test_high_threshold_no_results(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.99))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_c())
        isos = syn.find_isomorphisms()
        assert len(isos) == 0


class TestGapIdentification:
    def test_identifies_gaps(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_c())
        syn.find_isomorphisms()
        gaps = syn.identify_gaps()
        assert len(gaps) > 0

    def test_gap_has_kind(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_c())
        syn.find_isomorphisms()
        gaps = syn.identify_gaps()
        kinds = {g.kind for g in gaps}
        assert len(kinds) > 0

    def test_gap_emits_event(self):
        events = []
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1))
        syn.on('gap:detected', lambda e: events.append(e))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_c())
        syn.find_isomorphisms()
        syn.identify_gaps()
        assert len(events) > 0


class TestAbstractionGeneration:
    def test_generates_abstractions(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1, min_novelty=0.0, min_utility=0.0, min_feasibility=0.0))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        syn.find_isomorphisms()
        syn.identify_gaps()
        abstractions = syn.generate_abstractions()
        assert len(abstractions) > 0

    def test_abstraction_has_scores(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1, min_novelty=0.0, min_utility=0.0, min_feasibility=0.0))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        syn.find_isomorphisms()
        syn.identify_gaps()
        abstractions = syn.generate_abstractions()
        ab = abstractions[0]
        assert ab.novelty >= 0
        assert ab.utility >= 0
        assert ab.feasibility >= 0

    def test_abstraction_has_quality(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1, min_novelty=0.0, min_utility=0.0, min_feasibility=0.0))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        syn.find_isomorphisms()
        syn.identify_gaps()
        abstractions = syn.generate_abstractions()
        assert abstractions[0].quality in (
            AbstractionQuality.HIGH,
            AbstractionQuality.MEDIUM,
            AbstractionQuality.LOW,
        )

    def test_filter_by_quality(self):
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1, min_novelty=0.0, min_utility=0.0, min_feasibility=0.0))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        syn.find_isomorphisms()
        syn.identify_gaps()
        syn.generate_abstractions()
        high = syn.abstractions(min_quality=AbstractionQuality.HIGH)
        all_abs = syn.abstractions()
        assert len(high) <= len(all_abs)

    def test_abstraction_emits_event(self):
        events = []
        syn = Synthesizer(SynthesizerConfig(min_similarity=0.1, min_novelty=0.0, min_utility=0.0, min_feasibility=0.0))
        syn.on('abstraction:generated', lambda e: events.append(e))
        syn.add_domain(_domain_a())
        syn.add_domain(_domain_b())
        syn.find_isomorphisms()
        syn.identify_gaps()
        syn.generate_abstractions()
        assert len(events) > 0


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        syn = Synthesizer()
        unsub = syn.on('domain:added', lambda e: events.append(1))
        syn.add_domain(_domain_a())
        unsub()
        syn.add_domain(_domain_b())
        assert len(events) == 1
