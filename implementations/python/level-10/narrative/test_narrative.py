"""Tests for narrative -- Level 10 Primitive."""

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
_mod = _load_module('test_l10_narrative', os.path.join(_here, '__init__.py'))

Narrative = _mod.Narrative
NarrativeConfig = _mod.NarrativeConfig
NarrativeStatus = _mod.NarrativeStatus
Chapter = _mod.Chapter
ChapterStatus = _mod.ChapterStatus
ChapterSummary = _mod.ChapterSummary
NarrativeEvent = _mod.NarrativeEvent
EventSignificance = _mod.EventSignificance
TurningPoint = _mod.TurningPoint
TurningPointKind = _mod.TurningPointKind
ArcPhase = _mod.ArcPhase
ArcSnapshot = _mod.ArcSnapshot
narrative_fn = _mod.narrative


# -- Tests -------------------------------------------------------------------

class TestNarrativeBasic:
    def test_factory_function(self):
        n = narrative_fn()
        assert isinstance(n, Narrative)

    def test_initial_status(self):
        n = Narrative()
        s = n.status()
        assert isinstance(s, NarrativeStatus)
        assert s.chapters_total == 0
        assert s.events_total == 0
        assert s.current_phase == ArcPhase.INTRODUCTION


class TestChapters:
    def test_open_chapter(self):
        n = Narrative()
        ch = n.open_chapter('Setup')
        assert ch.title == 'Setup'
        assert ch.status == ChapterStatus.OPEN
        assert n.status().chapters_total == 1

    def test_empty_title_raises(self):
        n = Narrative()
        with pytest.raises(ValueError):
            n.open_chapter('')

    def test_max_open_chapters(self):
        n = Narrative(NarrativeConfig(max_open_chapters=2))
        n.open_chapter('A')
        n.open_chapter('B')
        with pytest.raises(RuntimeError):
            n.open_chapter('C')

    def test_close_chapter(self):
        n = Narrative()
        ch = n.open_chapter('Setup')
        summary = n.close_chapter(ch.id, outcome='Done')
        assert isinstance(summary, ChapterSummary)
        assert summary.outcome == 'Done'
        assert ch.status == ChapterStatus.CLOSED

    def test_close_already_closed_raises(self):
        n = Narrative()
        ch = n.open_chapter('Setup')
        n.close_chapter(ch.id)
        with pytest.raises(RuntimeError):
            n.close_chapter(ch.id)

    def test_abandon_chapter(self):
        n = Narrative()
        ch = n.open_chapter('Attempt')
        abandoned = n.abandon_chapter(ch.id)
        assert abandoned.status == ChapterStatus.ABANDONED

    def test_abandon_closed_raises(self):
        n = Narrative()
        ch = n.open_chapter('X')
        n.close_chapter(ch.id)
        with pytest.raises(RuntimeError):
            n.abandon_chapter(ch.id)

    def test_unknown_chapter_raises(self):
        n = Narrative()
        with pytest.raises(KeyError):
            n.get_chapter('no-such')

    def test_filter_chapters_by_status(self):
        n = Narrative()
        ch1 = n.open_chapter('A')
        ch2 = n.open_chapter('B')
        n.close_chapter(ch1.id)
        assert len(n.chapters(status=ChapterStatus.OPEN)) == 1
        assert len(n.chapters(status=ChapterStatus.CLOSED)) == 1

    def test_chapter_emits_events(self):
        events = []
        n = Narrative()
        n.on('chapter:opened', lambda e: events.append(('open', e)))
        n.on('chapter:closed', lambda e: events.append(('close', e)))
        ch = n.open_chapter('X')
        n.close_chapter(ch.id)
        assert len(events) == 2
        assert events[0][0] == 'open'
        assert events[1][0] == 'close'


