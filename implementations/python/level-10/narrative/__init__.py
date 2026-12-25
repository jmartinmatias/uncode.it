"""
narrative -- Level 10 Primitive

Keeps the story of a system: the events chronicled, the chapters they fall into, the arcs that say
where the system came from, where it is heading and where it means to go, the arcs whose heading
has left their mission (drift), and a report of how much of a period fits an arc.

Rewritten 7 Dec 2026 to the one design of the three languages (specs/level-10/narrative/SPEC.md).
Until then this file was another brick under the same name: chapters opened and closed by hand,
events recorded into a chapter, turning points and a tension that fell with the clock. It had no
arc with an origin and a destination, no drift and no report.

The rules are proved in Lean on a small model (proofs/lean/Uncode/Level10.lean, `narrative_*`).
This code is tested against them and compared with the Lean definitions; it is not proved.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

_beside: set = set()  # async listeners that run now: the event loop itself holds a task only weakly


def _run_beside(event: str, out: Any) -> None:
    """What an async listener gave back runs on the event loop, beside the call that emitted, and its
    error is logged like any listener's, as in the emitter (level 2). Until 25 Dec 2026 it never ran."""
    log = logging.getLogger(__name__)

    async def run() -> None:
        try:
            await out
        except Exception as exc:
            log.warning("Error in event listener for '%s': %s", event, exc)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        if inspect.iscoroutine(out):
            out.close()
        log.warning("Async listener for '%s' did not run: no event loop is running", event)
        return
    task = loop.create_task(run())
    _beside.add(task)
    task.add_done_callback(_beside.discard)


# -- Types -------------------------------------------------------------------

EVENT_KINDS: Tuple[str, ...] = ('milestone', 'incident', 'shift', 'discovery')

DEFAULT_CHAPTER_MIN_EVENTS = 10

DEFAULT_DRIFT_THRESHOLD = 0.3


@dataclass(frozen=True, slots=True)
class ChronicleEvent:
    """An event of the story. `kind` is 'milestone', 'incident', 'shift' or 'discovery'. A shift
    says that the story turns to something else: it is where a chapter can end. An incident counts
    as unresolved unless `resolved` is true. The other fields are kept and not read."""
    kind: str
    id: str
    timestamp: float
    title: str
    description: str = ''
    significance: str = ''
    severity: str = ''
    resolved: bool = False
    source: str = ''
    target: str = ''
    impact: str = ''


@dataclass(frozen=True, slots=True)
class Chapter:
    """A stretch of the story between two shifts. `open` is true for the last chapter."""
    id: str
    title: str
    start_time: float
    end_time: float
    events: Tuple[ChronicleEvent, ...]
    summary: str
    theme: str
    open: bool


@dataclass(frozen=True, slots=True)
class ArcStep:
    """One event put on an arc, and where the arc was heading after it."""
    event_id: str
    trajectory: str


@dataclass(frozen=True, slots=True)
class NarrativeArc:
    """An arc: where it started, where it is heading now, and where it means to go. `coherence`
    is the share of the words of the trajectory that are words of the origin or the destination."""
    id: str
    name: str
    origin: str
    trajectory: str
    destination: str
    events: Tuple[str, ...]
    steps: Tuple[ArcStep, ...]
    status: str
    coherence: float


@dataclass(frozen=True, slots=True)
class MissionDrift:
    """An active arc whose heading has left its mission. `direction` is the words of the
    trajectory that are not of the mission; `causes` the events of the last unbroken run of steps
    that deviate."""
    arc_id: str
    description: str
    deviation: float
    severity: str
    direction: Tuple[str, ...]
    causes: Tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MeaningReport:
    """How much of a period fits an arc."""
    id: str
    timestamp: float
    title: str
    start: float
    end: float
    events_reviewed: int
    chapters_reviewed: int
    arcs_tracked: int
    drifts_detected: int
    value: str
    value_assessment: str
    coherence_score: float
    unaligned: Tuple[str, ...]
    insights: Tuple[str, ...]


@dataclass
class NarrativeStatus:
    """Counts of what the narrative holds."""
    events_chronicled: int = 0
    chapters_formed: int = 0
    arcs_tracked: int = 0
    arcs_drifting: int = 0
    reports_generated: int = 0


