"""Tests for empathy -- Level 10 Primitive.

Rewritten 7 Dec 2026 with the brick: the 34 tests before were of the earlier design (one user fed
with signals, whose expertise and sentiment the caller set by hand), which the spec does not ask
for. These follow the design the three languages share and the rules proved in Lean on a model
(Level10.lean, `empathy_*`)."""

from __future__ import annotations

import importlib.util
import os
import random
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
_mod = _load_module('test_l10_empathy', os.path.join(_here, '__init__.py'))

Empathy = _mod.Empathy
EmpathyConfig = _mod.EmpathyConfig
Query = _mod.QueryInteraction
Nav = _mod.NavigationInteraction
Err = _mod.ErrorInteraction
Feedback = _mod.FeedbackInteraction
infer_expertise = _mod.infer_expertise
needs_of = _mod.needs_of
priority_of = _mod.priority_of

_clock = [1000.0]


def tick() -> float:
    _clock[0] += 1
    return _clock[0]


def q(user: str, complexity: str = 'moderate', content: str = 'query', ts=None) -> Query:
    return Query(user, tick() if ts is None else ts, content, complexity)


def nav(user: str, target: str, ts=None) -> Nav:
    return Nav(user, tick() if ts is None else ts, '/', target, 500.0)


def err(user: str, error_type: str, ts=None) -> Err:
    return Err(user, tick() if ts is None else ts, error_type, 'ctx', False)


def fb(user: str, sentiment: str, content: str = 'feedback', ts=None) -> Feedback:
    return Feedback(user, tick() if ts is None else ts, sentiment, content)


def engine(threshold: int = 1, **kw) -> Empathy:
    return Empathy(EmpathyConfig(profile_threshold=threshold, **kw))


def troubled(user: str):
    """A medium frustration (three of one error) and a high one (three negative feedbacks)."""
    return [err(user, 'crash'), err(user, 'crash'), err(user, 'crash'),
            fb(user, 'negative', 'bad'), fb(user, 'negative', 'worse'), fb(user, 'negative', 'worst')]


# -- Creation and observation ---------------------------------------------------

def test_factory_and_clean_status():
    e = _mod.empathy()
    s = e.status()
    assert (s.users_tracked, s.total_interactions, s.profiles_built) == (0, 0, 0)
    assert (s.needs_anticipated, s.recommendations_generated) == (0, 0)
    assert e.profiles() == []


def test_observe_keeps_interactions_by_user():
    e = Empathy()
    e.observe(q('ana', 'simple'))
    e.observe(nav('ana', '/docs'))
    e.observe(q('ben'))
    assert len(e.interactions('ana')) == 2 and len(e.interactions('ben')) == 1
    assert e.interactions('nobody') == []
    assert e.status().users_tracked == 2 and e.status().total_interactions == 3


@pytest.mark.parametrize('bad', [
    lambda: Query('', 1.0, 'q', 'simple'),
    lambda: Query(' \t\n', 1.0, 'q', 'simple'),
    lambda: Query(7, 1.0, 'q', 'simple'),
    lambda: Query('ana', 1.0, 'q', 'simple', kind='search'),
    lambda: Query('ana', 1.0, 'q', 'hard'),
    lambda: Feedback('ana', 1.0, 'angry', 'f'),
    lambda: Err('ana', float('nan'), 't'),
    lambda: Err('ana', float('inf'), 't'),
    lambda: Err('ana', '12', 't'),
    lambda: Err('ana', True, 't'),
    lambda: None,
    lambda: {'kind': 'query', 'user_id': 'ana'},
])
def test_an_interaction_that_is_not_well_formed_is_refused_and_nothing_is_kept(bad):
    e = engine()
    heard = []
    e.on('interaction:observed', heard.append)
    with pytest.raises(ValueError):
        e.observe(bad())
    assert e.status().users_tracked == 0 and e.status().total_interactions == 0 and heard == []