class TestEvents:
    def test_record_event(self):
        n = Narrative()
        ch = n.open_chapter('Test')
        ev = n.record_event(ch.id, 'Something happened')
        assert isinstance(ev, NarrativeEvent)
        assert ev.chapter_id == ch.id
        assert n.status().events_total == 1

    def test_empty_description_raises(self):
        n = Narrative()
        ch = n.open_chapter('Test')
        with pytest.raises(ValueError):
            n.record_event(ch.id, '')

    def test_record_to_closed_raises(self):
        n = Narrative()
        ch = n.open_chapter('Test')
        n.close_chapter(ch.id)
        with pytest.raises(RuntimeError):
            n.record_event(ch.id, 'Too late')

    def test_event_emits_event(self):
        events = []
        n = Narrative()
        n.on('event:recorded', lambda e: events.append(e))
        ch = n.open_chapter('X')
        n.record_event(ch.id, 'Stuff')
        assert len(events) == 1

    def test_timeline_all(self):
        n = Narrative()
        ch1 = n.open_chapter('A')
        ch2 = n.open_chapter('B')
        n.record_event(ch1.id, 'E1')
        n.record_event(ch2.id, 'E2')
        assert len(n.timeline()) == 2

    def test_timeline_by_chapter(self):
        n = Narrative()
        ch1 = n.open_chapter('A')
        ch2 = n.open_chapter('B')
        n.record_event(ch1.id, 'E1')
        n.record_event(ch2.id, 'E2')
        assert len(n.timeline(chapter_id=ch1.id)) == 1

    def test_timeline_by_significance(self):
        n = Narrative()
        ch = n.open_chapter('A')
        n.record_event(ch.id, 'Routine', EventSignificance.ROUTINE)
        n.record_event(ch.id, 'Pivotal', EventSignificance.PIVOTAL)
        pivotal = n.timeline(significance=EventSignificance.PIVOTAL)
        assert len(pivotal) == 1
        assert pivotal[0].description == 'Pivotal'


class TestTurningPoints:
    def test_record_turning_point(self):
        n = Narrative()
        ch = n.open_chapter('A')
        ev = n.record_event(ch.id, 'Big change')
        tp = n.record_turning_point(
            ch.id, TurningPointKind.BREAKTHROUGH, ev.id, 'Got it',
        )
        assert isinstance(tp, TurningPoint)
        assert tp.kind == TurningPointKind.BREAKTHROUGH
        assert n.status().turning_points_total == 1

    def test_empty_description_raises(self):
        n = Narrative()
        ch = n.open_chapter('A')
        with pytest.raises(ValueError):
            n.record_turning_point(
                ch.id, TurningPointKind.SHIFT, 'ev-x', '',
            )

    def test_filter_by_kind(self):
        n = Narrative()
        ch = n.open_chapter('A')
        ev = n.record_event(ch.id, 'E')
        n.record_turning_point(ch.id, TurningPointKind.SETBACK, ev.id, 'Oops')
        n.record_turning_point(ch.id, TurningPointKind.RESOLUTION, ev.id, 'Fixed')
        setbacks = n.turning_points(kind=TurningPointKind.SETBACK)
        assert len(setbacks) == 1

    def test_filter_by_chapter(self):
        n = Narrative()
        ch1 = n.open_chapter('A')
        ch2 = n.open_chapter('B')
        ev1 = n.record_event(ch1.id, 'E1')
        ev2 = n.record_event(ch2.id, 'E2')
        n.record_turning_point(ch1.id, TurningPointKind.SHIFT, ev1.id, 'S1')
        n.record_turning_point(ch2.id, TurningPointKind.SHIFT, ev2.id, 'S2')
        assert len(n.turning_points(chapter_id=ch1.id)) == 1


class TestArc:
    def test_arc_empty(self):
        n = Narrative()
        arc = n.arc()
        assert isinstance(arc, ArcSnapshot)
        assert arc.phase == ArcPhase.INTRODUCTION

    def test_arc_after_activity(self):
        n = Narrative()
        ch = n.open_chapter('Work')
        n.record_event(ch.id, 'Start')
        n.close_chapter(ch.id)
        arc = n.arc()
        assert arc.chapters_total == 1
        assert arc.chapters_closed == 1
        assert arc.events_total == 1

    def test_summarize_open_chapter(self):
        n = Narrative()
        ch = n.open_chapter('Active')
        n.record_event(ch.id, 'E1')
        summary = n.summarize_chapter(ch.id)
        assert summary.event_count == 1
        assert summary.outcome == 'open'


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        n = Narrative()
        unsub = n.on('chapter:opened', lambda e: events.append(1))
        n.open_chapter('A')
        unsub()
        n.open_chapter('B')
        assert len(events) == 1
