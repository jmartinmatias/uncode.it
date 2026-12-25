"""
mirror -- Level 10 Primitive

A mirror watches one system. Each decision traced is kept as it was given: what was decided, the
chain of reasoning, the alternatives. From the decisions the mirror finds biases (the same
preference again and again) and blind spots (what was never chosen, never tested, or dropped),
and it writes journal entries of what it found.

Spec: specs/level-10/mirror/SPEC.md. The rules are proved in Lean on a small model
(proofs/lean/Uncode/Level10.lean, section `mirror`); this code is tested against them and compared
with the Lean definitions by scripts/mirror_diff.py. It is not proved.

Rewritten 7 Dec 2026 to the design of the TypeScript mirror, the one nearest to the spec. Until
then this file was another brick under the same name: a register of capabilities and limitations
with a confidence each, self-assessments and snapshots. None of that is here now.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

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

class BiasKind(Enum):
    """The kinds of bias, in the order they come among biases of the same frequency."""
    CONFIRMATION = 'confirmation'
    RECENCY = 'recency'
    ANCHORING = 'anchoring'


class BlindSpotKind(Enum):
    """The kinds of blind spot, most severe first."""
    ASSUMED = 'assumed'
    UNEXPLORED = 'unexplored'
    NEGLECTED = 'neglected'


@dataclass(frozen=True, slots=True)
class ReasoningStep:
    """A single step in a reasoning chain."""
    description: str
    evidence: Tuple[str, ...] = ()
    confidence: float = 1.0
    id: str = ''
    timestamp: float = 0.0


@dataclass(frozen=True, slots=True)
class TracedDecision:
    """A traced decision with its full reasoning chain."""
    id: str
    system_id: str
    timestamp: float
    description: str
    outcome: str
    chain: Tuple[ReasoningStep, ...]
    alternatives: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Bias:
    """A preference the decisions show.

    pattern: what the decisions share: the outcome key, the shared evidence joined by ", ", or
    the first step. affected_decisions: their ids, oldest first.
    """
    kind: BiasKind
    pattern: str
    frequency: int
    affected_decisions: Tuple[str, ...]
    description: str


@dataclass(frozen=True, slots=True)
class BlindSpot:
    """What the decisions leave out. subject: the assumption, the area or the topic.

    last_considered (neglected only): the timestamp of the last decision that had a step of this
    description. reason is given for the unexplored ones.
    """
    kind: BlindSpotKind
    subject: str
    severity: str
    reason: str = ''
    last_considered: float = 0.0


@dataclass(frozen=True, slots=True)
class JournalEntry:
    """A journal entry: what the mirror had found when it was written."""
    id: str
    timestamp: float
    title: str
    reflection: str
    biases_found: Tuple[Bias, ...]
    blind_spots_found: Tuple[BlindSpot, ...]
    insight_count: int


@dataclass(frozen=True, slots=True)
class AttachableSystem:
    """System that the mirror attaches to."""
    id: str
    name: str
    domain: str = ''


@dataclass(frozen=True, slots=True)
class MirrorStatus:
    """Status summary: biases_detected and blind_spots_found are those of the last look."""
    attached: bool = False
    system_id: str = ''
    decisions_traced: int = 0
    biases_detected: int = 0
    blind_spots_found: int = 0
    journal_entries: int = 0


@dataclass
class MirrorConfig:
    """Configuration for the mirror.

    bias_threshold: how many decisions must show a preference for it to be a bias (default 3; a
    value that is not a whole number of 2 or more counts as 3).
    max_journal_entries: default 100; a value that is not a whole number of 1 or more counts as 100.
    now: the clock, in seconds (default time.time).
    """
    bias_threshold: Any = 3
    max_journal_entries: Any = 100
    now: Optional[Callable[[], float]] = None


# -- Pure helpers ------------------------------------------------------------

DEFAULT_BIAS_THRESHOLD = 3
DEFAULT_MAX_JOURNAL_ENTRIES = 100
WEAK_CONFIDENCE = 0.3  # a step below this confidence, with no evidence, is an untested assumption
SEVERITY = {BlindSpotKind.ASSUMED: 'high', BlindSpotKind.UNEXPLORED: 'medium', BlindSpotKind.NEGLECTED: 'low'}


def _whole_at_least(value: Any, least: int, otherwise: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return otherwise
    if isinstance(value, float) and (not math.isfinite(value) or value != int(value)):
        return otherwise
    return int(value) if value >= least else otherwise


def outcome_key(outcome: str) -> str:
    """The key of an outcome: its first three words, in lower case. Words are split at single spaces."""
    return ' '.join(outcome.lower().split(' ')[:3])


def _unique(xs: Iterable[str]) -> List[str]:
    return list(dict.fromkeys(xs))


def _groups(pairs: Iterable[Tuple[str, str]]) -> List[Tuple[str, List[str]]]:
    """The values in the order first seen, each with the ids of the decisions that have it."""
    by_key: Dict[str, List[str]] = {}
    for key, ident in pairs:
        by_key.setdefault(key, []).append(ident)
    return list(by_key.items())


def _evidence_of(d: TracedDecision) -> List[str]:
    return [e for s in d.chain for e in s.evidence]


def shared_evidence(a: TracedDecision, b: TracedDecision, c: TracedDecision) -> List[str]:
    """The evidence that at least two of three decisions rely on, in the order first seen."""
    ea, eb, ec = set(_evidence_of(a)), set(_evidence_of(b)), set(_evidence_of(c))
    return _unique(e for e in _evidence_of(a) + _evidence_of(b) + _evidence_of(c)
                   if (e in ea) + (e in eb) + (e in ec) >= 2)


def find_biases(decisions: Sequence[TracedDecision], threshold: Any = DEFAULT_BIAS_THRESHOLD) -> List[Bias]:
    """The biases a list of decisions shows, most frequent first; among those of the same
    frequency the confirmation ones, then recency, then anchoring, each in the order first seen.

    - confirmation: at least `threshold` decisions whose outcomes have the same key;
    - recency: some evidence is relied on by at least two of the last three decisions;
    - anchoring: at least `threshold` decisions whose chains start with the same step.
    With fewer than `threshold` decisions there is none.
    """
    th = _whole_at_least(threshold, 2, DEFAULT_BIAS_THRESHOLD)
    if len(decisions) < th:
        return []
    found: List[Bias] = []

    for pattern, ids in _groups((outcome_key(d.outcome), d.id) for d in decisions):
        if len(ids) >= th:
            found.append(Bias(BiasKind.CONFIRMATION, pattern, len(ids), tuple(ids),
                              f"Repeated preference for outcomes matching '{pattern}' ({len(ids)} times)"))

    if len(decisions) >= 3:
        recent = list(decisions[-3:])
        shared = shared_evidence(recent[0], recent[1], recent[2])
        if shared:
            found.append(Bias(BiasKind.RECENCY, ', '.join(shared), 3, tuple(d.id for d in recent),
                              'Last 3 decisions rely on overlapping evidence, suggesting recency bias'))

    for anchor, ids in _groups((d.chain[0].description, d.id) for d in decisions if d.chain):
        if len(ids) >= th:
            found.append(Bias(BiasKind.ANCHORING, anchor, len(ids), tuple(ids),
                              f"Decisions anchored on '{anchor}' ({len(ids)} decisions start from same premise)"))

    return sorted(found, key=lambda b: -b.frequency)  # stable: those of the same frequency stay in the order above


def find_blind_spots_in(decisions: Sequence[TracedDecision]) -> List[BlindSpot]:
    """The blind spots a list of decisions shows, most severe first, each once.

    - assumed (high): the description of a step with a confidence below 0.3 and no evidence;
    - unexplored (medium): an alternative that is the outcome of no decision;
    - neglected (low), with four decisions or more: the description of a step of the first half
      of the decisions that no step of the second half has.
    """
    spots: List[BlindSpot] = []

    weak = [s.description for d in decisions for s in d.chain
            if s.confidence < WEAK_CONFIDENCE and len(s.evidence) == 0]
    for assumption in _unique(weak):
        spots.append(BlindSpot(BlindSpotKind.ASSUMED, assumption, 'high'))

    chosen = {d.outcome for d in decisions}
    for area in _unique(a for d in decisions for a in d.alternatives):
        if area not in chosen:
            spots.append(BlindSpot(BlindSpotKind.UNEXPLORED, area, 'medium',
                                   reason=f"Alternative '{area}' was listed but never selected"))

    if len(decisions) >= 4:
        midpoint = len(decisions) // 2
        early = decisions[:midpoint]
        late = {s.description for d in decisions[midpoint:] for s in d.chain}
        for topic in _unique(s.description for d in early for s in d.chain):
            if topic in late:
                continue
            last = 0.0
            for d in early:
                if any(s.description == topic for s in d.chain):
                    last = d.timestamp
            spots.append(BlindSpot(BlindSpotKind.NEGLECTED, topic, 'low', last_considered=last))
    return spots


def _strings(value: Any, what: str) -> Tuple[str, ...]:
    """A tuple of the strings given; a single string is not a list of strings."""
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise ValueError(f'{what} must be a list of strings')
    if not all(isinstance(x, str) for x in value):
        raise ValueError(f'{what} must be a list of strings')
    return tuple(value)


def _frozen_step(s: Any, i: int) -> ReasoningStep:
    """A copy of a step that nothing can change, or an error saying what is wrong with it."""
    if not isinstance(s, ReasoningStep):
        raise ValueError(f'Reasoning step {i} must be a ReasoningStep')
    if not isinstance(s.description, str):
        raise ValueError(f'Reasoning step {i}: description must be a string')
    c = s.confidence
    if isinstance(c, bool) or not isinstance(c, (int, float)) or not (0 <= c <= 1):
        raise ValueError(f'Reasoning step {i}: confidence must be a number from 0 to 1')
    return ReasoningStep(description=s.description, evidence=_strings(s.evidence, f'Reasoning step {i}: evidence'),
                         confidence=c, id=s.id, timestamp=s.timestamp)


def _bias_id(b: Bias) -> Tuple[BiasKind, str]:
    """What makes two biases the same: the kind and what the decisions share. There is one recency bias."""
    return (b.kind, '' if b.kind is BiasKind.RECENCY else b.pattern)


# -- Mirror ------------------------------------------------------------------

class Mirror:
    """Level 10 self-modeling engine.

    Usage::

        m = Mirror()
        m.attach(AttachableSystem('sys-1', 'router'))
        m.trace_decision('Pick a route', 'chose the short one', [ReasoningStep('compare', ('map',), 0.9)])
        m.detect_biases(); m.find_blind_spots()
        m.write_journal('Today')
    """

    __slots__ = (
        '_threshold', '_max_journal', '_now', '_system', '_decisions', '_biases', '_blind_spots',
        '_journal', '_seen_biases', '_seen_spots', '_decision_counter', '_journal_counter', '_handlers',
    )

    def __init__(self, config: Optional[MirrorConfig] = None) -> None:
        config = config or MirrorConfig()
        self._threshold: int = _whole_at_least(config.bias_threshold, 2, DEFAULT_BIAS_THRESHOLD)
        self._max_journal: int = _whole_at_least(config.max_journal_entries, 1, DEFAULT_MAX_JOURNAL_ENTRIES)
        self._now: Callable[[], float] = config.now if callable(config.now) else time.time
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}
        self._forget()

    def _forget(self) -> None:
        self._system: Optional[AttachableSystem] = None
        self._decisions: List[TracedDecision] = []
        self._biases: List[Bias] = []
        self._blind_spots: List[BlindSpot] = []
        self._journal: List[JournalEntry] = []
        self._seen_biases: set = set()
        self._seen_spots: set = set()
        self._decision_counter = 0
        self._journal_counter = 0

    # -- Event emission ------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        """Dispatch an event to all registered handlers."""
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

    def _require_attached(self) -> AttachableSystem:
        if self._system is None:
            raise RuntimeError('No system attached. Call attach() first.')
        return self._system

    # -- Attaching -----------------------------------------------------------

    def attach(self, system: AttachableSystem) -> None:
        """Attach to a system for observation.

        Raises:
            ValueError: If the system has no id or no name.
            RuntimeError: If a system is attached already (one mirror watches one system).
        """
        sid, name = getattr(system, 'id', None), getattr(system, 'name', None)
        if system is None or (sid is None and name is None):
            raise ValueError('System must have an id and a name')
        if not isinstance(sid, str) or not sid:
            raise ValueError('System id must be a non-empty string')
        if not isinstance(name, str) or not name:
            raise ValueError('System name must be a non-empty string')
        if self._system is not None:
            raise RuntimeError(f"Already attached to system '{self._system.id}'. Call destroy() first.")
        domain = getattr(system, 'domain', '')
        self._system = AttachableSystem(sid, name, domain if isinstance(domain, str) else '')
        self._emit('system:attached', {'system': self._system})

    # -- Tracing -------------------------------------------------------------

    def trace_decision(
        self,
        description: str,
        outcome: str,
        chain: Sequence[ReasoningStep],
        alternatives: Sequence[str] = (),
    ) -> TracedDecision:
        """Trace a decision with a reasoning chain. The decision kept is a copy nothing can change.

        Raises:
            RuntimeError: If no system is attached.
            ValueError: If the description or outcome is no string, the chain is empty, a step is
                not well made (confidence from 0 to 1, evidence a list of strings), or the
                alternatives are not a list of strings.
        """
        sys_ = self._require_attached()
        if not isinstance(description, str):
            raise ValueError('Decision description must be a string')
        if not isinstance(outcome, str):
            raise ValueError('Decision outcome must be a string')
        if not isinstance(chain, (list, tuple)) or len(chain) == 0:
            raise ValueError('Reasoning chain must contain at least one step')
        alts = _strings(alternatives, 'Alternatives')
        steps = tuple(_frozen_step(s, i) for i, s in enumerate(chain))
        self._decision_counter += 1
        decision = TracedDecision(
            id=f'dec-{self._decision_counter}',
            system_id=sys_.id,
            timestamp=self._now(),
            description=description,
            outcome=outcome,
            chain=steps,
            alternatives=alts,
        )
        self._decisions.append(decision)
        self._emit('decision:traced', {'decision': decision})
        return decision

    # -- Looking -------------------------------------------------------------

    def detect_biases(self) -> List[Bias]:
        """The biases the decisions show now, most frequent first. Each is told of once ('bias:detected')."""
        self._require_attached()
        found = find_biases(self._decisions, self._threshold)
        fresh = [b for b in found if _bias_id(b) not in self._seen_biases]
        self._seen_biases.update(_bias_id(b) for b in fresh)
        self._biases = found
        for b in fresh:
            self._emit('bias:detected', {'bias': b})
        return list(found)

    def find_blind_spots(self) -> List[BlindSpot]:
        """The blind spots the decisions show now, most severe first. Each is told of once ('blindspot:found')."""
        self._require_attached()
        found = find_blind_spots_in(self._decisions)
        fresh = [s for s in found if (s.kind, s.subject) not in self._seen_spots]
        self._seen_spots.update((s.kind, s.subject) for s in fresh)
        self._blind_spots = found
        for s in fresh:
            self._emit('blindspot:found', {'blind_spot': s})
        return list(found)

    # -- Journal -------------------------------------------------------------

    def write_journal(self, title: str) -> JournalEntry:
        """Write a journal entry of what was last found.

        Raises:
            RuntimeError: If no system is attached.
            ValueError: If the title is empty.
        """
        self._require_attached()
        if not isinstance(title, str) or not title:
            raise ValueError('Journal title must be a non-empty string')

        biases = tuple(self._biases)
        spots = tuple(self._blind_spots)
        count = len(self._decisions)
        kinds = _unique(b.kind.value for b in biases)
        if count == 0:
            reflection = 'No decisions traced yet. The system awaits observation.'
        else:
            reflection = (
                f'Reflected on {count} decision(s). Found {len(biases)} bias(es) and {len(spots)} blind spot(s). '
                f"Key patterns: {', '.join(kinds) or 'none detected'}."
            )

        self._journal_counter += 1
        entry = JournalEntry(
            id=f'jrn-{self._journal_counter}',
            timestamp=self._now(),
            title=title,
            reflection=reflection,
            biases_found=biases,
            blind_spots_found=spots,
            insight_count=len(biases) + len(spots),
        )
        self._journal.append(entry)
        if len(self._journal) > self._max_journal:
            self._journal = self._journal[-self._max_journal:]
        self._emit('journal:written', {'entry': entry})
        return entry

    # -- Queries -------------------------------------------------------------

    def decisions(self) -> List[TracedDecision]:
        """All traced decisions, oldest first."""
        return list(self._decisions)

    def biases(self) -> List[Bias]:
        """The biases of the last detection."""
        return list(self._biases)

    def blind_spots(self) -> List[BlindSpot]:
        """The blind spots of the last search."""
        return list(self._blind_spots)

    def journal(self) -> List[JournalEntry]:
        """The journal entries kept, oldest first."""
        return list(self._journal)

    def status(self) -> MirrorStatus:
        """Return current mirror status."""
        return MirrorStatus(
            attached=self._system is not None,
            system_id=self._system.id if self._system is not None else '',
            decisions_traced=len(self._decisions),
            biases_detected=len(self._biases),
            blind_spots_found=len(self._blind_spots),
            journal_entries=len(self._journal),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a mirror event.

        Args:
            event: 'system:attached', 'decision:traced', 'bias:detected', 'blindspot:found'
                or 'journal:written'.
            fn: Callback function, given a dict.

        Returns:
            Unsubscribe function.
        """
        handlers = self._handlers.setdefault(event, [])
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)  # noqa: E731
        handlers.append(entry)

        def unsubscribe() -> None:
            try:
                handlers.remove(entry)
            except ValueError:
                pass
        return unsubscribe

    def destroy(self) -> None:
        """Forget the system, the decisions, what was found, the journal and the listeners."""
        self._forget()
        self._handlers = {}


# -- Factory function --------------------------------------------------------

def mirror(config: Optional[MirrorConfig] = None) -> Mirror:
    """Create a mirror instance."""
    return Mirror(config)


__all__ = [
    'mirror',
    'Mirror',
    'MirrorConfig',
    'MirrorStatus',
    'AttachableSystem',
    'ReasoningStep',
    'TracedDecision',
    'Bias',
    'BiasKind',
    'BlindSpot',
    'BlindSpotKind',
    'JournalEntry',
    'find_biases',
    'find_blind_spots_in',
    'shared_evidence',
    'outcome_key',
]