def test_a_whole_number_of_any_size_is_a_time():
    e = engine()
    e.observe(q('ana', ts=10 ** 400))
    assert e.build_profile('ana').last_seen == 10 ** 400


def test_no_more_interactions_are_kept_than_the_depth_and_they_are_the_newest():
    e = engine(profile_depth=3)
    for i in range(5):
        e.observe(q('ana', 'simple', 'q%d' % i))
    e.observe(q('ben'))
    assert [i.content for i in e.interactions('ana')] == ['q2', 'q3', 'q4']
    assert e.build_profile('ana').interaction_count == 3
    assert len(e.interactions('ben')) == 1


def test_interactions_gives_a_new_list_each_call():
    e = engine()
    e.observe(q('ana'))
    e.interactions('ana').clear()
    assert len(e.interactions('ana')) == 1


# -- Profile -----------------------------------------------------------------

def test_no_profile_below_the_threshold():
    e = engine(threshold=5)
    for _ in range(4):
        e.observe(q('ana'))
    assert e.profile('ana') is None and e.status().profiles_built == 0
    with pytest.raises(ValueError):
        e.build_profile('ana')
    with pytest.raises(ValueError):
        e.anticipate_needs('ana')
    e.observe(q('ana'))
    assert e.build_profile('ana').interaction_count == 5 and e.status().profiles_built == 1


def test_unknown_user_has_no_profile():
    e = Empathy()
    assert e.profile('nobody') is None
    for call in (e.build_profile, e.anticipate_needs, e.generate_recommendations):
        with pytest.raises(KeyError):
            call('nobody')


def test_the_profile_follows_what_is_observed():
    e = engine(threshold=3)
    for i in (err('ana', 'syntax'), err('ana', 'syntax'), q('ana', 'simple')):
        e.observe(i)
    assert e.profile('ana').expertise == 'novice'
    for _ in range(20):
        e.observe(q('ana', 'complex'))
    assert e.profile('ana').expertise == 'expert' and e.profile('ana').interaction_count == 23
    assert not any(n.kind == 'guidance' for n in e.anticipate_needs('ana'))


def test_first_and_last_seen_are_the_earliest_and_latest_times():
    e = engine()
    for ts in (50, 90, 20):
        e.observe(q('ana', ts=ts))
    p = e.build_profile('ana')
    assert (p.first_seen, p.last_seen) == (20, 90)


def test_profiles_come_the_user_seen_last_first_and_equals_as_first_seen():
    e = engine()
    e.observe(q('early', ts=100))
    e.observe(q('late', ts=300))
    e.observe(q('middle', ts=200))
    e.observe(q('also-late', ts=300))
    assert [p.user_id for p in e.profiles()] == ['late', 'also-late', 'middle', 'early']
    e.observe(q('early', ts=400))
    assert e.profiles()[0].user_id == 'early'


def test_a_profile_cannot_be_changed():
    e = engine()
    e.observe(q('ana'))
    p = e.build_profile('ana')
    with pytest.raises(AttributeError):
        p.expertise = 'expert'
    assert isinstance(p.preferences, tuple) and isinstance(p.goals, tuple) and isinstance(p.frustrations, tuple)


# -- Expertise ---------------------------------------------------------------

def test_expertise_from_queries_and_errors():
    assert infer_expertise([q('u', 'complex')] * 5) == 'expert'
    assert infer_expertise([q('u', 'complex'), q('u', 'simple')]) == 'advanced'
    assert infer_expertise([q('u', 'simple'), err('u', 'a'), err('u', 'a'), err('u', 'b'), q('u', 'simple')]) == 'novice'
    assert infer_expertise([q('u', 'simple')] * 3) == 'intermediate'


def test_without_a_complex_query_nobody_is_advanced():
    assert infer_expertise([nav('u', '/a'), nav('u', '/b'), nav('u', '/c')]) == 'intermediate'
    assert infer_expertise([q('u', 'moderate'), q('u', 'moderate')]) == 'intermediate'
    assert infer_expertise([fb('u', 'positive')]) == 'intermediate'