@dataclass
class NarrativeConfig:
    """`chapter_min_events`: a shift ends a chapter only when the chapter has at least this many
    events. `drift_threshold`: an arc drifts when its deviation is above this, 0 to 1."""
    chapter_min_events: int = DEFAULT_CHAPTER_MIN_EVENTS
    drift_threshold: float = DEFAULT_DRIFT_THRESHOLD


# -- Pure helpers ------------------------------------------------------------

def _blank(text: Any) -> bool:
    """Not a text, or nothing but spaces, tabs and line ends."""
    return not isinstance(text, str) or all(ch in ' \t\n\r' for ch in text)


def _number(value: Any) -> bool:
    """A number that is not a truth value, not infinite and not NaN."""
    if isinstance(value, bool):
        return False
    # a whole number is finite however large; math.isfinite would fail on one too large for a float
    return isinstance(value, int) or (isinstance(value, float) and math.isfinite(value))


def _fold(text: str) -> str:
    """The text with the letters A to Z made small. No other letter is changed."""
    return ''.join(chr(ord(ch) + 32) if 'A' <= ch <= 'Z' else ch for ch in text)


def tokens(text: str) -> List[str]:
    """The different words of a text, in the order they first come: letters A to Z are made small,
    and every other character below U+0080 that is not a letter or a digit ends a word. The rule
    of the transcender (level 9)."""
    out: List[str] = []
    word: List[str] = []
    for ch in _fold(text) + ' ':
        if ord(ch) >= 128 or 'a' <= ch <= 'z' or '0' <= ch <= '9':
            word.append(ch)
        elif word:
            w = ''.join(word)
            if w not in out:
                out.append(w)
            word = []
    return out


def stray_words(origin: str, destination: str, trajectory: str) -> List[str]:
    """The words of `trajectory` that are neither of `origin` nor of `destination`."""
    mission = tokens(origin) + tokens(destination)
    return [w for w in tokens(trajectory) if w not in mission]


def deviation(origin: str, destination: str, trajectory: str) -> float:
    """The share of the words of `trajectory` that are stray, 0 to 1; 0 when it has no word."""
    total = len(tokens(trajectory))
    return 0.0 if total == 0 else len(stray_words(origin, destination, trajectory)) / total


def by_time(events: List[ChronicleEvent]) -> List[ChronicleEvent]:
    """The events in the order of their time; those of the same time in the order given."""
    return sorted(events, key=lambda e: e.timestamp)


def split_chapters(ordered: List[ChronicleEvent], min_events: int) -> List[List[ChronicleEvent]]:
    """The events, already in the order of their time, cut into chapters: a shift event starts a
    new chapter when the chapter before it has at least `min_events` events, and joins it
    otherwise."""
    out: List[List[ChronicleEvent]] = []
    current: List[ChronicleEvent] = []
    for e in ordered:
        if e.kind == 'shift' and current and len(current) >= min_events:
            out.append(current)
            current = []
        current.append(e)
    if current:
        out.append(current)
    return out


_THEMES: Dict[str, str] = {
    'milestone': 'Progress and Achievement',
    'incident': 'Challenges and Resolution',
    'shift': 'Transition and Change',
    'discovery': 'Exploration and Learning',
}


def _derive_theme(events: List[ChronicleEvent]) -> str:
    """The theme of the kind most events have; among equals, the kind that comes first."""
    dominant, most = '', 0
    for e in events:
        count = sum(1 for x in events if x.kind == e.kind)
        if count > most:
            dominant, most = e.kind, count
    return _THEMES.get(dominant, 'Diverse Activity')


def _summarize(events: List[ChronicleEvent]) -> str:
    def count(kind: str) -> int:
        return sum(1 for e in events if e.kind == kind)

    parts: List[str] = []
    if count('milestone'):
        parts.append('%d milestone(s)' % count('milestone'))
    if count('incident'):
        parts.append('%d incident(s)' % count('incident'))
    if count('shift'):
        parts.append('%d shift(s)' % count('shift'))
    if count('discovery'):
        parts.append('%d discovery(ies)' % count('discovery'))
    return '%d events chronicled: %s.' % (len(events), ', '.join(parts))


def _min_events(value: Any) -> int:
    ok = isinstance(value, int) and not isinstance(value, bool) and value >= 1
    return value if ok else DEFAULT_CHAPTER_MIN_EVENTS


