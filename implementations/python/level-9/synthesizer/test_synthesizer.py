"""Tests for synthesizer -- Level 9 Primitive.

Rewritten 7 Dec 2026 with the brick: the 22 tests before were of another design (tags, degrees,
exact/partial/analogical classes, quality tiers, results that piled up from call to call). These
follow the rules proved in Lean on a model (Level9.lean, `synthesizer_*`) and the TypeScript tests."""

from __future__ import annotations

import importlib.util
import math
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
_mod = _load_module('test_l9_synthesizer', os.path.join(_here, '__init__.py'))

Synthesizer = _mod.Synthesizer
SynthesizerConfig = _mod.SynthesizerConfig
Domain = _mod.Domain
Primitive = _mod.Primitive
Relationship = _mod.Relationship


def P(name, *props):
    return Primitive(name=name, properties=tuple(props))


def R(source, target, kind='composes'):
    return Relationship(source, target, kind)


def D(ident, prims, rels=()):
    return Domain(id=ident, name=ident.upper(), primitives=tuple(prims), relationships=tuple(rels))


MUSIC = D('music', [P('melody', 'temporal', 'sequential', 'expressive'),
                    P('harmony', 'simultaneous', 'layered', 'expressive'),
                    P('rhythm', 'temporal', 'periodic', 'structural')],
          [R('melody', 'harmony'), R('rhythm', 'melody', 'constrains')])
COOKING = D('cooking', [P('recipe', 'sequential', 'temporal', 'procedural'),
                        P('flavor', 'layered', 'simultaneous', 'sensory'),
                        P('timing', 'temporal', 'periodic', 'critical')],
            [R('recipe', 'flavor'), R('timing', 'recipe', 'constrains')])
# a fusion (x with u), a bridge (y with v) and a gap (z)
LEFT = D('left', [P('x', 'p', 'q'), P('y', 'r', 's'), P('z', 'zz')])
RIGHT = D('right', [P('u', 'p', 'q'), P('v', 'r', 's', 'm')])


def syn(*domains, **config):
    s = Synthesizer(SynthesizerConfig(**config))
    for d in domains:
        s.add_domain(d)
    return s


def pairs(iso):
    return [(m.primitive_a, m.primitive_b, m.structural_similarity) for m in iso.mappings]


def kinds(abstractions):
    return [(a.kind, a.source_concepts, a.novelty) for a in abstractions]


# -- The worked example ------------------------------------------------------

def test_the_worked_example_is_an_exact_isomorphism():
    snap = syn(MUSIC, COOKING).synthesize()
    assert len(snap.isomorphisms) == 1
    iso = snap.isomorphisms[0]
    assert (iso.domain_a, iso.domain_b) == ('music', 'cooking')
    assert pairs(iso) == [('melody', 'recipe', 0.7), ('harmony', 'flavor', 0.7), ('rhythm', 'timing', 0.7)]
    assert iso.mappings[0].shared_properties == ('temporal', 'sequential')
    assert iso.confidence == 0.7 and iso.preserved == 2 and iso.exact is True
    assert snap.gaps == ()
    assert [(a.kind, a.name, a.novelty, a.utility, a.feasibility) for a in snap.abstractions] == [
        ('fusion', 'melody-recipe-fusion', 0.65, 0.7, 0.85),
        ('fusion', 'harmony-flavor-fusion', 0.65, 0.7, 0.85),
        ('fusion', 'rhythm-timing-fusion', 0.65, 0.7, 0.85)]
    assert snap.abstractions[0].source_domains == ('music', 'cooking')


def test_a_relationship_that_is_not_carried_makes_it_not_exact():
    turned = D('cooking', COOKING.primitives, [R('flavor', 'recipe'), R('timing', 'recipe', 'constrains')])
    iso = syn(MUSIC, turned).find_isomorphisms()[0]
    assert [(a, b) for a, b, _ in pairs(iso)] == [('melody', 'recipe'), ('harmony', 'flavor'), ('rhythm', 'timing')]
    assert iso.preserved == 1 and iso.exact is False


def test_a_primitive_left_out_makes_it_not_exact():
    more = D('cooking', COOKING.primitives + (P('garnish', 'visual'),), COOKING.relationships)
    s = syn(MUSIC, more)
    assert s.find_isomorphisms()[0].exact is False
    assert [(g.source_domain, g.target_domain, g.analogous_concept) for g in s.identify_gaps()] == [('cooking', 'music', 'garnish')]


# -- The mapping -------------------------------------------------------------