def test_the_lines_are_drawn_with_whole_numbers():
    def ten(errors):
        return [err('u', 'x')] * errors + [q('u', 'complex')] * (10 - errors)
    assert [infer_expertise(ten(n)) for n in (0, 1, 2, 4, 5)] == ['expert', 'advanced', 'intermediate', 'intermediate', 'novice']


# -- Preferences and goals -----------------------------------------------------

def test_preferences_and_goals():
    e = engine()
    for i in (nav('u', '/docs'), nav('u', '/api'), nav('u', '/docs'), nav('u', '/blog'),
              q('u', 'moderate'), q('u', 'complex'), q('u', 'complex'), q('u', 'moderate')):
        e.observe(i)
    p = e.build_profile('u')
    navs = [x for x in p.preferences if x.category == 'navigation']
    assert [(x.value, x.observed_count, x.confidence) for x in navs] == [('/docs', 2, 0.5)]
    cx = [x for x in p.preferences if x.category == 'query-complexity']
    assert [(x.value, x.observed_count, x.confidence) for x in cx] == [('moderate', 2, 0.5)]
    assert [g.id for g in p.goals] == ['goal:explore', 'goal:learn']
    assert p.goals[0].description == 'Exploring multiple areas: /docs, /api, /blog'
    assert (p.goals[0].progress, p.goals[0].related_interactions) == (0.6, 4)
    assert (p.goals[1].progress, p.goals[1].related_interactions) == (0.4, 2)
    assert e.build_profile('u') == p


def test_progress_stops_at_one():
    e = engine()
    for k in range(8):
        e.observe(nav('u', '/d%d' % k))
        e.observe(q('u', 'complex'))
    assert [g.progress for g in e.build_profile('u').goals] == [1.0, 1.0]


# -- Frustrations ------------------------------------------------------------

def test_frustrations():
    e = engine()
    for i in (err('u', 'crash', 70), err('u', 'once', 99), err('u', 'crash', 40),
              fb('u', 'negative', 'first', 80), fb('u', 'positive', 'nice', 95), fb('u', 'negative', 'second', 60)):
        e.observe(i)
    fs = e.build_profile('u').frustrations
    assert [f.id for f in fs] == ['frustration:error:crash', 'frustration:feedback']
    assert [(f.severity, f.occurrences, f.last_seen) for f in fs] == [('low', 2, 70), ('medium', 2, 80)]
    assert fs[0].description == 'Repeated crash errors (2 occurrences)'
    assert fs[1].description == 'Negative feedback: first'


def test_severity_grows_with_the_count():
    def sev(items):
        e = engine()
        for i in items:
            e.observe(i)
        return [f.severity for f in e.build_profile('u').frustrations]
    assert [sev([err('u', 'x')] * n) for n in (1, 2, 3, 4, 9)] == [[], ['low'], ['medium'], ['high'], ['high']]
    assert [sev([fb('u', 'negative')] * n) for n in (1, 2, 3, 7)] == [['low'], ['medium'], ['high'], ['high']]
    assert sev([fb('u', 'neutral'), fb('u', 'positive')]) == []


# -- Needs and recommendations ---------------------------------------------------

def test_needs_come_most_certain_first_and_equals_in_the_order_found():
    needs = needs_of('u', troubled('u'))
    assert [(n.kind, n.confidence) for n in needs] == [('guidance', 0.9), ('recovery', 0.9), ('recovery', 0.7)]
    assert needs[1].area.startswith('Negative feedback') and needs[2].area.startswith('Repeated crash')
    assert needs[1].reason == 'User frustrated by: ' + needs[1].area


def test_a_low_frustration_gets_no_need():
    assert needs_of('u', [err('u', 'x'), err('u', 'x'), q('u'), q('u'), q('u'), q('u'), fb('u', 'negative')]) == []


