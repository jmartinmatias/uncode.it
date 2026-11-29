"""
narrative -- Level 10 Primitive

Temporal coherence engine. Maintains a coherent narrative of system
activity over time. Tracks chapters (logical phases), events within
those chapters, detects turning points, and summarises the arc of
interaction for both introspection and user explanation.

Composes from L10: mirror (self-awareness context), empathy (user context)
Composes from L4: event-bus (narrative events)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple


# -- Types -------------------------------------------------------------------

class ChapterStatus(Enum):
    """Status of a narrative chapter."""
    OPEN = 'open'
    CLOSED = 'closed'
    ABANDONED = 'abandoned'


class EventSignificance(Enum):
    """Significance level of a narrative event."""
    ROUTINE = 'routine'
    NOTABLE = 'notable'
    SIGNIFICANT = 'significant'
    PIVOTAL = 'pivotal'


class TurningPointKind(Enum):
    """Kind of turning point in the narrative."""
    BREAKTHROUGH = 'breakthrough'
    SETBACK = 'setback'
    SHIFT = 'shift'
    ESCALATION = 'escalation'
    RESOLUTION = 'resolution'


class ArcPhase(Enum):
    """Phase within the narrative arc."""
    INTRODUCTION = 'introduction'
    RISING = 'rising'
    CLIMAX = 'climax'
    FALLING = 'falling'
    RESOLUTION = 'resolution'


@dataclass(frozen=True, slots=True)
class NarrativeEvent:
    """An event in the narrative timeline."""
    id: str
    chapter_id: str
    description: str
    significance: EventSignificance = EventSignificance.ROUTINE
    actor: str = ''
    timestamp: float = 0.0
    tags: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class TurningPoint:
    """A turning point detected in the narrative."""
    kind: TurningPointKind
    event_id: str
    description: str
    impact: float = 0.5
    timestamp: float = 0.0


@dataclass(frozen=True, slots=True)
class ChapterSummary:
    """Summary of a closed chapter."""
    chapter_id: str
    title: str
    event_count: int
    turning_points: int
    duration: float
    outcome: str = ''


@dataclass(frozen=True, slots=True)
class ArcSnapshot:
    """Snapshot of the overall narrative arc."""
    phase: ArcPhase
    chapters_total: int
    chapters_open: int
    chapters_closed: int
    events_total: int
    turning_points_total: int
    tension: float = 0.0
    summary: str = ''


@dataclass
class Chapter:
    """A mutable chapter in the narrative."""
    __slots__ = (
        'id', 'title', 'status', 'events', 'turning_points',
        'opened_at', 'closed_at',
    )

    id: str
    title: str
    status: ChapterStatus
    events: List[NarrativeEvent]
    turning_points: List[TurningPoint]
    opened_at: float
    closed_at: float


@dataclass
class NarrativeConfig:
    """Configuration for the narrative engine."""
    max_open_chapters: int = 5
    tension_decay: float = 0.1
    pivot_threshold: float = 0.7
    max_events_per_chapter: int = 200


@dataclass
class NarrativeStatus:
    """Current status of the narrative engine."""
    chapters_total: int = 0
    chapters_open: int = 0
    events_total: int = 0
    turning_points_total: int = 0
    current_phase: ArcPhase = ArcPhase.INTRODUCTION


# -- Helpers -----------------------------------------------------------------

_chapter_counter: int = 0
_event_counter: int = 0


def _next_chapter_id() -> str:
    """Generate a unique chapter ID."""
    global _chapter_counter
    _chapter_counter += 1
    return f'ch-{_chapter_counter:04d}'


def _next_event_id() -> str:
    """Generate a unique event ID."""
    global _event_counter
    _event_counter += 1
    return f'ev-{_event_counter:04d}'


def _compute_tension(
    turning_points: List[TurningPoint],
    decay: float,
) -> float:
    """Compute narrative tension from turning points."""
    if not turning_points:
        return 0.0

    now = time.monotonic()
    tension = 0.0
    for tp in turning_points:
        age = max(0.0, now - tp.timestamp)
        weight = tp.impact * max(0.0, 1.0 - decay * age)
        if tp.kind in (TurningPointKind.SETBACK, TurningPointKind.ESCALATION):
            tension += weight
        elif tp.kind == TurningPointKind.RESOLUTION:
            tension -= weight * 0.5
        else:
            tension += weight * 0.3
    return max(0.0, min(1.0, tension))


def _infer_phase(
    chapters_open: int,
    chapters_closed: int,
    tension: float,
) -> ArcPhase:
    """Infer the current arc phase."""
    total = chapters_open + chapters_closed
    if total == 0:
        return ArcPhase.INTRODUCTION
    if chapters_closed == 0:
        return ArcPhase.INTRODUCTION
    if tension > 0.7:
        return ArcPhase.CLIMAX
    if tension > 0.4:
        return ArcPhase.RISING
    if chapters_open == 0 and chapters_closed > 0:
        return ArcPhase.RESOLUTION
    if chapters_closed > 0 and tension < 0.2:
        return ArcPhase.FALLING
    return ArcPhase.RISING


# -- Narrative ---------------------------------------------------------------

class Narrative:
    """Level 10 temporal coherence engine.

    Maintains a coherent narrative of system activity over time.
    Organises events into chapters, detects turning points, tracks
    tension, and provides arc summaries.

    Usage::

        n = Narrative()
        ch = n.open_chapter('Setup phase')
        n.record_event(ch.id, 'User started session')
        n.record_turning_point(ch.id, TurningPointKind.BREAKTHROUGH, ev_id, 'Got it working')
        n.close_chapter(ch.id, outcome='Success')
        arc = n.arc()
    """

    __slots__ = (
        '_config', '_chapters', '_all_turning_points',
        '_event_count', '_handlers',
    )

    def __init__(self, config: Optional[NarrativeConfig] = None) -> None:
        self._config: NarrativeConfig = config or NarrativeConfig()
        self._chapters: Dict[str, Chapter] = {}
        self._all_turning_points: List[TurningPoint] = []
        self._event_count: int = 0
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}

    # -- Event emission ------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        """Dispatch an event to all registered handlers."""
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make
        # the next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
        for fn in list(self._handlers.get(event, [])):
            try:
                fn(data)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    # -- Chapter management --------------------------------------------------

    def open_chapter(self, title: str) -> Chapter:
        """Open a new narrative chapter.

        Args:
            title: Chapter title.

        Returns:
            The opened chapter.

        Raises:
            ValueError: If title is empty.
            RuntimeError: If max open chapters reached.
        """
        if not title or not title.strip():
            raise ValueError('Chapter title must not be empty')

        open_count = sum(
            1 for c in self._chapters.values()
            if c.status == ChapterStatus.OPEN
        )
        if open_count >= self._config.max_open_chapters:
            raise RuntimeError(
                f'Maximum open chapters ({self._config.max_open_chapters}) reached'
            )

        ch = Chapter(
            id=_next_chapter_id(),
            title=title,
            status=ChapterStatus.OPEN,
            events=[],
            turning_points=[],
            opened_at=time.monotonic(),
            closed_at=0.0,
        )
        self._chapters[ch.id] = ch
        self._emit('chapter:opened', {
            'id': ch.id,
            'title': title,
        })
        return ch

    def close_chapter(
        self,
        chapter_id: str,
        outcome: str = '',
    ) -> ChapterSummary:
        """Close a chapter and produce a summary.

        Args:
            chapter_id: The chapter to close.
            outcome: Optional outcome description.

        Returns:
            Summary of the closed chapter.

        Raises:
            KeyError: If chapter not found.
            RuntimeError: If chapter is not open.
        """
        ch = self._require_chapter(chapter_id)
        if ch.status != ChapterStatus.OPEN:
            raise RuntimeError(f'Chapter {chapter_id} is not open')

        ch.status = ChapterStatus.CLOSED
        ch.closed_at = time.monotonic()

        summary = ChapterSummary(
            chapter_id=ch.id,
            title=ch.title,
            event_count=len(ch.events),
            turning_points=len(ch.turning_points),
            duration=ch.closed_at - ch.opened_at,
            outcome=outcome,
        )
        self._emit('chapter:closed', {
            'id': ch.id,
            'title': ch.title,
            'event_count': len(ch.events),
            'outcome': outcome,
        })
        return summary

    def abandon_chapter(self, chapter_id: str) -> Chapter:
        """Abandon an open chapter.

        Args:
            chapter_id: The chapter to abandon.

        Returns:
            The abandoned chapter.

        Raises:
            KeyError: If chapter not found.
            RuntimeError: If chapter is not open.
        """
        ch = self._require_chapter(chapter_id)
        if ch.status != ChapterStatus.OPEN:
            raise RuntimeError(f'Chapter {chapter_id} is not open')

        ch.status = ChapterStatus.ABANDONED
        ch.closed_at = time.monotonic()
        self._emit('chapter:abandoned', {'id': ch.id})
        return ch

    def _require_chapter(self, chapter_id: str) -> Chapter:
        """Look up a chapter or raise."""
        if chapter_id not in self._chapters:
            raise KeyError(f'Chapter {chapter_id!r} not found')
        return self._chapters[chapter_id]

    # -- Event recording -----------------------------------------------------

    def record_event(
        self,
        chapter_id: str,
        description: str,
        significance: EventSignificance = EventSignificance.ROUTINE,
        actor: str = '',
        tags: Optional[Tuple[str, ...]] = None,
    ) -> NarrativeEvent:
        """Record an event in a chapter.

        Args:
            chapter_id: Target chapter.
            description: Event description.
            significance: Significance level.
            actor: Who/what caused the event.
            tags: Optional tags.

        Returns:
            The recorded event.

        Raises:
            KeyError: If chapter not found.
            RuntimeError: If chapter is not open.
            ValueError: If description is empty.
        """
        if not description or not description.strip():
            raise ValueError('Event description must not be empty')

        ch = self._require_chapter(chapter_id)
        if ch.status != ChapterStatus.OPEN:
            raise RuntimeError(f'Chapter {chapter_id} is not open')

        ev = NarrativeEvent(
            id=_next_event_id(),
            chapter_id=chapter_id,
            description=description,
            significance=significance,
            actor=actor,
            timestamp=time.monotonic(),
            tags=tags or (),
        )
        ch.events.append(ev)
        self._event_count += 1

        if len(ch.events) > self._config.max_events_per_chapter:
            ch.events = ch.events[-self._config.max_events_per_chapter:]

        self._emit('event:recorded', {
            'id': ev.id,
            'chapter_id': chapter_id,
            'significance': significance.value,
        })
        return ev

    # -- Turning points ------------------------------------------------------

    def record_turning_point(
        self,
        chapter_id: str,
        kind: TurningPointKind,
        event_id: str,
        description: str,
        impact: float = 0.5,
    ) -> TurningPoint:
        """Record a turning point in a chapter.

        Args:
            chapter_id: Target chapter.
            kind: Kind of turning point.
            event_id: The event that triggered this.
            description: Description.
            impact: Impact magnitude (0-1).

        Returns:
            The recorded turning point.

        Raises:
            KeyError: If chapter not found.
            ValueError: If description is empty.
        """
        if not description or not description.strip():
            raise ValueError('Turning point description must not be empty')

        ch = self._require_chapter(chapter_id)

        tp = TurningPoint(
            kind=kind,
            event_id=event_id,
            description=description,
            impact=max(0.0, min(1.0, impact)),
            timestamp=time.monotonic(),
        )
        ch.turning_points.append(tp)
        self._all_turning_points.append(tp)

        self._emit('turning_point:recorded', {
            'kind': kind.value,
            'chapter_id': chapter_id,
            'event_id': event_id,
            'impact': tp.impact,
        })
        return tp

    # -- Arc -----------------------------------------------------------------

    def arc(self) -> ArcSnapshot:
        """Compute the current narrative arc snapshot.

        Returns:
            Snapshot of the overall arc state.
        """
        open_chapters = [
            c for c in self._chapters.values()
            if c.status == ChapterStatus.OPEN
        ]
        closed_chapters = [
            c for c in self._chapters.values()
            if c.status == ChapterStatus.CLOSED
        ]

        tension = _compute_tension(
            self._all_turning_points, self._config.tension_decay,
        )
        phase = _infer_phase(
            len(open_chapters), len(closed_chapters), tension,
        )

        summary = (
            f'{len(self._chapters)} chapters '
            f'({len(open_chapters)} open, {len(closed_chapters)} closed), '
            f'{self._event_count} events, '
            f'{len(self._all_turning_points)} turning points. '
            f'Phase: {phase.value}, tension: {tension:.2f}'
        )

        return ArcSnapshot(
            phase=phase,
            chapters_total=len(self._chapters),
            chapters_open=len(open_chapters),
            chapters_closed=len(closed_chapters),
            events_total=self._event_count,
            turning_points_total=len(self._all_turning_points),
            tension=tension,
            summary=summary,
        )

    # -- Timeline ------------------------------------------------------------

    def timeline(
        self,
        chapter_id: Optional[str] = None,
        significance: Optional[EventSignificance] = None,
    ) -> List[NarrativeEvent]:
        """Return events in chronological order.

        Args:
            chapter_id: Filter by chapter.
            significance: Filter by significance.

        Returns:
            List of matching events.
        """
        if chapter_id is not None:
            ch = self._require_chapter(chapter_id)
            events = list(ch.events)
        else:
            events = []
            for ch in self._chapters.values():
                events.extend(ch.events)
            events.sort(key=lambda e: e.timestamp)

        if significance is not None:
            events = [e for e in events if e.significance == significance]

        return events

    def turning_points(
        self,
        chapter_id: Optional[str] = None,
        kind: Optional[TurningPointKind] = None,
    ) -> List[TurningPoint]:
        """Return turning points, optionally filtered.

        Args:
            chapter_id: Filter by chapter.
            kind: Filter by kind.

        Returns:
            List of matching turning points.
        """
        if chapter_id is not None:
            ch = self._require_chapter(chapter_id)
            tps = list(ch.turning_points)
        else:
            tps = list(self._all_turning_points)

        if kind is not None:
            tps = [tp for tp in tps if tp.kind == kind]

        return tps

    # -- Queries -------------------------------------------------------------

    def chapters(
        self,
        status: Optional[ChapterStatus] = None,
    ) -> List[Chapter]:
        """Return chapters, optionally filtered by status.

        Args:
            status: Filter by status.

        Returns:
            List of matching chapters.
        """
        result = list(self._chapters.values())
        if status is not None:
            result = [c for c in result if c.status == status]
        return result

    def get_chapter(self, chapter_id: str) -> Chapter:
        """Get a single chapter by ID.

        Raises:
            KeyError: If not found.
        """
        return self._require_chapter(chapter_id)

    def summarize_chapter(self, chapter_id: str) -> ChapterSummary:
        """Produce a summary for any chapter (open or closed).

        Args:
            chapter_id: The chapter to summarize.

        Returns:
            Chapter summary.

        Raises:
            KeyError: If not found.
        """
        ch = self._require_chapter(chapter_id)
        end = ch.closed_at if ch.closed_at > 0 else time.monotonic()
        return ChapterSummary(
            chapter_id=ch.id,
            title=ch.title,
            event_count=len(ch.events),
            turning_points=len(ch.turning_points),
            duration=end - ch.opened_at,
            outcome='open' if ch.status == ChapterStatus.OPEN else ch.status.value,
        )

    def status(self) -> NarrativeStatus:
        """Return current narrative engine status."""
        open_count = sum(
            1 for c in self._chapters.values()
            if c.status == ChapterStatus.OPEN
        )
        tension = _compute_tension(
            self._all_turning_points, self._config.tension_decay,
        )
        phase = _infer_phase(
            open_count,
            len(self._chapters) - open_count,
            tension,
        )
        return NarrativeStatus(
            chapters_total=len(self._chapters),
            chapters_open=open_count,
            events_total=self._event_count,
            turning_points_total=len(self._all_turning_points),
            current_phase=phase,
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a narrative event.

        Args:
            event: Event name (e.g. 'chapter:opened', 'event:recorded').
            fn: Callback function.

        Returns:
            Unsubscribe function.
        """
        if event not in self._handlers:
            self._handlers[event] = []
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)
        self._handlers[event].append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe


# -- Factory function --------------------------------------------------------

def narrative(config: Optional[NarrativeConfig] = None) -> Narrative:
    """Create a narrative instance."""
    return Narrative(config)


__all__ = [
    'narrative',
    'Narrative',
    'NarrativeConfig',
    'NarrativeStatus',
    'Chapter',
    'ChapterStatus',
    'ChapterSummary',
    'NarrativeEvent',
    'EventSignificance',
    'TurningPoint',
    'TurningPointKind',
    'ArcPhase',
    'ArcSnapshot',
]
