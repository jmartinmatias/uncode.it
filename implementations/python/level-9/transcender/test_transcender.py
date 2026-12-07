"""Tests for transcender -- Level 9 Primitive.

Rewritten 7 Dec 2026 with the brick: the 25 tests before were of the earlier design (layers by the
number of relationships, mappings with a confidence word), which the spec does not ask for. These
follow the rules proved in Lean on a model (Level9.lean, `transcender_*`)."""

from __future__ import annotations

import importlib.util
import os
import random
import sys
import time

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
_mod = _load_module('test_l9_transcender', os.path.join(_here, '__init__.py'))

Transcender = _mod.Transcender
TranscenderConfig = _mod.TranscenderConfig
DomainSpec = _mod.DomainSpec
DomainConcept = _mod.DomainConcept
DomainRelationship = _mod.DomainRelationship
DomainAnalysis = _mod.DomainAnalysis
AnalyzedConcept = _mod.AnalyzedConcept
KnownPrimitive = _mod.KnownPrimitive


def domain(name, ids, rels=(), constraints=()):
    """rels: (a, b) for 'a builds on b', or (a, b, kind)."""
    return DomainSpec(
        name=name,
        concepts=tuple(DomainConcept(i) for i in ids),
        relationships=tuple(DomainRelationship(*r) for r in rels),
        constraints=tuple(constraints),
    )


def cooking():
    return domain(
        'cooking',
        ['menu', 'braise', 'sauce', 'knife-cut', 'heat', 'ingredient'],
        [('knife-cut', 'ingredient'), ('sauce', 'heat'), ('sauce', 'ingredient'),
         ('braise', 'sauce'), ('braise', 'knife-cut'), ('menu', 'braise'), ('menu', 'heat')],
        ['Heat must be controlled', 'a menu has a price'],
    )


def layers_of(t, spec):
    d = t.decompose(t.analyze(spec))
    return [list(l.concepts) for l in d.layers], list(d.unlayered)


# -- Layers ------------------------------------------------------------------

def test_the_cooking_domain_in_layers():
    layers, left = layers_of(Transcender(), cooking())
    assert layers == [['heat', 'ingredient'], ['sauce', 'knife-cut'], ['braise'], ['menu']]
    assert left == []


def test_what_everything_builds_on_is_in_layer_zero():
    # Until 7 Dec 2026 the layers went by the number of relationships, fewest first, so the one
    # concept that all the others build on came out in the top layer.
    spec = domain('cooking', ['heat', 'sauce', 'stock', 'braise', 'menu'],
                  [('sauce', 'heat'), ('stock', 'heat'), ('braise', 'heat'), ('menu', 'heat')])
    layers, left = layers_of(Transcender(), spec)
    assert layers == [['heat'], ['sauce', 'stock', 'braise', 'menu']]
    assert left == []


def test_layer_names_and_levels():
    ids = ['c%d' % i for i in range(7)]
    spec = domain('chain', ids, [(ids[i + 1], ids[i]) for i in range(6)])
    d = Transcender().decompose(Transcender().analyze(spec))
    assert [l.name for l in d.layers] == ['axioms', 'molecules', 'organisms', 'systems', 'intelligence', 'layer-5', 'layer-6']
    assert [l.level for l in d.layers] == list(range(7))
    assert d.total_concepts == 7
    assert d.layers[0].description == 'axioms of the chain domain'


def test_a_circle_has_no_layer_and_neither_has_what_builds_on_it():
    spec = domain('d', ['free', 'a', 'b', 'above', 'self'],
                  [('a', 'b'), ('b', 'a'), ('above', 'a'), ('above', 'free'), ('self', 'self')])
    layers, left = layers_of(Transcender(), spec)
    assert layers == [['free']]
    assert left == ['a', 'b', 'above', 'self']


def test_only_builds_on_relationships_make_layers():
    spec = domain('d', ['a', 'b', 'c'], [('a', 'b', 'enables'), ('b', 'a', 'constrains'), ('c', 'a', '')])
    layers, left = layers_of(Transcender(), spec)
    assert layers == [['a', 'b'], ['c']]  # an empty kind is builds-on
    assert left == []


def test_an_empty_domain_has_no_layer():
    d = Transcender().decompose(Transcender().analyze(domain('nothing', [])))
    assert d.layers == () and d.unlayered == () and d.total_concepts == 0