def _threshold(value: Any) -> float:
    return value if _number(value) and 0 <= value <= 1 else DEFAULT_DRIFT_THRESHOLD


def _severity(dev: float) -> str:
    return 'high' if dev > 0.8 else 'medium' if dev > 0.6 else 'low'


_ASSESSMENTS: Dict[str, str] = {
    'unknown': 'Unknown value: nothing was chronicled in the period',
    'high': 'High value delivery: system narrative is coherent and progressing',
    'moderate': 'Moderate value delivery: some narrative fragmentation detected',
    'low': 'Low value delivery: significant narrative fragmentation, recommend review',
}


class _Arc:
    """An arc as the narrative keeps it."""
    __slots__ = ('id', 'name', 'origin', 'destination', 'steps', 'status')

    def __init__(self, id: str, name: str, origin: str, destination: str) -> None:
        self.id = id
        self.name = name
        self.origin = origin
        self.destination = destination
        self.steps: List[ArcStep] = []
        self.status = 'active'

    def trajectory(self) -> str:
        return self.steps[-1].trajectory if self.steps else self.origin

    def view(self) -> NarrativeArc:
        trajectory = self.trajectory()
        total = len(tokens(trajectory))
        stray = len(stray_words(self.origin, self.destination, trajectory))
        return NarrativeArc(
            id=self.id, name=self.name, origin=self.origin, trajectory=trajectory,
            destination=self.destination, events=tuple(s.event_id for s in self.steps),
            steps=tuple(self.steps), status=self.status,
            coherence=1.0 if total == 0 else (total - stray) / total,
        )


# -- Narrative ---------------------------------------------------------------

