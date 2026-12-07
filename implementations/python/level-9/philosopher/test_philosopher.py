"""Tests for philosopher -- Level 9 Primitive.

Rewritten 8 Dec 2026 with the module: the 25 tests before were of the design before (a `dependents`
field kept by the caller, questions that pile up, proposals with statuses any call could
overwrite). These follow the rules proved in Lean on a model (Level9.lean, philosopher_*) and the
TypeScript and Go tests. A test whose comment says "until 8 Dec 2026" fails on the code before.
"""

from __future__ import annotations

import importlib.util
import os
import random
import subprocess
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
philosopher_fn = _mod.philosopher


# -- Helpers -----------------------------------------------------------------

def P(name, level=0, *deps, essential=False):
    return _mod.SystemPrimitive(name, level, depends_on=tuple(deps), essential=essential)


def R(name, *applies):
    return _mod.SystemRule(name, '', tuple(applies))


def system(prims, rules=()):
    return _mod.SystemDescription('s', tuple(prims), tuple(rules))


def phil(prims, rules=(), **config):
    ph = Philosopher(PhilosopherConfig(**config))
    ph.load_system(system(prims, rules))
    return ph


def change(kind, target, other='', to_level=0):
    return _mod.Change(kind, target, other, to_level)


def sample():
    return [
        P('identity', 0, essential=True),
        P('compose', 0),
        P('pipe', 1, 'identity', 'compose'),
        P('map', 1, 'identity', 'compose'),
        P('filter', 1, 'identity'),
        P('router', 2, 'pipe'),
        P('pipeline', 2, 'map'),
        P('orphan', 3),
    ]


def sample_rules():
    return (R('no-orphans', 'orphan'), R('valid-deps', 'ghost'))


def impact(sim):
    return sim.impact.value


# -- Loading -----------------------------------------------------------------

class TestLoading:
    def test_factory_and_initial_status(self):
        ph = philosopher_fn()
        assert isinstance(ph, Philosopher)
        s = ph.status()
        assert (s.system_loaded, s.system_name, s.primitives, s.questions, s.simulations, s.proposals) == (False, '', 0, 0, 0, 0)

    def test_load_counts_and_event(self):
        ph = Philosopher()
        seen = []
        ph.on('system:loaded', seen.append)
        ph.load_system(system(sample(), sample_rules()))
        s = ph.status()
        assert (s.system_loaded, s.system_name, s.primitives, s.rules) == (True, 's', 8, 2)
        assert seen == [{'name': 's', 'primitives': 8, 'rules': 2}]

    def test_nothing_works_before_a_system_is_loaded(self):
        ph = Philosopher()
        for call in (ph.generate_questions, lambda: ph.simulate_removal('a'), lambda: ph.simulate_merge('a', 'b'),
                     lambda: ph.simulate_restructure('a', 1), lambda: ph.propose('t', [change('removal', 'a')])):
            with pytest.raises(RuntimeError):
                call()
        # until 8 Dec 2026 propose() worked with no system and kept a proposal
        assert ph.status().proposals == 0

    def test_empty_names_are_refused(self):
        ph = Philosopher()
        for bad in (_mod.SystemDescription(''), _mod.SystemDescription('   '), None, system([P('')]), system([P('  ')])):
            with pytest.raises(ValueError):
                ph.load_system(bad)
        assert ph.status().system_loaded is False

    def test_two_primitives_of_one_name_are_refused(self):
        # until 8 Dec 2026 both were loaded, and which of the two a call met was not said
        ph = phil([P('a')])
        with pytest.raises(ValueError):
            ph.load_system(_mod.SystemDescription('other', (P('a', 0), P('a', 3, 'zz'))))
        assert ph.status().system_name == 's'   # the system before is still the one loaded

    def test_a_level_that_is_no_whole_number_is_refused(self):
        ph = Philosopher()
        for level in (-1, 1.5, True, '2', None, float('nan')):
            with pytest.raises(ValueError):
                ph.load_system(system([P('a', level)]))

    def test_a_reload_replaces_the_system(self):
        ph = phil([P('a'), P('b', 1, 'a')])
        ph.load_system(system([P('c')]))
        with pytest.raises(ValueError):
            ph.simulate_removal('a')
        assert ph.simulate_removal('c').affected == ()

    def test_the_philosopher_keeps_its_own_copy(self):
        prims = [P('a'), P('b', 1, 'a')]
        desc = _mod.SystemDescription('s', prims)   # a list the caller still holds
        ph = Philosopher()
        ph.load_system(desc)
        prims.pop()
        assert ph.simulate_removal('a').affected == ('b',)