def test_advanced_and_simplification_needs():
    assert [n.kind for n in needs_of('u', [q('u', 'complex')] * 2)] == ['advanced']
    assert needs_of('u', [q('u', 'complex')]) == []
    assert [n.kind for n in needs_of('u', [q('u', 'simple')] * 3)] == ['simplification']
    assert needs_of('u', [q('u', 'simple')] * 2) == []


def test_recommendations_are_for_the_most_certain_needs():
    e = engine(max_recommendations=1)
    for i in troubled('u') + [q('u'), q('u'), q('u')]:
        e.observe(i)
    assert [n.confidence for n in e.anticipate_needs('u')] == [0.9, 0.7]
    recs = e.generate_recommendations('u')
    assert len(recs) == 1 and recs[0].priority == 'critical' and recs[0].need.area.startswith('Negative feedback')
    assert recs[0].title == 'Address user frustration' and recs[0].description == recs[0].need.reason
    assert recs[0].user_id == 'u'


def test_recommendation_ids_are_counted_from_one_in_each_engine():
    def make():
        e = engine()
        for i in troubled('u'):
            e.observe(i)
        return [r.id for r in e.generate_recommendations('u') + e.generate_recommendations('u')]
    assert make() == ['rec-%d' % k for k in range(1, 7)] == make()


@pytest.mark.parametrize('value', [0, -2, 1.5, float('nan'), '4', None, True])
def test_a_setting_that_is_not_a_whole_number_of_at_least_one_counts_as_the_default(value):
    e = Empathy(EmpathyConfig(profile_threshold=value, max_recommendations=value, profile_depth=value))
    for i in troubled('u')[:2]:
        e.observe(i)
    assert e.profile('u') is None            # threshold 3
    for i in troubled('u')[2:]:
        e.observe(i)
    assert len(e.generate_recommendations('u')) == 3 and len(e.interactions('u')) == 6


def test_priority_follows_confidence():
    assert [priority_of(c) for c in (0.9, 0.8, 0.7, 0.6, 0.5, 0.4)] == ['critical', 'high', 'high', 'medium', 'medium', 'low']


# -- Status, events, destroy -----------------------------------------------------

def test_status_counts():
    e = engine(threshold=2)
    for i in troubled('u') + [q('v')]:
        e.observe(i)
    e.anticipate_needs('u')
    e.generate_recommendations('u')
    s = e.status()
    assert (s.users_tracked, s.total_interactions, s.profiles_built) == (2, 7, 1)
    assert (s.needs_anticipated, s.recommendations_generated) == (6, 3)


def test_observe_emits_observed_then_updated_once_there_is_a_profile():
    e = engine(threshold=2)
    order, profiles = [], []
    e.on('interaction:observed', lambda d: order.append('observed'))
    e.on('profile:updated', lambda d: (order.append('updated'), profiles.append(d['profile'])))
    for _ in range(3):
        e.observe(q('ana'))
    assert order == ['observed', 'observed', 'updated', 'observed', 'updated']
    assert profiles[-1] == e.profile('ana')
    e.build_profile('ana')
    assert len(profiles) == 2


def test_needs_and_recommendations_are_emitted():
    e = engine(max_recommendations=1)
    needs, recs = [], []
    e.on('need:anticipated', lambda d: needs.append(d['need']))
    e.on('recommendation:generated', lambda d: recs.append(d['recommendation']))
    for i in troubled('u'):
        e.observe(i)
    got = e.generate_recommendations('u')
    assert len(needs) == 3 and recs == got


def test_unsubscribe():
    e = Empathy()
    heard = []
    unsub = e.on('interaction:observed', heard.append)
    e.observe(q('ana'))
    unsub()
    e.observe(q('ana'))
    assert len(heard) == 1