def test_no_primitive_is_the_partner_of_two():
    # Until 7 Dec 2026 the TypeScript synthesizer gave x and y the same partner u.
    a = D('a', [P('x', 'p', 'q'), P('y', 'p', 'q')])
    b = D('b', [P('u', 'p', 'q'), P('w', 'zz')])
    s = syn(a, b)
    iso = s.find_isomorphisms()[0]
    assert pairs(iso) == [('x', 'u', 0.6)]
    assert [(g.source_domain, g.analogous_concept) for g in s.identify_gaps()] == [('a', 'y'), ('b', 'w')]


def test_a_property_listed_twice_counts_once():
    # Until 7 Dec 2026 ['p', 'p', 'q'] against ['p', 'q'] shared three of two: a similarity of 0.9, 1.5 for the properties.
    s = syn(D('a', [P('x', 'p', 'p', 'q')]), D('b', [P('u', 'p', 'q')]))
    m = s.find_isomorphisms()[0].mappings[0]
    assert m.structural_similarity == 0.6
    assert m.shared_properties == ('p', 'q')


def test_a_mapped_primitive_is_no_gap():
    # Until 7 Dec 2026 the gaps were found by the properties alone and the mapping by properties and
    # connections, so x was mapped to u and also a gap, and gave a bridge and two transpositions.
    a = D('a', [P('x', 'p', 'q', 'r', 's', 't')], [R('x', 'x')])
    b = D('b', [P('u', 'p', 'z1', 'z2', 'z3', 'z4', 'z5')], [R('u', 'u')])
    snap = syn(a, b).synthesize()
    assert pairs(snap.isomorphisms[0]) == [('x', 'u', 0.46)]
    assert snap.gaps == ()
    assert [(q.kind, q.novelty, q.utility, q.feasibility) for q in snap.abstractions] == [('bridge', 0.74, 0.638, 0.76)]


def test_every_primitive_is_mapped_or_a_gap_and_never_both():
    snap = syn(LEFT, RIGHT).synthesize()
    mapped_left = {m.primitive_a for m in snap.isomorphisms[0].mappings}
    mapped_right = {m.primitive_b for m in snap.isomorphisms[0].mappings}
    gaps_left = {g.analogous_concept for g in snap.gaps if g.source_domain == 'left'}
    gaps_right = {g.analogous_concept for g in snap.gaps if g.source_domain == 'right'}
    assert mapped_left | gaps_left == {'x', 'y', 'z'} and not mapped_left & gaps_left
    assert mapped_right | gaps_right == {'u', 'v'} and not mapped_right & gaps_right
    g = snap.gaps[0]
    assert (g.source_domain, g.target_domain, g.analogous_concept, g.missing_concept) == ('left', 'right', 'z', 'z-in-right')
    assert 'z' in g.reason


def test_a_pair_below_the_threshold_is_not_mapped_and_a_zero_never_is():
    a, b = D('a', [P('x', 'p', 'q', 'r')]), D('b', [P('u', 'p', 'm', 'n')])   # one of five: 0.12
    assert syn(a, b).find_isomorphisms() == []
    assert pairs(syn(a, b, similarity_threshold=0.12).find_isomorphisms()[0]) == [('x', 'u', 0.12)]
    nothing = D('b', [P('u', 'm')])
    assert syn(a, nothing, similarity_threshold=0).find_isomorphisms() == []


def test_the_best_free_partner_is_taken_and_the_first_of_equals():
    a = D('a', [P('x', 'p', 'q')])
    b = D('b', [P('half', 'p'), P('first', 'p', 'q'), P('second', 'p', 'q')])
    assert pairs(syn(a, b).find_isomorphisms()[0]) == [('x', 'first', 0.6)]


def test_connections_count_for_four_tenths():
    a = D('a', [P('x'), P('y')], [R('x', 'y'), R('x', 'y', 'feeds')])
    b = D('b', [P('u'), P('v')], [R('u', 'v')])
    # x: two out. u: one out, of the same kind as one of x's. One of two in common: 0.4 * 1/2.
    assert pairs(syn(a, b, similarity_threshold=0.1).find_isomorphisms()[0]) == [('x', 'u', 0.2), ('y', 'v', 0.2)]


# -- The abstractions --------------------------------------------------------

def test_abstractions_come_most_novel_first_and_equals_keep_their_order():
    # Until 7 Dec 2026 they came fusions, then bridges, then transpositions, whatever their novelty.
    snap = syn(LEFT, RIGHT).synthesize()
    assert pairs(snap.isomorphisms[0]) == [('x', 'u', 0.6), ('y', 'v', 0.4)]
    assert kinds(snap.abstractions) == [('bridge', ('y', 'v'), 0.8), ('transpose', ('z',), 0.8), ('fusion', ('x', 'u'), 0.7)]
    t = snap.abstractions[1]
    assert (t.name, t.source_domains, t.utility, t.feasibility) == ('z-transposed-to-right', ('left', 'right'), 0.6, 0.5)