# -- Removal -----------------------------------------------------------------

class TestRemoval:
    def test_removal_follows_the_dependents_nearest_first(self):
        ph = phil(sample())
        sim = ph.simulate_removal('identity')
        assert sim.kind.value == 'removal' and sim.target == 'identity'
        assert sim.affected == ('pipe', 'map', 'filter', 'router', 'pipeline')
        assert (sim.cascade_depth, sim.broken_dependencies) == (2, 3)
        assert impact(sim) == 'critical'   # 5 of 8

    def test_a_leaf_removal_affects_nothing(self):
        sim = phil(sample()).simulate_removal('orphan')
        assert (sim.affected, sim.cascade_depth, sim.broken_dependencies, impact(sim)) == ((), 0, 0, 'none')

    def test_unknown_primitive_is_refused_and_nothing_is_kept(self):
        ph = phil(sample())
        with pytest.raises(ValueError):
            ph.simulate_removal('ghost')
        assert ph.simulations() == []

    def test_the_cascade_stops_at_the_depth(self):
        chain = [P('n0')] + [P('n%d' % i, i, 'n%d' % (i - 1)) for i in range(1, 9)]
        assert phil(chain).simulate_removal('n0').affected == ('n1', 'n2', 'n3', 'n4', 'n5')   # default 5
        sim = phil(chain, max_simulation_depth=2).simulate_removal('n0')
        assert (sim.affected, sim.cascade_depth) == (('n1', 'n2'), 2)
        assert phil(chain, max_simulation_depth=50).simulate_removal('n0').cascade_depth == 8

    def test_a_depth_that_is_no_whole_number_of_1_or_more_counts_as_5(self):
        chain = [P('n0')] + [P('n%d' % i, i, 'n%d' % (i - 1)) for i in range(1, 9)]
        for bad in (0, -3, 2.5, True, None, 'x'):
            assert phil(chain, max_simulation_depth=bad).simulate_removal('n0').cascade_depth == 5

    def test_the_target_is_never_among_the_affected(self):
        ph = phil([P('a', 0, 'b', 'a'), P('b', 0, 'a'), P('c', 1, 'b')])
        assert ph.simulate_removal('a').affected == ('b', 'c')
        assert ph.simulate_removal('b').affected == ('a', 'c')

    def test_the_order_of_a_cascade_is_the_order_of_the_system(self):
        # until 8 Dec 2026 the order came from a set of strings: it changed from one run to the next
        code = ("import importlib.util,sys\n"
                "s=importlib.util.spec_from_file_location('m',sys.argv[1]);m=importlib.util.module_from_spec(s)\n"
                "sys.modules['m']=m;s.loader.exec_module(m)\n"
                "P=m.SystemPrimitive\n"
                "try:\n"
                "    prims=tuple([P('root',0)]+[P('n%d'%i,1,depends_on=('root',)) for i in range(8)])\n"
                "except TypeError:\n"
                "    prims=tuple([P('root',0)]+[P('n%d'%i,1,dependencies=('root',)) for i in range(8)])\n"
                "p=m.Philosopher();p.load_system(m.SystemDescription('s',prims))\n"
                "r=p.simulate_removal('root')\n"
                "print(list(getattr(r,'affected',None) or [e.primitive for e in r.effects]))\n")
        outs = set()
        for seed in ('0', '1', '2', '3'):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            outs.add(subprocess.run([sys.executable, '-c', code, os.path.join(_here, '__init__.py')],
                                    env=env, capture_output=True, text=True, check=True).stdout)
        assert outs == {str(['n%d' % i for i in range(8)]) + '\n'}

    def test_impact_lines(self):
        level = lambda a, n: _mod.impact_level(a, n).value  # noqa: E731
        assert [level(a, 10) for a in range(0, 10)] == ['none', 'medium', 'medium', 'high', 'high', 'high', 'critical', 'critical', 'critical', 'critical']
        assert level(1, 11) == 'low' and level(1, 10) == 'medium' and level(3, 10) == 'high' and level(6, 10) == 'critical'
        assert level(0, 0) == 'none' and level(1, 2) == 'high'


