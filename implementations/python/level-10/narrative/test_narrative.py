"""Tests for narrative -- Level 10 Primitive.

Rewritten 7 Dec 2026 with the brick: the 27 tests before were of another brick under the same name
(chapters opened and closed by hand, turning points, a tension that fell with the clock), which the
spec does not ask for. These follow the rules proved in Lean on a model (Level10.lean,
`narrative_*`). The three tests of the listeners are in test_unsubscribe.py, as before.
"""

import importlib.util
import math
import os
import sys

import pytest

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('narrative_under_test', os.path.join(_here, '__init__.py'))
nm = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = nm
_spec.loader.exec_module(nm)

Narrative = nm.Narrative
Config = nm.NarrativeConfig
Event = nm.ChronicleEvent


def milestone(id, t):
    return Event('milestone', id, t, 'Event %s' % id)


def shift(id, t):
    return Event('shift', id, t, 'Event %s' % id)


def ids_of(n):
    return [[e.id for e in c.events] for c in n.chapters()]


def with_events(count, **config):
    n = Narrative(Config(**config))
    for i in range(1, count + 1):
        n.chronicle(milestone('e%d' % i, i))
    return n


# -- Chronicle ---------------------------------------------------------------

class TestChronicle:
    def test_events_in_the_order_chronicled(self):
        n = Narrative()
        n.chronicle(milestone('e1', 5))
        n.chronicle(Event('incident', 'e2', 3, 'Outage', severity='high'))
        assert [e.id for e in n.events()] == ['e1', 'e2']

    @pytest.mark.parametrize('event', [
        Event('milestone', 'e1', 9, 'again'),
        Event('milestone', '', 1, 't'),
        Event('milestone', '  \t', 1, 't'),
        Event('milestone', 'e3', 1, ' '),
        Event('party', 'e3', 1, 't'),
        Event('milestone', 'e3', float('nan'), 't'),
        Event('milestone', 'e3', float('inf'), 't'),
        Event('milestone', 'e3', '7', 't'),
        Event('milestone', 'e3', True, 't'),
        Event('milestone', 7, 1, 't'),
        None,
        {'kind': 'milestone', 'id': 'e3', 'timestamp': 1, 'title': 't'},
    ])
    def test_a_bad_event_is_refused_and_changes_nothing(self, event):
        n = Narrative()
        n.chronicle(milestone('e1', 5))
        heard = []
        n.on('event:chronicled', heard.append)
        with pytest.raises(ValueError):
            n.chronicle(event)
        assert [e.id for e in n.events()] == ['e1'] and n.status().events_chronicled == 1 and heard == []

    def test_event_chronicled_is_emitted(self):
        n = Narrative()
        heard = []
        n.on('event:chronicled', lambda d: heard.append(d['event'].id))
        n.chronicle(milestone('e1', 1))
        assert heard == ['e1']

    def test_a_whole_number_too_large_for_a_float_is_a_time(self):
        n = Narrative(Config(chapter_min_events=1))
        n.chronicle(shift('far', 10 ** 400))
        n.chronicle(milestone('near', 1.5))
        assert ids_of(n) == [['near'], ['far']]
        assert n.generate_report('r', 0, 10 ** 401).events_reviewed == 2

    def test_an_event_cannot_be_changed(self):
        e = milestone('e1', 1)
        with pytest.raises(Exception):
            e.id = 'x'


# -- Chapters ----------------------------------------------------------------