def test_no_more_abstractions_than_the_cap_and_the_most_novel_are_kept():
    s = syn(LEFT, RIGHT, max_abstractions=2)
    assert kinds(s.generate_abstractions()) == [('bridge', ('y', 'v'), 0.8), ('transpose', ('z',), 0.8)]
    assert kinds(syn(LEFT, RIGHT, max_abstractions=1).generate_abstractions()) == [('bridge', ('y', 'v'), 0.8)]


def test_an_abstraction_below_the_novelty_threshold_is_left_out():
    assert len(syn(LEFT, RIGHT, novelty_threshold=0.7).generate_abstractions()) == 3
    assert kinds(syn(LEFT, RIGHT, novelty_threshold=0.75).generate_abstractions()) == [
        ('bridge', ('y', 'v'), 0.8), ('transpose', ('z',), 0.8)]
    assert syn(LEFT, RIGHT, novelty_threshold=0.81).generate_abstractions() == []


def test_a_pair_scoring_two_tenths_or_less_gives_no_abstraction():
    a, b = D('a', [P('x', 'p', 'q')]), D('b', [P('u', 'p', 'm')])   # one of three: 0.2
    snap = syn(a, b, similarity_threshold=0.1).synthesize()
    assert pairs(snap.isomorphisms[0]) == [('x', 'u', 0.2)]
    assert snap.gaps == () and snap.abstractions == ()


def test_scores_stay_between_0_and_1():
    for a in syn(MUSIC, COOKING, LEFT, RIGHT, similarity_threshold=0.05, max_abstractions=500).synthesize().abstractions:
        assert 0 <= a.novelty <= 1 and 0 <= a.utility <= 1 and 0 <= a.feasibility <= 1


# -- Calls do not pile up ----------------------------------------------------

def test_synthesizing_twice_finds_the_same_and_no_more():
    # Until 7 Dec 2026 every call went over what the calls before had found as well: 3, 6, 9 abstractions.
    s = syn(LEFT, RIGHT)
    first, second, third = s.synthesize(), s.synthesize(), s.synthesize()
    assert len(first.abstractions) == len(second.abstractions) == len(third.abstractions) == 3
    assert second.abstractions == first.abstractions and second.gaps == first.gaps
    st = s.status()
    assert (st.domains, st.isomorphisms, st.gaps, st.abstractions, st.snapshots) == (2, 1, 1, 3, 3)


def test_each_step_looks_at_the_domains_as_they_are_now():
    s = syn(LEFT, RIGHT)
    assert len(s.identify_gaps()) == 1 and len(s.generate_abstractions()) == 3
    assert s.isomorphisms() == [] and len(s.gaps()) == 1 and len(s.abstractions()) == 3
    s.remove_domain('right')
    assert s.generate_abstractions() == [] and s.abstractions() == []
    assert len(s.gaps()) == 1    # what the last identify_gaps found, until it is asked again
    assert s.identify_gaps() == [] and s.find_isomorphisms() == []


def test_three_domains_are_taken_two_by_two_in_order():
    s = syn(D('a', [P('x', 'p')]), D('b', [P('y', 'p')]), D('c', [P('z', 'p'), P('w', 'other')]))
    assert [(i.domain_a, i.domain_b) for i in s.find_isomorphisms()] == [('a', 'b'), ('a', 'c'), ('b', 'c')]
    assert [(g.source_domain, g.target_domain, g.analogous_concept) for g in s.identify_gaps()] == [
        ('c', 'a', 'w'), ('c', 'b', 'w')]


# -- Domains -----------------------------------------------------------------

def test_a_domain_of_the_same_id_is_replaced_and_keeps_its_place():
    # The earlier spec asked for this; until 7 Dec 2026 TypeScript threw.
    s = syn(D('a', [P('x', 'p')]), D('b', [P('y', 'p')]))
    kept = s.add_domain(D('a', [P('x2', 'p'), P('extra', 'e')]))
    assert kept.primitives[0].name == 'x2'
    assert s.domain_ids() == ['a', 'b'] and s.status().domains == 2
    iso = s.find_isomorphisms()[0]
    assert (iso.domain_a, iso.domain_b) == ('a', 'b') and pairs(iso) == [('x2', 'y', 0.6)]