def test_destroy_forgets_everything_and_the_engine_can_be_used_again():
    e = engine()
    heard = []
    e.on('interaction:observed', heard.append)
    for i in troubled('u'):
        e.observe(i)
    e.generate_recommendations('u')
    heard.clear()
    e.destroy()
    e.destroy()
    s = e.status()
    assert (s.users_tracked, s.total_interactions, s.profiles_built, s.needs_anticipated, s.recommendations_generated) == (0, 0, 0, 0, 0)
    assert e.profiles() == [] and e.profile('u') is None
    for i in troubled('u'):
        e.observe(i)
    assert heard == [] and e.generate_recommendations('u')[0].id == 'rec-1'


# -- The rules proved in Lean, on random runs ------------------------------------

RANK = {'novice': 0, 'intermediate': 1, 'advanced': 2, 'expert': 3}


def _some(rng: random.Random, user: str):
    k = rng.randrange(8)
    ts = rng.randrange(50)
    if k < 3:
        return q(user, rng.choice(_mod.COMPLEXITIES), 'q', ts)
    if k < 5:
        return nav(user, '/d%d' % rng.randrange(5), ts)
    if k < 7:
        return err(user, 't%d' % rng.randrange(3), ts)
    return fb(user, rng.choice(_mod.SENTIMENTS), 'said', ts)