class TestChapters:
    def test_no_event_no_chapter(self):
        assert Narrative().chapters() == []

    def test_no_shift_one_chapter(self):
        n = with_events(12)
        assert [len(c) for c in ids_of(n)] == [12]
        c = n.chapters()[0]
        assert (c.id, c.title, c.open, c.start_time, c.end_time) == ('ch-1', 'Chapter 1', True, 1, 12)
        assert c.theme == 'Progress and Achievement' and c.summary == '12 events chronicled: 12 milestone(s).'

    def test_a_shift_starts_a_chapter_when_the_one_before_is_long_enough(self):
        n = Narrative(Config(chapter_min_events=2))
        for e in [milestone('a', 1), milestone('b', 2), shift('s', 3), milestone('c', 4)]:
            n.chronicle(e)
        assert ids_of(n) == [['a', 'b'], ['s', 'c']]
        assert [c.open for c in n.chapters()] == [False, True]
        assert [c.id for c in n.chapters()] == ['ch-1', 'ch-2']
        assert n.chapters()[1].theme == 'Transition and Change'

    def test_a_shift_joins_a_chapter_that_is_too_short(self):
        n = Narrative(Config(chapter_min_events=3))
        for e in [milestone('a', 1), milestone('b', 2), shift('s', 3), milestone('c', 4)]:
            n.chronicle(e)
        assert ids_of(n) == [['a', 'b', 's', 'c']]
        n.chronicle(shift('s2', 5))
        assert ids_of(n) == [['a', 'b', 's', 'c'], ['s2']]

    def test_a_first_shift_leaves_no_empty_chapter(self):
        n = Narrative(Config(chapter_min_events=1))
        n.chronicle(shift('s1', 1))
        assert ids_of(n) == [['s1']]
        n.chronicle(shift('s2', 2))
        n.chronicle(shift('s3', 3))
        assert ids_of(n) == [['s1'], ['s2'], ['s3']]

    def test_the_chapters_follow_the_times(self):
        n = Narrative(Config(chapter_min_events=1))
        for e in [milestone('late', 9), shift('s', 5), milestone('early', 1), milestone('tie1', 5), milestone('tie0', 1)]:
            n.chronicle(e)
        assert ids_of(n) == [['early', 'tie0'], ['s', 'tie1', 'late']]
        n.chronicle(milestone('more', 10))
        assert len(n.chapters()[1].events) == 4

    def test_form_chapters_emits_and_chapters_does_not(self):
        n = Narrative(Config(chapter_min_events=1))
        n.chronicle(milestone('a', 1))
        n.chronicle(shift('s', 2))
        heard = []
        n.on('chapter:formed', lambda d: heard.append(d['chapter'].id))
        n.chapters()
        assert heard == []
        assert n.form_chapters() == n.chapters()
        assert heard == ['ch-1', 'ch-2']

    @pytest.mark.parametrize('bad', [0, -1, 2.5, float('nan'), float('inf'), '3', None, True])
    def test_a_bad_chapter_min_events_counts_as_10(self, bad):
        n = Narrative(Config(chapter_min_events=bad))
        for i in range(1, 10):
            n.chronicle(milestone('e%d' % i, i))
        n.chronicle(shift('s1', 10))
        assert len(n.chapters()) == 1
        n.chronicle(shift('s2', 11))
        assert len(n.chapters()) == 2


# -- Words -------------------------------------------------------------------

class TestWords:
    def test_tokens(self):
        assert nm.tokens('Fast, reliable DATABASE. fast!') == ['fast', 'reliable', 'database']
        assert nm.tokens('  ') == [] and nm.tokens('?!') == []
        assert nm.tokens('É é') == ['É', 'é']

    def test_stray_words_and_deviation(self):
        assert nm.stray_words('fast database', 'reliable database', 'Fast ice-cream, fast') == ['ice', 'cream']
        assert nm.deviation('fast database', 'reliable database', 'fast ice cream') == 2 / 3
        assert nm.deviation('a', 'b', '?!') == 0
        assert nm.deviation('a', 'b', 'c c c a') == 1 / 2


# -- Arcs --------------------------------------------------------------------