# -- Merge -------------------------------------------------------------------

class TestMerge:
    def test_merge_names_who_refers_to_the_two_and_what_the_merged_one_depends_on(self):
        ph = phil(sample())
        sim = ph.simulate_merge('pipe', 'map')
        assert sim.kind.value == 'merge' and (sim.target, sim.other, sim.merged_name) == ('pipe', 'map', 'pipe-map')
        assert sim.affected == ('router', 'pipeline')
        assert sim.depends_on == ('identity', 'compose')
        assert sim.eliminated_dependencies == 0
        assert impact(sim) == 'medium'   # 2 of 8

    def test_merge_touches_those_that_refer_to_the_two_and_no_others(self):
        # until 8 Dec 2026 every primitive down the cascade was said to "reference a or b", and b itself was among them
        ph = phil([P('a'), P('b', 1, 'a'), P('c', 2, 'b'), P('d', 3, 'c')])
        sim = ph.simulate_merge('a', 'b')
        assert sim.affected == ('c',)
        assert sim.depends_on == () and sim.eliminated_dependencies == 1

    def test_merge_is_the_same_whichever_is_named_first(self):
        ph = phil(sample() + [P('x', 2, 'pipe', 'map', 'orphan')])
        ab, ba = ph.simulate_merge('pipe', 'x'), ph.simulate_merge('x', 'pipe')
        assert ab.affected == ba.affected and set(ab.depends_on) == set(ba.depends_on)
        assert ab.eliminated_dependencies == ba.eliminated_dependencies == 1
        assert 'pipe' not in ab.depends_on and 'x' not in ab.depends_on

    def test_merge_with_itself_or_with_an_unknown_is_refused(self):
        # until 8 Dec 2026 a primitive could be merged with itself
        ph = phil(sample())
        for a, b in (('pipe', 'pipe'), ('pipe', 'ghost'), ('ghost', 'pipe')):
            with pytest.raises(ValueError):
                ph.simulate_merge(a, b)
        assert ph.simulations() == []


# -- Restructure -------------------------------------------------------------

class TestRestructure:
    def test_a_move_names_the_dependents_it_would_not_be_below(self):
        # until 8 Dec 2026 the dependents came from a field the caller had to keep in step with the
        # dependencies: with the field empty, moving a above b (which depends on a) broke nothing
        ph = phil([P('a', 0), P('b', 1, 'a')])
        sim = ph.simulate_restructure('a', 5)
        assert sim.affected == ('b',) and impact(sim) == 'high'
        assert (sim.from_level, sim.to_level) == (0, 5)

    def test_a_move_names_the_dependencies_it_would_not_be_above(self):
        ph = phil(sample())
        sim = ph.simulate_restructure('router', 1)
        assert sim.affected == ('pipe',) and impact(sim) == 'high'
        assert ph.simulate_restructure('pipe', 1).affected == ()
        assert ph.simulate_restructure('pipe', 0).affected == ('identity', 'compose')
        assert ph.simulate_restructure('pipe', 2).affected == ('router',)

    def test_a_clean_move_is_low_and_no_move_is_none(self):
        ph = phil(sample())
        assert impact(ph.simulate_restructure('orphan', 0)) == 'low'
        assert impact(ph.simulate_restructure('orphan', 3)) == 'none'

    def test_a_move_lists_the_rules_about_the_primitive(self):
        ph = phil(sample(), sample_rules())
        assert ph.simulate_restructure('orphan', 1).rules == ('no-orphans',)
        assert ph.simulate_restructure('pipe', 1).rules == ()

    def test_a_level_that_is_no_whole_number_is_refused(self):
        # until 8 Dec 2026 a primitive could be moved to level -3
        ph = phil(sample())
        for level in (-3, 1.5, True, None, 'x', float('nan')):
            with pytest.raises(ValueError):
                ph.simulate_restructure('pipe', level)
        with pytest.raises(ValueError):
            ph.simulate_restructure('ghost', 1)
        assert ph.simulations() == []