def test_a_domain_needs_an_id_and_a_name():
    s = Synthesizer()
    for bad in (None, Domain(id='', name='A'), Domain(id='a', name='')):
        with pytest.raises(ValueError):
            s.add_domain(bad)
    assert s.status().domains == 0


def test_two_primitives_of_one_name_are_refused_and_nothing_changes():
    s = syn(D('a', [P('x', 'p')]))
    heard = []
    s.on('domain:added', heard.append)
    with pytest.raises(ValueError):
        s.add_domain(D('a', [P('x', 'p'), P('x', 'q')]))
    with pytest.raises(ValueError):
        s.add_domain(D('b', [P('', 'p')]))
    assert heard == [] and s.domain_ids() == ['a']


def test_a_relationship_between_strangers_is_refused():
    s = Synthesizer()
    with pytest.raises(ValueError):
        s.add_domain(D('a', [P('x', 'p')], [R('ghost', 'x')]))
    with pytest.raises(ValueError):
        s.add_domain(D('a', [P('x', 'p')], [R('x', 'ghost')]))
    assert s.status().domains == 0


def test_a_relationship_given_twice_counts_once():
    a = D('a', [P('x'), P('y')], [R('x', 'y'), R('x', 'y')])
    b = D('b', [P('u'), P('v')], [R('u', 'v')])
    s = syn(a, b)
    iso = s.find_isomorphisms()[0]
    assert pairs(iso) == [('x', 'u', 0.4), ('y', 'v', 0.4)] and iso.preserved == 1 and iso.exact is True


def test_the_domain_is_kept_as_it_was_given():
    prims = [P('x', 'p')]
    s = Synthesizer()
    s.add_domain(Domain(id='a', name='A', primitives=prims))
    s.add_domain(D('b', [P('u', 'p'), P('w', 'zz')]))
    prims.append(P('late', 'zz'))
    assert pairs(s.find_isomorphisms()[0]) == [('x', 'u', 0.6)]


def test_remove_says_whether_the_domain_was_there():
    s = syn(LEFT)
    heard = []
    s.on('domain:removed', heard.append)
    assert s.remove_domain('left') is True and s.remove_domain('left') is False
    assert heard == [{'id': 'left'}]


# -- Config ------------------------------------------------------------------

def test_a_config_value_that_makes_no_sense_counts_as_the_default():
    for bad in (float('nan'), -0.1, 1.5, 'x', None, True):
        s = syn(LEFT, RIGHT, similarity_threshold=bad, novelty_threshold=bad)
        assert len(s.find_isomorphisms()[0].mappings) == 2 and len(s.generate_abstractions()) == 3
    for bad in (0, -1, 2.5, float('nan'), 'x', None, True):
        s = syn(LEFT, RIGHT, max_abstractions=bad, max_snapshots=bad)
        for _ in range(60):
            s.synthesize()
        assert len(s.abstractions()) == 3 and len(s.snapshots()) == 50


# -- Snapshots, status, events, destroy --------------------------------------

def test_the_newest_snapshots_are_kept():
    s = syn(LEFT, max_snapshots=3)
    stamps = []
    for k in range(5):
        if k == 3:
            s.add_domain(RIGHT)
        stamps.append(s.synthesize())
    kept = s.snapshots()
    assert len(kept) == 3 and all(x is y for x, y in zip(kept, stamps[2:]))
    assert [x.domains_analyzed for x in kept] == [1, 2, 2]
    assert not math.isnan(kept[0].timestamp)


def test_events_come_in_order_once_everything_is_in_place():
    s = syn(LEFT, RIGHT)
    heard = []
    for e in ('isomorphism:found', 'gap:identified', 'abstraction:generated', 'synthesis:complete'):
        s.on(e, lambda data, e=e: heard.append((e, s.status().abstractions, s.status().snapshots)))
    snap = s.synthesize()
    assert [h[0] for h in heard] == ['isomorphism:found', 'gap:identified'] + ['abstraction:generated'] * 3 + ['synthesis:complete']
    assert all(h[1:] == (3, 1) for h in heard)
    seen = []
    s.on('synthesis:complete', lambda data: seen.append(data['snapshot']))
    s.on('domain:added', lambda data: seen.append(data['id']))
    assert s.synthesize() is seen[0] and snap is not seen[0]
    s.add_domain(MUSIC)
    assert seen[1] == 'music'


def test_unsubscribe_stops_the_listener():
    s = syn(LEFT, RIGHT)
    heard = []
    stop = s.on('gap:identified', heard.append)
    s.identify_gaps()
    stop()
    s.identify_gaps()
    assert len(heard) == 1