class TestArcs:
    def test_a_new_arc(self):
        n = with_events(2)
        a = n.track_arc('speed', 'a slow database', 'a fast database')
        assert (a.id, a.status, a.trajectory, a.events, a.coherence) == ('arc-1', 'active', 'a slow database', (), 1.0)
        assert n.track_arc('other', 'x', 'y').id == 'arc-2'

    @pytest.mark.parametrize('args', [(' ', 'x', 'y'), ('n', '', 'y'), ('n', 'x', '\n'), (None, 'x', 'y')])
    def test_an_empty_name_origin_or_destination_is_refused(self, args):
        n = Narrative()
        with pytest.raises(ValueError):
            n.track_arc(*args)
        assert n.arcs() == []

    def test_advance(self):
        n = with_events(4)
        a = n.track_arc('speed', 'a slow database', 'a fast database')
        b = n.advance_arc(a.id, 'e1', 'a faster database, cached')
        assert b.trajectory == 'a faster database, cached' and b.events == ('e1',) and b.coherence == 2 / 4
        assert b.steps == (nm.ArcStep('e1', 'a faster database, cached'),)
        with pytest.raises(ValueError):
            n.advance_arc(a.id, 'e1', 'again')
        with pytest.raises(KeyError):
            n.advance_arc(a.id, 'nope', 'x')
        with pytest.raises(KeyError):
            n.advance_arc('arc-9', 'e2', 'x')
        with pytest.raises(ValueError):
            n.advance_arc(a.id, 'e2', '  ')
        assert n.arcs()[0].events == ('e1',)
        n.track_arc('other', 'x', 'y')
        n.advance_arc('arc-2', 'e1', 'x y')
        assert [x.events for x in n.arcs()] == [('e1',), ('e1',)]

    def test_a_closed_arc_stays_as_it_is(self):
        n = with_events(3)
        a = n.track_arc('a', 'x', 'y')
        b = n.track_arc('b', 'x', 'y')
        n.advance_arc(a.id, 'e1', 'x')
        heard = []
        n.on('arc:updated', heard.append)
        done = n.complete_arc(a.id)
        assert done.status == 'completed' and n.abandon_arc(b.id).status == 'abandoned'
        for arc_id in (a.id, b.id):
            with pytest.raises(RuntimeError):
                n.complete_arc(arc_id)
            with pytest.raises(RuntimeError):
                n.abandon_arc(arc_id)
            with pytest.raises(RuntimeError):
                n.advance_arc(arc_id, 'e2', 'x')
        assert n.arcs()[0] == done and len(heard) == 2
        with pytest.raises(KeyError):
            n.complete_arc('arc-9')
        with pytest.raises(KeyError):
            n.abandon_arc('arc-9')


# -- Drift -------------------------------------------------------------------

class TestDrift:
    def test_the_life_of_a_drift(self):
        n = with_events(6)
        a = n.track_arc('db', 'fast database', 'reliable database')
        assert n.detect_drift() == []
        n.advance_arc(a.id, 'e1', 'Fast, reliable database.')
        assert n.detect_drift() == []
        n.advance_arc(a.id, 'e2', 'selling ice cream')
        d = n.detect_drift()
        assert len(d) == 1 and (d[0].arc_id, d[0].deviation, d[0].severity) == (a.id, 1.0, 'high')
        assert d[0].direction == ('selling', 'ice', 'cream') and d[0].causes == ('e2',)
        n.advance_arc(a.id, 'e3', 'ice cream and a database')
        d = n.detect_drift()
        assert d[0].causes == ('e2', 'e3') and d[0].deviation == 4 / 5 and d[0].severity == 'medium'
        n.detect_drift()
        assert n.status().arcs_drifting == 1 and len(n.detect_drift()) == 1
        n.advance_arc(a.id, 'e4', 'reliable database')
        assert n.detect_drift() == [] and n.status().arcs_drifting == 0
        n.advance_arc(a.id, 'e5', 'database of ice')
        assert n.detect_drift()[0].causes == ('e5',)
        heard = []
        n.on('drift:detected', lambda d: heard.append(d['drift'].arc_id))
        n.detect_drift()
        assert heard == [a.id]
        n.complete_arc(a.id)
        assert n.detect_drift() == []

    def test_a_shift_event_on_mission_is_no_drift(self):
        n = with_events(1)
        n.chronicle(shift('s', 4))
        a = n.track_arc('db', 'fast database', 'reliable database')
        n.advance_arc(a.id, 's', 'reliable database')
        assert n.detect_drift() == []

    @staticmethod
    def _at(threshold, heading):
        n = with_events(1, drift_threshold=threshold)
        a = n.track_arc('a', 'one two three', 'four five six seven eight nine ten')
        n.advance_arc(a.id, 'e1', heading)
        return len(n.detect_drift())

    def test_the_threshold(self):
        assert self._at(0.3, 'one two three four five six seven x y z') == 0
        assert self._at(0.3, 'one two three four five six x y z') == 1
        assert self._at(0, 'one two three x') == 1 and self._at(0, 'one two three') == 0
        assert self._at(1, 'x y z') == 0

    @pytest.mark.parametrize('bad', [-0.1, 1.5, float('nan'), '0.9', None, True])
    def test_a_bad_threshold_counts_as_0_3(self, bad):
        assert self._at(bad, 'one two three four five six x y z') == 1
        assert self._at(bad, 'one two three four five six seven x y z') == 0

    def test_the_severity(self):
        def sev(heading):
            n = with_events(1, drift_threshold=0)
            a = n.track_arc('a', 'one two', 'three four')
            n.advance_arc(a.id, 'e1', heading)
            return n.detect_drift()[0].severity
        assert [sev('one two x y z'), sev('one x y'), sev('one two x y z v w'), sev('one a b c d e')] == ['low', 'medium', 'medium', 'high']