def test_an_analysis_made_by_hand():
    # built on something that is not a concept of the analysis: no layer; an id given twice counts once
    a = DomainAnalysis(domain='d', concepts=(
        AnalyzedConcept('x', builds_on=('ghost',)), AnalyzedConcept('y'), AnalyzedConcept('y', builds_on=('x',)),
        AnalyzedConcept('z', builds_on=('y',))))
    d = Transcender().decompose(a)
    assert [list(l.concepts) for l in d.layers] == [['y'], ['z']]
    assert list(d.unlayered) == ['x']
    assert d.total_concepts == 3


def check_layer_rules(spec, d, a):
    builds = {c.id: c.builds_on for c in a.concepts}
    level = {c: l.level for l in d.layers for c in l.concepts}
    placed = [c for l in d.layers for c in l.concepts]
    assert sorted(placed + list(d.unlayered)) == sorted(c.id for c in spec.concepts)  # each once
    assert all(l.concepts for l in d.layers)                                          # no empty layer
    for c in placed:
        assert all(x in level and level[x] < level[c] for x in builds[c])             # above all it builds on
        if level[c] == 0:
            assert builds[c] == ()
        else:
            assert any(level[x] == level[c] - 1 for x in builds[c])                   # no layer skipped
    for c in a.concepts:
        if not c.builds_on:
            assert level[c.id] == 0
    for c in d.unlayered:
        assert any(x in d.unlayered for x in builds[c])                               # held back by something


def test_the_layer_rules_on_random_domains():
    rng = random.Random(9)
    for _ in range(400):
        n = rng.randint(0, 9)
        ids = ['c%d' % i for i in range(n)]
        ordered = rng.random() < 0.5
        rels = []
        for _ in range(rng.randint(0, 14)):
            a, b = rng.randint(0, n), rng.randint(0, n)
            if ordered and a <= b:
                continue
            rels.append(('c%d' % a, 'c%d' % b, rng.choice(['builds-on', 'builds-on', 'enables'])))
        spec = domain('r', ids, rels)
        t = Transcender()
        a = t.analyze(spec)
        d = t.decompose(a)
        check_layer_rules(spec, d, a)
        if ordered:
            assert d.unlayered == ()   # nothing builds in a circle: every concept has a layer


# -- Analysis ----------------------------------------------------------------

def test_analyze_gives_what_each_concept_builds_on():
    a = Transcender().analyze(cooking())
    by = {c.id: c for c in a.concepts}
    assert a.domain == 'cooking'
    assert [c.id for c in a.concepts] == ['menu', 'braise', 'sauce', 'knife-cut', 'heat', 'ingredient']
    assert by['sauce'].builds_on == ('heat', 'ingredient') and by['sauce'].kind == 'compound'
    assert by['heat'].builds_on == () and by['heat'].kind == 'atomic'
    assert by['heat'].constraints == ('Heat must be controlled',)   # A to Z are folded
    assert by['menu'].constraints == ('a menu has a price',)
    assert by['sauce'].constraints == ()


def test_a_relationship_given_twice_counts_once():
    a = Transcender().analyze(domain('d', ['a', 'b'], [('a', 'b'), ('a', 'b'), ('a', 'b', 'enables')]))
    assert a.concepts[0].builds_on == ('b',)
    assert len(a.relationships) == 3


def test_a_relationship_to_an_unknown_concept_is_dropped_and_listed():
    a = Transcender().analyze(domain('d', ['a', 'b'], [('a', 'ghost'), ('ghost', 'b'), ('a', 'b')]))
    assert [(r.source, r.target) for r in a.dropped] == [('a', 'ghost'), ('ghost', 'b')]
    assert [(r.source, r.target) for r in a.relationships] == [('a', 'b')]
    assert a.concepts[0].builds_on == ('b',)
    assert a.concepts[1].builds_on == ()


@pytest.mark.parametrize('spec', [
    DomainSpec(name=''),
    DomainSpec(name=' \t\n'),
    domain('d', ['a', '']),
    domain('d', ['a', '  ']),
    domain('d', ['a', 'b', 'a']),
])
def test_analyze_refuses_and_keeps_nothing(spec):
    t = Transcender()
    heard = []
    t.on('analysis:complete', heard.append)
    with pytest.raises(ValueError):
        t.analyze(spec)
    with pytest.raises(ValueError):
        t.generate_spec(spec)
    assert t.status().analyses == 0 and t.status().specs == 0 and heard == []