# -- Questions ---------------------------------------------------------------

class TestQuestions:
    def test_the_kinds_of_question(self):
        ph = phil(sample() + [P('lost', 2, 'ghost')], sample_rules(), max_questions=50)
        qs = ph.generate_questions()
        by = lambda kind: [(q.target, q.other, q.weight) for q in qs if q.kind.value == kind]  # noqa: E731
        assert by('foundation') == [('identity', '', 5), ('compose', '', 4), ('pipe', '', 1), ('map', '', 1)]
        assert by('necessity') == [('filter', '', 1), ('router', '', 1), ('pipeline', '', 1), ('orphan', '', 1), ('lost', '', 1)]
        assert by('redundancy') == [('pipe', 'map', 2)]
        assert by('missing') == [('lost', 'ghost', 1)]
        assert by('coherence') == [('valid-deps', 'ghost', 1)]
        said = [q.text for q in qs]
        for text in (
            'What would break if identity were removed? 5 of 9 primitives rest on it.',
            'Are pipe and map redundant? They share 2 dependencies.',
            'Is filter necessary? Nothing depends on it.',
            'lost depends on ghost, which is not in the system.',
            'Rule "valid-deps" applies to ghost, which is not in the system.',
        ):
            assert text in said   # the same words in every language

    def test_the_questions_come_heaviest_first_and_within_the_budget(self):
        # until 8 Dec 2026 there was no budget: 41 primitives gave 81 questions
        big = [P('r')] + [P('n%d' % i, 1, 'r') for i in range(40)]
        qs = phil(big).generate_questions()
        assert len(qs) == 10
        assert (qs[0].kind.value, qs[0].target, qs[0].weight) == ('foundation', 'r', 40)
        assert [q.weight for q in qs] == sorted((q.weight for q in qs), reverse=True)
        assert len(phil(big, max_questions=3).generate_questions()) == 3
        assert len(phil(big, max_questions=0).generate_questions()) == 10   # not a budget: the default

    def test_questions_of_one_weight_keep_their_order(self):
        qs = phil(sample(), max_questions=4).generate_questions()
        assert [(q.kind.value, q.target) for q in qs] == [
            ('foundation', 'identity'), ('foundation', 'compose'), ('redundancy', 'pipe'), ('foundation', 'pipe')]

    def test_asking_twice_does_not_pile_the_questions_up(self):
        # until 8 Dec 2026 questions() held every question of every call, and a pair was asked
        # about twice, once from each side
        ph = phil([P('x'), P('y'), P('a', 1, 'x', 'y'), P('b', 1, 'x', 'y')])
        first = ph.generate_questions()
        ph.generate_questions()
        assert ph.questions() == first
        assert [(q.target, q.other) for q in first if q.kind.value == 'redundancy'] == [('a', 'b')]

    def test_an_essential_primitive_is_not_asked_whether_it_is_necessary(self):
        qs = phil([P('a', essential=True), P('b')]).generate_questions()
        assert [(q.kind.value, q.target) for q in qs] == [('necessity', 'b')]

    def test_a_missing_dependency_weighs_what_rests_on_it(self):
        qs = phil([P('a', 0, 'ghost', 'ghost'), P('b', 1, 'a'), P('c', 2, 'b')]).generate_questions()
        assert [(q.kind.value, q.target, q.other, q.weight) for q in qs][:2] == [('missing', 'a', 'ghost', 3), ('foundation', 'a', '', 2)]

    def test_question_events(self):
        ph = phil(sample())
        seen = []
        ph.on('question:generated', seen.append)
        qs = ph.generate_questions()
        assert [e['text'] for e in seen] == [q.text for q in qs]


# -- Proposals ---------------------------------------------------------------