# -- Report ------------------------------------------------------------------

class TestReport:
    def test_an_empty_period_has_an_unknown_value(self):
        n = Narrative()
        r = n.generate_report('nothing yet', 0, 10)
        assert (r.value, r.coherence_score, r.events_reviewed) == ('unknown', 0, 0)
        assert r.value_assessment.startswith('Unknown value') and r.insights == ('Nothing was chronicled in the period',)

    @pytest.mark.parametrize('args', [
        ('', 0, 1), (' ', 0, 1), ('r', 5, 5), ('r', 6, 5), ('r', float('nan'), float('nan')),
        ('r', 0, float('nan')), ('r', float('-inf'), 0), ('r', '0', 1), ('r', None, 1),
    ])
    def test_a_bad_report_is_refused_and_not_counted(self, args):
        n = Narrative()
        with pytest.raises(ValueError):
            n.generate_report(*args)
        assert n.status().reports_generated == 0

    def test_coherence_and_value(self):
        n = with_events(10, chapter_min_events=2)
        a = n.track_arc('db', 'fast database', 'reliable database')
        for i in range(1, 8):
            n.advance_arc(a.id, 'e%d' % i, 'fast database')
        r = n.generate_report('all', 1, 10)
        assert (r.id, r.title, r.start, r.end) == ('rpt-1', 'all', 1, 10)
        assert (r.events_reviewed, r.coherence_score, r.value) == (10, 0.7, 'high')
        assert r.unaligned == ('e8', 'e9', 'e10')
        assert (r.chapters_reviewed, r.arcs_tracked, r.drifts_detected) == (1, 1, 0)
        assert r.insights == ('10 milestone(s) achieved in period', '3 event(s) of the period fit no arc')
        part = n.generate_report('part', 5, 9)
        assert (part.events_reviewed, part.coherence_score, part.value, part.chapters_reviewed) == (5, 3 / 5, 'moderate', 0)
        assert n.generate_report('tail', 7.5, 20).value == 'low'
        n.abandon_arc(a.id)
        after = n.generate_report('all', 1, 10)
        assert (after.coherence_score, after.value, len(after.unaligned), after.arcs_tracked) == (0, 'low', 10, 0)
        assert n.status().reports_generated == 4 and after.id == 'rpt-4'

    def test_one_unaligned_event_of_200_is_not_a_coherence_of_1(self):
        n = with_events(200)
        a = n.track_arc('db', 'fast database', 'reliable database')
        for i in range(1, 200):
            n.advance_arc(a.id, 'e%d' % i, 'fast database')
        r = n.generate_report('r', 0, 1000)
        assert r.coherence_score == 199 / 200 and r.unaligned == ('e200',)

    def test_the_insights(self):
        n = Narrative(Config(chapter_min_events=1))
        n.chronicle(Event('incident', 'i1', 1, 't'))
        n.chronicle(Event('incident', 'i2', 2, 't', resolved=True))
        n.chronicle(Event('incident', 'i3', 3, 't', resolved=False))
        n.chronicle(shift('s', 4))
        n.chronicle(Event('discovery', 'd', 5, 't'))
        a = n.track_arc('a', 'fast database', 'reliable database')
        for i in ['i1', 'i2', 'i3', 's', 'd']:
            n.advance_arc(a.id, i, 'ice cream')
        n.complete_arc(n.track_arc('b', 'x', 'y').id)
        heard = []
        n.on('report:generated', lambda d: heard.append(d['report'].id))
        r = n.generate_report('r', 0, 9)
        assert r.insights == ('2 unresolved incident(s) require attention', '1 narrative arc(s) completed',
                              '1 arc(s) drifting -- review mission alignment')
        assert (r.drifts_detected, r.arcs_tracked, r.chapters_reviewed, r.value) == (1, 2, 2, 'high')
        assert heard == [r.id]
        calm = Narrative()
        calm.chronicle(Event('discovery', 'd', 1, 't'))
        calm.advance_arc(calm.track_arc('a', 'x', 'y').id, 'd', 'x')
        assert calm.generate_report('r', 0, 2).insights == ('System is operating within expected narrative bounds',)