# -- Primitives and mappings -------------------------------------------------

def test_add_and_remove_primitives():
    t = Transcender()
    t.add_primitive(KnownPrimitive('store', 1))
    with pytest.raises(ValueError):
        t.add_primitive(KnownPrimitive('store', 2))
    with pytest.raises(ValueError):
        t.add_primitive(KnownPrimitive('', 2))
    with pytest.raises(ValueError):
        t.add_primitive(KnownPrimitive('  ', 2))
    assert t.status().primitives == 1
    assert t.remove_primitive('store') is True
    assert t.remove_primitive('store') is False
    assert t.status().primitives == 0


def test_tokens():
    assert _mod.tokens('Knife-Cut_2 x/knife') == ['knife', 'cut', '2', 'x']
    assert _mod.tokens('--  ') == []
    assert _mod.tokens('crème brûlée') == ['crème', 'brûlée']
    assert _mod.tokens('É-é') == ['É', 'é']   # only A to Z are made small


def test_similarity_is_shared_words_over_all_words():
    p = KnownPrimitive('heat-source', 1, ('Fire', 'heat control'))
    assert _mod.similarity('heat', p) == 1 / 4           # heat | heat source fire control
    assert _mod.similarity('HEAT_fire', p) == 2 / 4
    assert _mod.similarity('stock', p) == 0
    assert _mod.similarity('--', KnownPrimitive('__', 1)) == 0
    assert _mod.similarity('heat source fire control', p) == 1


def test_a_name_inside_another_is_no_match():
    # Until 7 Dec 2026 'roadmap' was mapped to the primitive 'map' with high confidence, because
    # one name is inside the other.
    t = Transcender(TranscenderConfig(mapping_strictness=0))
    t.add_primitive(KnownPrimitive('map', 1))
    out = t.generate_spec(domain('d', ['roadmap', 'road-map']))
    assert [(m.concept, m.primitive, m.similarity) for m in out.mappings] == [('road-map', 'map', 0.5)]
    assert out.unmapped == ('roadmap',)


def test_a_similarity_is_never_above_1():
    t = Transcender(TranscenderConfig(mapping_strictness=0))
    t.add_primitive(KnownPrimitive('process', 1, ('process',)))
    found = t.map_to_primitives(t.analyze(domain('d', ['process'])))
    assert [m.similarity for m in found] == [1.0]


def test_the_most_similar_primitive_and_the_first_among_equals():
    t = Transcender(TranscenderConfig(mapping_strictness=0.2))
    t.add_primitive(KnownPrimitive('reducer', 3, ('stock', 'liquid')))
    t.add_primitive(KnownPrimitive('stock', 5))
    t.add_primitive(KnownPrimitive('stock-twin', 6))
    t.add_primitive(KnownPrimitive('pan', 1, ('sauce',)))
    t.add_primitive(KnownPrimitive('pot', 2, ('sauce',)))
    a = t.analyze(domain('d', ['sauce', 'stock', 'menu']))
    found = t.map_to_primitives(a)
    assert [(m.concept, m.primitive, m.primitive_level, m.similarity) for m in found] == [
        ('stock', 'stock', 5, 1.0), ('sauce', 'pan', 1, 0.5)]
    t.remove_primitive('pan')
    assert [(m.concept, m.primitive) for m in t.map_to_primitives(a)] == [('stock', 'stock'), ('sauce', 'pot')]


def test_mappings_come_most_similar_first_and_equals_in_the_order_of_the_concepts():
    t = Transcender(TranscenderConfig(mapping_strictness=0))
    t.add_primitive(KnownPrimitive('a b c d', 1))
    found = t.map_to_primitives(t.analyze(domain('d', ['a x', 'b', 'a b', 'c', 'zzz'])))
    assert [m.concept for m in found] == ['a b', 'b', 'c', 'a x']
    assert [m.similarity for m in found] == [0.5, 0.25, 0.25, 0.2]
    assert all(0 < m.similarity <= 1 for m in found)


def test_strictness():
    def mapped(strict):
        t = Transcender(TranscenderConfig(mapping_strictness=strict))
        t.add_primitive(KnownPrimitive('a b c d', 1))
        return [m.concept for m in t.map_to_primitives(t.analyze(domain('d', ['a', 'a b', 'q'])))]
    assert mapped(0) == ['a b', 'a']       # nothing shared is never a mapping
    assert mapped(0.25) == ['a b', 'a']    # at least the strictness
    assert mapped(0.26) == ['a b']
    assert mapped(1) == []
    for bad in [float('nan'), -0.1, 1.5, 'high', None, True]:
        assert mapped(bad) == ['a b'], bad  # counts as the default, 0.3