class TestProposals:
    def test_a_proposal_is_as_bad_as_its_worst_change(self):
        ph = phil(sample())
        p = ph.propose('tidy', [change('removal', 'orphan'), change('merge', 'pipe', 'map'), change('restructure', 'orphan', to_level=0)])
        assert p.id == 'proposal-1' and p.title == 'tidy'
        assert [s.impact.value for s in p.simulations] == ['none', 'medium', 'low']
        assert p.impact.value == 'medium' and p.recommendation.value == 'defer'
        assert ph.simulations() == list(p.simulations) and ph.proposals() == [p]
        assert ph.get_proposal('proposal-1') is p

    def test_the_recommendation_follows_the_impact(self):
        ph = phil(sample())
        assert ph.propose('a', [change('removal', 'orphan')]).recommendation.value == 'proceed'
        assert ph.propose('b', [change('restructure', 'orphan', to_level=1)]).recommendation.value == 'proceed'
        assert ph.propose('c', [change('merge', 'pipe', 'map')]).recommendation.value == 'defer'
        assert ph.propose('d', [change('restructure', 'router', to_level=0)]).recommendation.value == 'reject'
        assert ph.propose('e', [change('removal', 'identity')]).recommendation.value == 'reject'
        assert [p.id for p in ph.proposals()] == ['proposal-%d' % i for i in range(1, 6)]
        rec = lambda i: _mod.recommend(_mod.ImpactLevel(i)).value  # noqa: E731
        assert [rec(i) for i in ('none', 'low', 'medium', 'high', 'critical')] == ['proceed', 'proceed', 'defer', 'reject', 'reject']

    def test_a_proposal_that_cannot_be_made_keeps_nothing(self):
        ph = phil(sample())
        bad = ([], [change('removal', 'orphan'), change('removal', 'ghost')], [change('merge', 'pipe', 'pipe')],
               [change('restructure', 'pipe', to_level=-1)], [change('rename', 'pipe')])
        for changes in bad:
            with pytest.raises(ValueError):
                ph.propose('t', changes)
        for title in ('', '   ', None):
            with pytest.raises(ValueError):
                ph.propose(title, [change('removal', 'orphan')])
        with pytest.raises(KeyError):
            ph.get_proposal('proposal-1')
        assert ph.simulations() == [] and ph.proposals() == []

    def test_proposals_are_numbered_in_each_philosopher(self):
        # until 8 Dec 2026 the number was shared by every philosopher of the process
        a, b = phil(sample()), phil(sample())
        a.propose('t', [change('removal', 'orphan')])
        assert b.propose('t', [change('removal', 'orphan')]).id == 'proposal-1'

    def test_a_proposal_cannot_be_overwritten(self):
        # until 8 Dec 2026 a proposal had a status any call could set: accepted, then rejected, then analyzed
        ph = phil(sample())
        p = ph.propose('t', [change('removal', 'orphan')])
        with pytest.raises(AttributeError):
            p.recommendation = _mod.Recommendation.REJECT
        assert not hasattr(ph, 'reject_proposal') and not hasattr(ph, 'accept_proposal')

    def test_proposal_events(self):
        ph = phil(sample())
        seen = []
        ph.on('simulation:complete', lambda e: seen.append(('sim', e['kind'], e['impact'])))
        ph.on('proposal:created', lambda e: seen.append(('prop', e['id'], e['recommendation'])))
        ph.propose('t', [change('removal', 'orphan'), change(_mod.SimulationKind.MERGE, 'pipe', 'map')])
        assert seen == [('sim', 'removal', 'none'), ('sim', 'merge', 'medium'), ('prop', 'proposal-1', 'defer')]


# -- Lifecycle ---------------------------------------------------------------