def test_destroy_forgets_everything():
    s = syn(LEFT, RIGHT)
    heard = []
    s.on('synthesis:complete', heard.append)
    s.synthesize()
    s.destroy()
    st = s.status()
    assert (st.domains, st.isomorphisms, st.gaps, st.abstractions, st.snapshots) == (0, 0, 0, 0, 0)
    assert s.snapshots() == [] and s.abstractions() == [] and s.domain_ids() == []
    s.add_domain(LEFT)
    s.synthesize()
    assert len(heard) == 1 and s.status().snapshots == 1


# -- The rules on many domains (Level9.lean) ---------------------------------

def _some_domains(seed):
    x = (seed * 2654435761 + 40503) % (1 << 32)

    def nxt(n):
        nonlocal x
        x = (x * 1103515245 + 12345) % (1 << 31)
        return (x >> 8) % n

    out = []
    for d in range(2 + nxt(2)):
        names = ['p%d' % k for k in range(nxt(5))]
        prims = [P(n, *['q%d' % nxt(4) for _ in range(nxt(4))]) for n in names]
        rels = [R(names[nxt(len(names))], names[nxt(len(names))], 'k%d' % nxt(2)) for _ in range(nxt(5))] if names else []
        out.append(D('d%d' % d, prims, rels))
    return out


def test_the_rules_hold_on_many_domains():
    for seed in range(400):
        doms = _some_domains(seed)
        threshold = (0.0, 0.1, 0.3, 0.5)[seed % 4]
        cap = (1, 2, 5, 50)[seed // 4 % 4]
        s = syn(*doms, similarity_threshold=threshold, novelty_threshold=(0.2, 0.75)[seed % 2], max_abstractions=cap)
        snap = s.synthesize()
        kept = {d.id: d for d in (s.add_domain(d) for d in doms)}
        for iso in snap.isomorphisms:
            a, b = kept[iso.domain_a], kept[iso.domain_b]
            left = [m.primitive_a for m in iso.mappings]
            right = [m.primitive_b for m in iso.mappings]
            # synthesizer_mapping_one_to_one_left, _right, synthesizer_mapping_within
            assert len(set(left)) == len(left) and len(set(right)) == len(right)
            assert set(left) <= {p.name for p in a.primitives} and set(right) <= {p.name for p in b.primitives}
            assert all(0 < m.structural_similarity <= 1 and m.structural_similarity >= threshold for m in iso.mappings)
            # synthesizer_mapped_or_gap, synthesizer_gap_exact
            gaps_a = [g.analogous_concept for g in snap.gaps if (g.source_domain, g.target_domain) == (a.id, b.id)]
            gaps_b = [g.analogous_concept for g in snap.gaps if (g.source_domain, g.target_domain) == (b.id, a.id)]
            assert sorted(left + gaps_a) == sorted(p.name for p in a.primitives)
            assert sorted(right + gaps_b) == sorted(p.name for p in b.primitives)
            # synthesizer_leftovers_cannot_pair: the two leftovers alone would not be mapped either
            for ga in gaps_a:
                for gb in gaps_b:
                    only_a = Domain(a.id, a.name, tuple(p for p in a.primitives if p.name == ga), ())
                    only_b = Domain(b.id, b.name, tuple(p for p in b.primitives if p.name == gb), ())
                    pa, pb = only_a.primitives[0], only_b.primitives[0]
                    k = _mod._similarity(pa, pb, _mod._signatures(a)[ga], _mod._signatures(b)[gb])
                    assert k == 0 or k / 1000 < threshold
            # synthesizer_exact_is_isomorphism
            if iso.exact:
                to_b = dict(zip(left, right))
                rels_a = {(r.source, r.target, r.kind) for r in a.relationships}
                rels_b = {(r.source, r.target, r.kind) for r in b.relationships}
                assert not gaps_a and not gaps_b
                assert {(to_b[s_], to_b[t], k) for s_, t, k in rels_a} == rels_b
        # synthesizer_abstractions_ranked, _capped, synthesizer_kept_is_novel_candidate, synthesizer_most_novel_kept
        novelty = [q.novelty for q in snap.abstractions]
        assert novelty == sorted(novelty, reverse=True) and len(novelty) <= cap
        assert all(n >= (0.2, 0.75)[seed % 2] for n in novelty)
        everything = syn(*doms, similarity_threshold=threshold, novelty_threshold=(0.2, 0.75)[seed % 2], max_abstractions=10 ** 6).generate_abstractions()
        assert list(snap.abstractions) == everything[:cap]
        # synthesizer_scores_in_range
        assert all(0 <= v <= 1 for q in everything for v in (q.novelty, q.utility, q.feasibility))