def test_the_rules_proved_in_lean_hold_on_random_runs():
    rng = random.Random(20261207)
    for _ in range(300):
        depth = rng.choice([1, 2, 3, 5, 8, 200])
        th = rng.randrange(1, 5)
        cap = rng.choice([1, 2, 10])
        e = Empathy(EmpathyConfig(profile_threshold=th, max_recommendations=cap, profile_depth=depth))
        users = ['a', 'b', 'c'][:rng.randrange(1, 4)]
        seen = {u: [] for u in users}
        for _ in range(rng.randrange(40)):
            u = rng.choice(users)
            before = {v: e.interactions(v) for v in users}
            x = _some(rng, u)
            e.observe(x)
            seen[u].append(x)
            # empathy_users_apart, empathy_observed_is_newest
            assert all(e.interactions(v) == before[v] for v in users if v != u)
            assert e.interactions(u)[-1] is x
        for u in users:
            kept = e.interactions(u)
            # empathy_kept_bounded, empathy_kept_are_newest
            assert len(kept) <= depth and kept == seen[u][max(0, len(seen[u]) - depth):]
            p = e.profile(u)
            # empathy_profiles_exact
            assert (p is not None) == (len(kept) >= th)
            if p is None:
                continue
            queries = [i for i in kept if i.kind == 'query']
            complex_n = sum(1 for i in queries if i.complexity == 'complex')
            simple = sum(1 for i in queries if i.complexity == 'simple')
            errors = [i for i in kept if i.kind == 'error']
            navs = [i for i in kept if i.kind == 'navigation']
            negative = [i for i in kept if i.kind == 'feedback' and i.sentiment == 'negative']
            # empathy_expert_iff, empathy_novice_iff, empathy_advanced_iff, empathy_no_complex_query_not_advanced
            expert = complex_n > simple and len(errors) * 10 < len(kept)
            assert (p.expertise == 'expert') == expert
            assert (p.expertise == 'novice') == (len(errors) * 5 > len(kept) * 2)
            assert (p.expertise == 'advanced') == (not expert and complex_n >= simple and complex_n > 0 and len(errors) * 5 < len(kept))
            assert complex_n > 0 or RANK[p.expertise] <= 1
            # empathy_navigation_preference_exact, _once, _confidence_bounded
            dests = [n.target for n in navs]
            nav_prefs = [x for x in p.preferences if x.category == 'navigation']
            assert sorted((x.value, x.observed_count) for x in nav_prefs) == sorted((d, dests.count(d)) for d in set(dests) if dests.count(d) >= 2)
            assert all(0 < x.confidence <= 1 and x.confidence == x.observed_count / len(navs) for x in nav_prefs)
            # empathy_complexity_none_iff, empathy_complexity_is_most_asked
            cx = [x for x in p.preferences if x.category == 'query-complexity']
            assert len(cx) == (1 if queries else 0)
            for x in cx:
                counts = [sum(1 for i in queries if i.complexity == c) for c in _mod.COMPLEXITIES]
                assert x.observed_count == max(counts) == sum(1 for i in queries if i.complexity == x.value)
                first = next(i.complexity for i in queries if sum(1 for j in queries if j.complexity == i.complexity) == max(counts))
                assert x.value == first
            # empathy_explore_goal_iff, empathy_learn_goal_iff, empathy_goal_progress_in_range
            ids = [g.id for g in p.goals]
            assert ('goal:explore' in ids) == (len(set(dests)) >= 3) and ('goal:learn' in ids) == (complex_n >= 2)
            assert all(0.4 <= g.progress <= 1 and g.progress * 5 <= g.related_interactions + 1e-9 for g in p.goals)
            # empathy_error_frustration_iff, _counts, empathy_feedback_frustration_iff, _counts, _one_per_source
            types = [x.error_type for x in errors]
            by_error = [f for f in p.frustrations if f.id != 'frustration:feedback']
            assert sorted((f.id, f.occurrences) for f in by_error) == sorted(('frustration:error:' + t, types.count(t)) for t in set(types) if types.count(t) >= 2)
            assert all(f.severity == ('high' if f.occurrences >= 4 else 'medium' if f.occurrences == 3 else 'low') for f in by_error)
            by_feedback = [f for f in p.frustrations if f.id == 'frustration:feedback']
            assert len(by_feedback) == (1 if negative else 0)
            assert all(f.occurrences == len(negative) and f.severity == ('high' if len(negative) >= 3 else 'medium' if len(negative) == 2 else 'low')
                       for f in by_feedback)
            # empathy_last_seen_is_upper, _is_one, empathy_first_seen_is_lower, empathy_frustration_seen_before_user
            assert p.last_seen == max(i.timestamp for i in kept) and p.first_seen == min(i.timestamp for i in kept)
            assert all(f.last_seen <= p.last_seen for f in p.frustrations)
            needs = e.anticipate_needs(u)
            # empathy_needs_ranked, empathy_confidence_in_range, empathy_priority_never_low
            assert all(a.confidence >= b.confidence for a, b in zip(needs, needs[1:]))
            assert all(0.6 <= n.confidence <= 0.9 and priority_of(n.confidence) != 'low' for n in needs)
            # empathy_guidance_iff_novice, empathy_advanced_need_iff, empathy_simplification_need_iff, _one_need_from_expertise
            kinds = [n.kind for n in needs]
            assert ('guidance' in kinds) == (p.expertise == 'novice')
            assert ('advanced' in kinds) == (RANK[p.expertise] >= 2 and complex_n >= 2)
            assert ('simplification' in kinds) == (p.expertise == 'intermediate' and simple >= 3)
            assert len([k for k in kinds if k != 'recovery']) <= 1
            # empathy_recovery_exact, empathy_recovery_confidence
            assert sorted((n.area, n.confidence) for n in needs if n.kind == 'recovery') == sorted(
                (f.description, 0.9 if f.severity == 'high' else 0.7) for f in p.frustrations if f.severity != 'low')
            recs = e.generate_recommendations(u)
            # empathy_recommendations_capped, _are_needs, _ranked, _keep_most_certain, _all_when_room
            assert [r.need for r in recs] == needs[:cap]
            assert all(r.need.confidence >= n.confidence for r in recs for n in needs[cap:])
            assert all(r.priority == priority_of(r.need.confidence) for r in recs)
        ps = e.profiles()
        # empathy_profiles_ranked, empathy_one_profile_per_user
        assert all(a.last_seen >= b.last_seen for a, b in zip(ps, ps[1:]))
        assert sorted(p.user_id for p in ps) == sorted(u for u in users if e.profile(u) is not None)