# -- Status and destroy ------------------------------------------------------

class TestStatusAndDestroy:
    def test_status_and_destroy(self):
        n = with_events(3, chapter_min_events=1)
        n.chronicle(shift('s', 9))
        a = n.track_arc('a', 'fast database', 'reliable database')
        n.advance_arc(a.id, 'e1', 'ice')
        n.generate_report('r', 0, 1)
        assert n.status() == nm.NarrativeStatus(4, 2, 1, 1, 1)
        heard = []
        n.on('event:chronicled', heard.append)
        n.destroy()
        assert n.status() == nm.NarrativeStatus()
        n.destroy()
        n.chronicle(milestone('e1', 1))
        assert heard == [] and len(n.events()) == 1
        assert n.track_arc('b', 'x', 'y').id == 'arc-2' and n.generate_report('r', 0, 1).id == 'rpt-2'
        assert Narrative().track_arc('a', 'x', 'y').id == 'arc-1'

    def test_the_factory(self):
        assert isinstance(nm.narrative(), Narrative)
        assert len(nm.narrative(Config(chapter_min_events=1)).chapters()) == 0


# -- The rules, on generated stories -----------------------------------------

class _Rnd:
    def __init__(self, seed):
        self.seed = seed

    def __call__(self, k):
        self.seed = (self.seed * 1103515245 + 12345) % 2147483648
        return (self.seed // 65536) % k


def _story(rnd):
    """A random story: the narrative, its least chapter and its threshold, and whether a closed arc changed."""
    least = 1 + rnd(4)
    threshold = [0, 0.1, 0.3, 1 / 3, 0.5, 0.8, 1][rnd(7)]
    n = Narrative(Config(chapter_min_events=least, drift_threshold=threshold))

    def words(top):
        return ' '.join('w%d' % (rnd(top) + 1) for _ in range(rnd(5) + 1))

    closed, changed, arcs = {}, False, 0
    for _ in range(rnd(40)):
        what = rnd(10)
        try:
            if what < 4:
                n.chronicle(Event(['milestone', 'incident', 'shift', 'shift', 'discovery'][rnd(5)], 'e%d' % (rnd(12) + 1), rnd(10), 't'))
            elif what < 5:
                n.track_arc('arc', words(8), words(8))
                arcs += 1
            elif what < 9:
                n.advance_arc('arc-%d' % (rnd(arcs + 1) + 1), 'e%d' % (rnd(13) + 1), words(8 if rnd(2) == 0 else 14))
            elif rnd(2) == 0:
                n.complete_arc('arc-%d' % (rnd(arcs + 1) + 1))
            else:
                n.abandon_arc('arc-%d' % (rnd(arcs + 1) + 1))
        except (ValueError, KeyError, RuntimeError):
            pass
        for a in n.arcs():
            if a.id in closed and closed[a.id] != a:
                changed = True
            if a.status != 'active':
                closed[a.id] = a
    return n, least, threshold, changed


@pytest.fixture(scope='module')
def stories():
    rnd = _Rnd(20261207)
    return [_story(rnd) + (rnd(8), rnd(8)) for _ in range(300)]


class TestRulesOnGeneratedStories:
    def test_the_chapters_hold_every_event_in_the_order_of_time(self, stories):
        for n, least, _, _, _, _ in stories:
            flat = [e for c in n.chapters() for e in c.events]
            assert flat == nm.by_time(n.events()) and len(flat) == len(n.events())
            assert all(flat[i - 1].timestamp <= flat[i].timestamp for i in range(1, len(flat)))
            assert [list(c.events) for c in n.chapters()] == nm.split_chapters(nm.by_time(n.events()), least)

    def test_the_shape_of_the_chapters(self, stories):
        for n, least, _, _, _, _ in stories:
            chapters = n.chapters()
            for i, c in enumerate(chapters):
                assert len(c.events) > 0 and c.open == (i == len(chapters) - 1)
                assert i == 0 or c.events[0].kind == 'shift'
                assert i == len(chapters) - 1 or len(c.events) >= least
                assert all(e.kind != 'shift' for e in c.events[least:])

    def test_an_event_is_on_an_arc_once_and_was_chronicled(self, stories):
        for n, _, _, changed, _, _ in stories:
            known = {e.id for e in n.events()}
            assert len(known) == len(n.events()) and not changed
            assert len({a.id for a in n.arcs()}) == len(n.arcs())
            for a in n.arcs():
                assert len(set(a.events)) == len(a.events) and set(a.events) <= known

    def test_the_drifts_are_exactly_the_active_arcs_above_the_threshold(self, stories):
        for n, _, threshold, _, _, _ in stories:
            drifts = n.detect_drift()
            for a in n.arcs():
                dev = nm.deviation(a.origin, a.destination, a.trajectory)
                assert 0 <= dev <= 1 and math.isclose(dev + a.coherence, 1)
                mine = [d for d in drifts if d.arc_id == a.id]
                assert len(mine) == (1 if a.status == 'active' and dev > threshold else 0)
                if mine:
                    off = [nm.deviation(a.origin, a.destination, s.trajectory) > threshold for s in a.steps]
                    start = max([i + 1 for i, o in enumerate(off) if not o], default=0)
                    assert mine[0].causes == a.events[start:] and mine[0].causes
                    assert mine[0].deviation == dev
                    assert list(mine[0].direction) == nm.stray_words(a.origin, a.destination, a.trajectory)

    def test_the_report_follows_the_period(self, stories):
        for n, _, _, _, lo, more in stories:
            hi = lo + 1 + more
            r = n.generate_report('r', lo, hi)
            period = [e for e in n.events() if lo <= e.timestamp <= hi]
            on_arc = {i for a in n.arcs() if a.status != 'abandoned' for i in a.events}
            assert list(r.unaligned) == [e.id for e in period if e.id not in on_arc] and r.events_reviewed == len(period)
            aligned = len(period) - len(r.unaligned)
            value = ('unknown' if not period else 'high' if 10 * aligned >= 7 * len(period)
                     else 'moderate' if 10 * aligned >= 4 * len(period) else 'low')
            assert r.value == value and r.coherence_score == (0 if not period else aligned / len(period))
            assert r.drifts_detected == len(n.detect_drift())
            assert r.chapters_reviewed == sum(1 for c in n.chapters() if c.start_time >= lo and c.end_time <= hi)