class Narrative:
    """Level 10 story of a system.

    Usage::

        n = Narrative()
        n.chronicle(ChronicleEvent('milestone', 'e1', 1.0, 'First release'))
        arc = n.track_arc('speed', 'a slow database', 'a fast database')
        n.advance_arc(arc.id, 'e1', 'a faster database')
        n.chapters(), n.detect_drift(), n.generate_report('the first month', 0, 30)
    """

    __slots__ = ('_min_events', '_threshold', '_events', '_arcs', '_reports', '_arc_counter',
                 '_report_counter', '_handlers')

    def __init__(self, config: Optional[NarrativeConfig] = None) -> None:
        self._min_events: int = _min_events(config.chapter_min_events) if config is not None else DEFAULT_CHAPTER_MIN_EVENTS
        self._threshold: float = _threshold(config.drift_threshold) if config is not None else DEFAULT_DRIFT_THRESHOLD
        self._events: List[ChronicleEvent] = []
        self._arcs: List[_Arc] = []
        self._reports: int = 0
        # The numbers of the arcs and reports go on after destroy(), so that an id is never given twice.
        self._arc_counter: int = 0
        self._report_counter: int = 0
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}

    # -- Events --------------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make
        # the next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
        for fn in list(self._handlers.get(event, [])):
            try:
                out = fn(data)
                if inspect.isawaitable(out):
                    _run_beside(event, out)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Listen to 'event:chronicled', 'chapter:formed', 'arc:updated', 'drift:detected' or
        'report:generated'. Returns the function that stops listening."""
        if event not in self._handlers:
            self._handlers[event] = []
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)  # noqa: E731
        self._handlers[event].append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe

    # -- Chronicle and chapters ----------------------------------------------

    def chronicle(self, event: ChronicleEvent) -> None:
        """Record an event.

        Raises:
            ValueError: if it is not a ChronicleEvent, its id or title is empty, its kind is not
                known, its timestamp is not a number, or its id is already there.
        """
        if not isinstance(event, ChronicleEvent):
            raise ValueError('Event must be a ChronicleEvent')
        if _blank(event.id):
            raise ValueError('Event must have a non-empty id')
        if _blank(event.title):
            raise ValueError('Event must have a non-empty title')
        if event.kind not in EVENT_KINDS:
            raise ValueError('Event kind %r is not known' % (event.kind,))
        if not _number(event.timestamp):
            raise ValueError('Event must have a timestamp that is a number')
        if any(e.id == event.id for e in self._events):
            raise ValueError('Event with id %r already chronicled' % event.id)
        self._events.append(event)
        self._emit('event:chronicled', {'event': event})

    def _groups(self) -> List[List[ChronicleEvent]]:
        return split_chapters(by_time(self._events), self._min_events)

    def chapters(self) -> List[Chapter]:
        """The chapters as they are now, the oldest first."""
        groups = self._groups()
        return [
            Chapter(
                id='ch-%d' % (i + 1), title='Chapter %d' % (i + 1),
                start_time=g[0].timestamp, end_time=g[-1].timestamp, events=tuple(g),
                summary=_summarize(g), theme=_derive_theme(g), open=i == len(groups) - 1,
            )
            for i, g in enumerate(groups)
        ]

    def form_chapters(self) -> List[Chapter]:
        """The chapters as they are now, and 'chapter:formed' for each."""
        chapters = self.chapters()
        for chapter in chapters:
            self._emit('chapter:formed', {'chapter': chapter})
        return chapters

    def events(self) -> List[ChronicleEvent]:
        """The events, in the order they were chronicled."""
        return list(self._events)

    # -- Arcs ----------------------------------------------------------------

    def track_arc(self, name: str, origin: str, destination: str) -> NarrativeArc:
        """Start an arc.

        Raises:
            ValueError: if the name, the origin or the destination is empty.
        """
        if _blank(name):
            raise ValueError('Arc name must be a non-empty string')
        if _blank(origin):
            raise ValueError('Arc origin must be a non-empty string')
        if _blank(destination):
            raise ValueError('Arc destination must be a non-empty string')
        self._arc_counter += 1
        record = _Arc('arc-%d' % self._arc_counter, name, origin, destination)
        self._arcs.append(record)
        arc = record.view()
        self._emit('arc:updated', {'arc': arc})
        return arc

    def _find(self, arc_id: str) -> _Arc:
        for a in self._arcs:
            if a.id == arc_id:
                return a
        raise KeyError('Arc %r not found' % (arc_id,))

    def _active(self, arc_id: str) -> _Arc:
        arc = self._find(arc_id)
        if arc.status != 'active':
            raise RuntimeError('Arc %r is not active (status: %s)' % (arc_id, arc.status))
        return arc

    def advance_arc(self, arc_id: str, event_id: str, trajectory: str) -> NarrativeArc:
        """Put an event on an active arc, with where the arc is heading now.

        Raises:
            KeyError: if there is no such arc, or no such event was chronicled.
            RuntimeError: if the arc is not active.
            ValueError: if the event is already on the arc, or the trajectory is empty.
        """
        arc = self._active(arc_id)
        if not any(e.id == event_id for e in self._events):
            raise KeyError('Event %r not found in chronicle' % (event_id,))
        if any(s.event_id == event_id for s in arc.steps):
            raise ValueError('Event %r is already on arc %r' % (event_id, arc_id))
        if _blank(trajectory):
            raise ValueError('Trajectory must be a non-empty string')
        arc.steps.append(ArcStep(event_id, trajectory))
        updated = arc.view()
        self._emit('arc:updated', {'arc': updated})
        return updated

    def _close(self, arc_id: str, status: str) -> NarrativeArc:
        arc = self._active(arc_id)
        arc.status = status
        updated = arc.view()
        self._emit('arc:updated', {'arc': updated})
        return updated

    def complete_arc(self, arc_id: str) -> NarrativeArc:
        """Close an active arc as completed. KeyError with no such arc, RuntimeError when it is not active."""
        return self._close(arc_id, 'completed')

    def abandon_arc(self, arc_id: str) -> NarrativeArc:
        """Close an active arc as abandoned. KeyError with no such arc, RuntimeError when it is not active."""
        return self._close(arc_id, 'abandoned')

    def arcs(self) -> List[NarrativeArc]:
        return [a.view() for a in self._arcs]

    # -- Drift ---------------------------------------------------------------

    def _drifts(self) -> List[MissionDrift]:
        drifts: List[MissionDrift] = []
        for a in self._arcs:
            if a.status != 'active':
                continue
            trajectory = a.trajectory()
            dev = deviation(a.origin, a.destination, trajectory)
            if not dev > self._threshold:
                continue
            start = len(a.steps)
            while start > 0 and deviation(a.origin, a.destination, a.steps[start - 1].trajectory) > self._threshold:
                start -= 1
            direction = stray_words(a.origin, a.destination, trajectory)
            drifts.append(MissionDrift(
                arc_id=a.id,
                description="Arc '%s' is heading to '%s', away from '%s': %d of its %d word(s) are not of its mission"
                % (a.name, trajectory, a.destination, len(direction), len(tokens(trajectory))),
                deviation=dev, severity=_severity(dev), direction=tuple(direction),
                causes=tuple(s.event_id for s in a.steps[start:]),
            ))
        return drifts

    def detect_drift(self) -> List[MissionDrift]:
        """The active arcs that drift now, and 'drift:detected' for each."""
        drifts = self._drifts()
        for drift in drifts:
            self._emit('drift:detected', {'drift': drift})
        return drifts

    # -- Report --------------------------------------------------------------

    def generate_report(self, title: str, start: float, end: float) -> MeaningReport:
        """Report on the events from `start` to `end`, both counted.

        Raises:
            ValueError: if the title is empty, start or end is not a number, or start is not before end.
        """
        if _blank(title):
            raise ValueError('Report title must be a non-empty string')
        if not _number(start) or not _number(end):
            raise ValueError('Report start and end must be numbers')
        if start >= end:
            raise ValueError('Report start must be before end')

        period = [e for e in self._events if start <= e.timestamp <= end]
        kept = [a for a in self._arcs if a.status != 'abandoned']
        on_arc = {s.event_id for a in kept for s in a.steps}
        unaligned = [e.id for e in period if e.id not in on_arc]
        aligned = len(period) - len(unaligned)
        coherence = 0.0 if not period else aligned / len(period)
        drifts = len(self._drifts())

        insights: List[str] = []
        milestones = sum(1 for e in period if e.kind == 'milestone')
        if milestones:
            insights.append('%d milestone(s) achieved in period' % milestones)
        unresolved = sum(1 for e in period if e.kind == 'incident' and e.resolved is not True)
        if unresolved:
            insights.append('%d unresolved incident(s) require attention' % unresolved)
        if unaligned:
            insights.append('%d event(s) of the period fit no arc' % len(unaligned))
        completed = sum(1 for a in self._arcs if a.status == 'completed')
        if completed:
            insights.append('%d narrative arc(s) completed' % completed)
        if drifts:
            insights.append('%d arc(s) drifting -- review mission alignment' % drifts)
        if not period:
            insights.append('Nothing was chronicled in the period')
        if not insights:
            insights.append('System is operating within expected narrative bounds')

        value = 'unknown' if not period else 'high' if coherence >= 0.7 else 'moderate' if coherence >= 0.4 else 'low'
        self._report_counter += 1
        report = MeaningReport(
            id='rpt-%d' % self._report_counter, timestamp=time.time(), title=title, start=start, end=end,
            events_reviewed=len(period),
            chapters_reviewed=sum(1 for g in self._groups() if g[0].timestamp >= start and g[-1].timestamp <= end),
            arcs_tracked=len(kept), drifts_detected=drifts, value=value, value_assessment=_ASSESSMENTS[value],
            coherence_score=coherence, unaligned=tuple(unaligned), insights=tuple(insights),
        )
        self._reports += 1
        self._emit('report:generated', {'report': report})
        return report

    # -- Status and destroy --------------------------------------------------

    def status(self) -> NarrativeStatus:
        return NarrativeStatus(
            events_chronicled=len(self._events),
            chapters_formed=len(self._groups()),
            arcs_tracked=len(self._arcs),
            arcs_drifting=len(self._drifts()),
            reports_generated=self._reports,
        )

    def destroy(self) -> None:
        """Forget everything. The narrative can be used again."""
        self._events = []
        self._arcs = []
        self._reports = 0
        self._handlers = {}


# -- Factory function --------------------------------------------------------

def narrative(config: Optional[NarrativeConfig] = None) -> Narrative:
    """Create a narrative."""
    return Narrative(config)


__all__ = [
    'narrative',
    'Narrative',
    'NarrativeConfig',
    'NarrativeStatus',
    'ChronicleEvent',
    'Chapter',
    'ArcStep',
    'NarrativeArc',
    'MissionDrift',
    'MeaningReport',
    'EVENT_KINDS',
    'DEFAULT_CHAPTER_MIN_EVENTS',
    'DEFAULT_DRIFT_THRESHOLD',
    'tokens',
    'stray_words',
    'deviation',
    'by_time',
    'split_chapters',
]