class TestLifecycle:
    def test_destroy_forgets_everything(self):
        # until 8 Dec 2026 there was no destroy()
        ph = phil(sample())
        calls = []
        ph.on('simulation:complete', calls.append)
        ph.generate_questions()
        ph.simulate_removal('identity')
        ph.propose('t', [change('removal', 'orphan')])
        ph.destroy()
        s = ph.status()
        assert (s.system_loaded, s.questions, s.simulations, s.proposals) == (False, 0, 0, 0)
        with pytest.raises(RuntimeError):
            ph.simulate_removal('identity')
        ph.load_system(system(sample()))
        ph.simulate_removal('identity')
        assert len(calls) == 2   # the listener is gone
        assert ph.propose('t', [change('removal', 'orphan')]).id == 'proposal-2'   # a number is not used twice

    def test_unsubscribe(self):
        ph = phil(sample())
        calls = []
        off = ph.on('simulation:complete', calls.append)
        ph.simulate_removal('identity')
        off()
        ph.simulate_removal('compose')
        assert len(calls) == 1


# -- The rules, on random systems -------------------------------------------

def _random_system(rng):
    n = rng.randint(0, 9)
    names = ['p%d' % i for i in range(n)]
    prims = []
    for name in names:
        deps = [rng.choice(names + ['ghost']) for _ in range(rng.choice([0, 1, 1, 2, 3]))]
        prims.append(P(name, rng.randrange(0, 4), *deps, essential=rng.random() < 0.2))
    return prims


def test_the_rules_hold_on_random_systems():
    rng = random.Random(9)
    order = [i.value for i in _mod.ImpactLevel]
    for _ in range(400):
        prims = _random_system(rng)
        depth = rng.choice([1, 2, 5])
        ph = phil(prims, [R('r', 'p0', 'ghost')], max_simulation_depth=depth, max_questions=rng.choice([1, 3, 10]))
        deps = {p.name: set(p.depends_on) for p in prims}
        for p in prims:
            t = p.name
            sim = ph.simulate_removal(t)
            got = set(sim.affected)
            # philosopher_cascade_without_target, _sound, _direct, _depth_bounded, _complete, _impact_none_iff
            assert t not in got and len(got) == len(sim.affected)
            assert all(deps[x] & (got | {t}) for x in got)
            assert all(q.name in got for q in prims if t in deps[q.name] and q.name != t)
            assert sim.cascade_depth <= depth
            if sim.cascade_depth < depth:
                assert all(q.name in got or q.name == t for q in prims if deps[q.name] & (got | {t}))
            assert (impact(sim) == 'none') == (not got)
            # philosopher_restructure_exact
            lvl = rng.randrange(0, 4)
            mv = ph.simulate_restructure(t, lvl)
            want = [q.name for q in prims if q.name != t and ((q.name in deps[t] and q.level >= lvl) or (t in deps[q.name] and q.level <= lvl))]
            assert list(mv.affected) == want
            assert impact(mv) == ('high' if want else 'low' if lvl != p.level else 'none')
        if len(prims) >= 2:
            a, b = rng.sample([p.name for p in prims], 2)
            m = ph.simulate_merge(a, b)
            # philosopher_merge_affected_exact, _deps_exact
            assert list(m.affected) == [q.name for q in prims if q.name not in (a, b) and deps[q.name] & {a, b}]
            assert set(m.depends_on) == (deps[a] | deps[b]) - {a, b} and len(set(m.depends_on)) == len(m.depends_on)
        # philosopher_questions_budget, _ranked, _are_candidates, _keep_heaviest, _candidates_weigh
        cands = _mod.candidate_questions(system(prims, [R('r', 'p0', 'ghost')]), depth)
        asked = ph.generate_questions()
        assert len(asked) == min(len(cands), ph._budget())
        assert all(a.weight >= b.weight for a, b in zip(asked, asked[1:]))
        assert all(q in cands and q.weight >= 1 for q in asked)
        if asked:
            assert all(c.weight <= asked[-1].weight for c in cands if c not in asked)
        # philosopher_worst_is_upper, _worst_is_one, _proceed_iff, _reject_iff
        sims = ph.simulations()
        if sims:
            picked = [rng.choice(sims) for _ in range(rng.randint(1, 4))]
            worst = _mod.worst_impact([s.impact for s in picked])
            ranks = [order.index(s.impact.value) for s in picked]
            assert order.index(worst.value) == max(ranks)
            assert (_mod.recommend(worst).value == 'proceed') == all(r <= 1 for r in ranks)
            assert (_mod.recommend(worst).value == 'reject') == any(r >= 3 for r in ranks)