def test_no_primitive_no_mapping():
    t = Transcender()
    out = t.generate_spec(cooking())
    assert out.mappings == () and len(out.unmapped) == 6


# -- Spec --------------------------------------------------------------------

def test_generate_spec_gives_one_item_for_each_layered_concept():
    t = Transcender()
    t.add_primitive(KnownPrimitive('heat', 0, ('energy',)))
    spec = domain('cooking', ['menu', 'sauce', 'heat', 'a', 'b'],
                  [('sauce', 'heat'), ('menu', 'sauce'), ('a', 'b'), ('b', 'a')], ['Heat must be controlled'])
    before = time.time()
    out = t.generate_spec(spec)
    assert [(i.concept, i.layer, i.layer_name, i.composed_from, i.maps_to) for i in out.items] == [
        ('heat', 0, 'axioms', (), 'heat'), ('sauce', 1, 'molecules', ('heat',), None), ('menu', 2, 'organisms', ('sauce',), None)]
    assert out.items[0].constraints == ('Heat must be controlled',)
    assert out.items[1].description == "Concept 'sauce' in the molecules of the cooking domain"
    assert out.decomposition.unlayered == ('a', 'b')
    assert out.unmapped == ('menu', 'sauce', 'a', 'b')
    assert out.domain == 'cooking'
    assert before - 1 <= out.timestamp <= time.time() + 1   # the time of day, in seconds
    level = {i.concept: i.layer for i in out.items}
    assert all(level[d] < i.layer for i in out.items for d in i.composed_from)
    assert t.specs() == [out] and t.analyses() == [out.analysis] and t.decompositions() == [out.decomposition]


def test_a_description_given_is_kept():
    spec = DomainSpec(name='d', concepts=(DomainConcept('heat', 'What cooks'),))
    assert Transcender().generate_spec(spec).items[0].description == 'What cooks'


def test_events_in_order():
    t = Transcender(TranscenderConfig(mapping_strictness=0))
    t.add_primitive(KnownPrimitive('heat', 0))
    heard = []
    for e in ['analysis:complete', 'decomposition:complete', 'mapping:found', 'spec:generated']:
        t.on(e, lambda data, e=e: heard.append((e, sorted(data))))
    t.generate_spec(domain('d', ['heat', 'heat lamp']))
    assert heard == [('analysis:complete', ['analysis']), ('decomposition:complete', ['decomposition']),
                     ('mapping:found', ['mapping']), ('mapping:found', ['mapping']), ('spec:generated', ['spec'])]


def test_a_listener_that_fails_stops_nothing():
    t = Transcender()

    def bad(_data):
        raise RuntimeError('listener fault')
    t.on('analysis:complete', bad)
    heard = []
    t.on('analysis:complete', heard.append)
    assert t.analyze(domain('d', ['a'])).domain == 'd'
    assert len(heard) == 1 and t.status().analyses == 1


def test_status_and_destroy():
    t = Transcender()
    t.add_primitive(KnownPrimitive('heat', 0))
    heard = []
    t.on('analysis:complete', heard.append)
    a = t.analyze(cooking())
    t.decompose(a)
    t.decompose(a)
    t.generate_spec(cooking())
    s = t.status()
    assert (s.primitives, s.analyses, s.decompositions, s.specs) == (1, 2, 3, 1)
    assert len(heard) == 2
    t.destroy()
    t.destroy()
    s = t.status()
    assert (s.primitives, s.analyses, s.decompositions, s.specs) == (0, 0, 0, 0)
    assert t.analyses() == [] and t.decompositions() == [] and t.specs() == []
    assert t.generate_spec(cooking()).mappings == ()   # still usable, and the primitive is forgotten
    assert len(heard) == 2                             # the listener too


def test_the_lists_handed_out_are_copies():
    t = Transcender()
    t.analyze(cooking())
    t.analyses().clear()
    assert len(t.analyses()) == 1


def test_factory():
    assert isinstance(_mod.transcender(), Transcender)
    assert isinstance(_mod.transcender(TranscenderConfig(mapping_strictness=0.9)), Transcender)
