"""
observer -- Level 8 Primitive

Meta-analysis across ecosystems. Monitors registries and federations,
detects composition patterns (which primitives are commonly used together),
and generates actionable insights: merge candidates, deprecation candidates,
and quality trends.

Composes from L7: registry (primitive catalogs to observe),
                  federation (ecosystems to monitor)
Composes from L4: event-bus (observation events)
Composes from L2: matcher (pattern detection)
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from functools import reduce
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Set, Tuple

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

class InsightKind(Enum):
    """Classification of generated insights."""
    MERGE_CANDIDATE = 'merge-candidate'
    DEPRECATION_CANDIDATE = 'deprecation-candidate'
    QUALITY_TREND = 'quality-trend'
    COMPOSITION_HOTSPOT = 'composition-hotspot'
    COVERAGE_GAP = 'coverage-gap'


class AnomalyKind(Enum):
    """Classification of detected anomalies."""
    SCORE_DROP = 'score-drop'
    ORPHAN_PRIMITIVE = 'orphan-primitive'
    CIRCULAR_DEPENDENCY = 'circular-dependency'
    OVER_COMPOSITION = 'over-composition'
    SCORE_OUTLIER = 'score-outlier'


@dataclass(frozen=True, slots=True)
class PrimitiveSnapshot:
    """Immutable snapshot of a primitive's state at observation time."""
    name: str
    level: int
    lang: str
    score: Optional[float] = None
    composes_from: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    dependents_count: int = 0
    deprecated: bool = False


@dataclass(frozen=True, slots=True)
class CompositionPattern:
    """A detected pattern of primitives commonly composed together."""
    primitives: FrozenSet[str]
    frequency: int
    avg_score: float
    ecosystems: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Insight:
    """An actionable insight generated from meta-analysis."""
    kind: InsightKind
    title: str
    description: str
    primitives: Tuple[str, ...] = ()
    confidence: float = 0.0
    created_at: float = 0.0


@dataclass(frozen=True, slots=True)
class Anomaly:
    """A detected anomaly in the ecosystem."""
    kind: AnomalyKind
    primitive: str
    description: str
    severity: float = 0.0
    detected_at: float = 0.0


@dataclass
class EcosystemSnapshot:
    """A point-in-time snapshot of an entire ecosystem."""
    name: str
    primitives: List[PrimitiveSnapshot] = field(default_factory=list)
    observed_at: float = 0.0


@dataclass
class ObserverStatus:
    """Current status of the observer."""
    ecosystems_monitored: int = 0
    total_snapshots: int = 0
    patterns_detected: int = 0
    insights_generated: int = 0
    anomalies_detected: int = 0


@dataclass
class ObserverConfig:
    """Configuration for the observer."""
    pattern_threshold: int = 3  # contexts a pair must appear in to be a pattern
    deprecation_threshold: int = 1  # a live primitive used by fewer contexts is a deprecation candidate
    anomaly_score_drop_threshold: float = 1.0
    max_composition_depth: int = 5


# -- Helpers -----------------------------------------------------------------

class Observer:
    """Level 8 meta-analysis engine across ecosystems.

    Monitors registries and federations, detects composition patterns,
    and generates actionable insights about the primitive ecosystem.

    Usage::

        obs = Observer()
        obs.add_ecosystem('main', snapshots)
        patterns = obs.detect_patterns()
        insights = obs.generate_insights()
    """

    __slots__ = (
        '_config', '_ecosystems', '_patterns', '_insights',
        '_anomalies', '_handlers', '_history',
    )

    def __init__(self, config: Optional[ObserverConfig] = None) -> None:
        self._config: ObserverConfig = config or ObserverConfig()
        self._ecosystems: Dict[str, EcosystemSnapshot] = {}
        self._patterns: List[CompositionPattern] = []
        self._insights: List[Insight] = []
        self._anomalies: List[Anomaly] = []
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}
        self._history: Dict[str, List[EcosystemSnapshot]] = {}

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

    # -- Ecosystem management ------------------------------------------------

    def add_ecosystem(
        self,
        name: str,
        primitives: List[PrimitiveSnapshot],
    ) -> EcosystemSnapshot:
        """Register or update an ecosystem snapshot for observation.

        Args:
            name: Identifier for the ecosystem.
            primitives: Current state of all primitives in the ecosystem.

        Returns:
            The recorded ecosystem snapshot.

        Raises:
            ValueError: If name is empty.
        """
        if not name or not name.strip():
            raise ValueError('Ecosystem name must not be empty')

        snapshot = EcosystemSnapshot(
            name=name,
            primitives=list(primitives),
            observed_at=time.monotonic(),
        )
        self._ecosystems[name] = snapshot

        if name not in self._history:
            self._history[name] = []
        self._history[name].append(snapshot)

        self._emit('ecosystem:added', {'name': name, 'primitives': len(primitives)})
        return snapshot

    def remove_ecosystem(self, name: str) -> bool:
        """Remove an ecosystem from observation.

        Args:
            name: Ecosystem identifier.

        Returns:
            True if removed, False if not found.
        """
        if name in self._ecosystems:
            del self._ecosystems[name]
            self._emit('ecosystem:removed', {'name': name})
            return True
        return False

    def ecosystem_names(self) -> List[str]:
        """Return names of all monitored ecosystems."""
        return list(self._ecosystems.keys())

    # -- Pattern detection ---------------------------------------------------

    # The rules proved in Lean (Level8.lean, `observer_*`). Until 29 Nov 2026: a pair was counted
    # once for each time it came in a composition, so a primitive listed twice made a "pair" with
    # itself; the threshold was 2, not the spec's 3; patterns of the same frequency came in no set
    # order and did not say their ecosystems; merge candidates were pairs of primitives with alike
    # compositions, not frequent patterns; deprecation candidates were primitives with a low score
    # and no dependents, not primitives little used; and no score was looked at as an outlier.

    def _contexts(self) -> List[Tuple[str, PrimitiveSnapshot]]:
        """Every observed primitive with its ecosystem, in the order the ecosystems were added."""
        return [(eco.name, p) for eco in self._ecosystems.values() for p in eco.primitives]

    def _key(self, n: str) -> str:
        """Names in order: as text."""
        return n

    def detect_patterns(self) -> List[CompositionPattern]:
        """The pairs of different primitives that at least `pattern_threshold` contexts (observed
        primitives) compose from, most frequent first, ties in the order of the names."""
        counts: Dict[Tuple[str, str], List[Tuple[str, PrimitiveSnapshot]]] = {}
        for eco, prim in self._contexts():
            deps = sorted(set(prim.composes_from), key=self._key)
            for i in range(len(deps)):
                for j in range(i + 1, len(deps)):
                    counts.setdefault((deps[i], deps[j]), []).append((eco, prim))

        patterns: List[CompositionPattern] = []
        for (a, b), ctx in sorted(counts.items(), key=lambda kv: (self._key(kv[0][0]), self._key(kv[0][1]))):
            if len(ctx) < self._config.pattern_threshold:
                continue
            scores = [p.score for _, p in ctx if p.score is not None]
            pattern = CompositionPattern(
                primitives=frozenset({a, b}),
                frequency=len(ctx),
                avg_score=round(sum(scores) / len(scores), 2) if scores else 0.0,
                ecosystems=tuple(sorted({e for e, _ in ctx}, key=self._key)),
            )
            patterns.append(pattern)
            self._emit('pattern:detected', {'primitives': [a, b], 'frequency': len(ctx)})

        patterns.sort(key=lambda p: p.frequency, reverse=True)  # stable: ties stay in name order
        self._patterns = patterns
        return list(patterns)

    def merge_candidates(self) -> List[CompositionPattern]:
        """The patterns seen in more than twice `pattern_threshold` contexts whose two primitives
        share a tag (overlapping responsibilities)."""
        tags: Dict[str, Set[str]] = {}
        for _, p in self._contexts():
            tags.setdefault(p.name, set()).update(p.tags)
        out = []
        for pat in self.detect_patterns():
            a, b = sorted(pat.primitives, key=self._key)
            if pat.frequency > 2 * self._config.pattern_threshold and tags.get(a, set()) & tags.get(b, set()):
                out.append(pat)
        return out

    def deprecation_candidates(self) -> List[str]:
        """The live primitives that fewer than `deprecation_threshold` contexts compose from, in the
        order of the names."""
        ctx = self._contexts()
        live = {p.name for _, p in ctx if not p.deprecated}
        usage = {n: sum(1 for _, p in ctx if n in p.composes_from) for n in live}
        return sorted((n for n in live if usage[n] < self._config.deprecation_threshold), key=self._key)

    def score_outliers(self) -> List[str]:
        """The primitives whose score is more than two standard deviations from the mean, in context
        order. Three is the fewest scores it computes for, six the fewest it can flag one among: of
        n scores none is more than sqrt(n - 1) deviations from their mean, which is two at n = 5.
        Compared as (n x - S)^2 > 4 (n Q - S^2), exact on whole numbers from 0 to 1,000, up to 500 of
        them. On fractions rounding can flag a score at exactly two, as the last of 0.4, 0.4, 0.4,
        0.4, 0.41. A deviation of about 1/30,000 of the scores or less counts as none: 12001 after
        five of 12000 is not flagged."""
        ctx = [p for _, p in self._contexts() if p.score is not None]
        xs = [p.score for p in ctx]
        n, s, q = len(xs), sum(xs), sum(x * x for x in xs)
        spread = n * q - s * s
        if n < 3 or spread <= 1e-9 * max(1.0, q * n):
            return []
        return [p.name for p in ctx if (n * p.score - s) ** 2 > 4 * spread * (1 + 1e-12)]

    # -- Insight generation --------------------------------------------------

    def generate_insights(self) -> List[Insight]:
        """Generate actionable insights from current ecosystem state.

        Produces merge candidates, deprecation candidates, quality trends,
        and composition hotspots.

        Returns:
            List of generated insights.
        """
        insights: List[Insight] = []
        now = time.monotonic()


        # Merge candidates: frequent patterns whose primitives share a tag
        for pat in self.merge_candidates():
            names = sorted(pat.primitives, key=self._key)
            insights.append(Insight(
                kind=InsightKind.MERGE_CANDIDATE, title=f'Merge candidate: {" + ".join(names)}',
                description=f'{" + ".join(names)} are composed together {pat.frequency} times and share a tag',
                primitives=tuple(names), confidence=min(pat.frequency / (4.0 * max(1, self._config.pattern_threshold)), 1.0),
                created_at=now))

        # Deprecation candidates: little used
        for n in self.deprecation_candidates():
            insights.append(Insight(
                kind=InsightKind.DEPRECATION_CANDIDATE, title=f'Deprecation candidate: {n}',
                description=f'{n} is used by fewer than {self._config.deprecation_threshold} observed primitives',
                primitives=(n,), confidence=1.0, created_at=now))

        # Quality trends from history
        insights.extend(self._find_quality_trends(now))

        # Composition hotspots from detected patterns
        insights.extend(self._find_composition_hotspots(now))

        for insight in insights:
            self._emit('insight:new', {
                'kind': insight.kind.value,
                'title': insight.title,
            })

        self._insights.extend(insights)
        return list(insights)

    def _all_primitives(self) -> List[PrimitiveSnapshot]:
        """Collect all primitives across all ecosystems."""
        result: List[PrimitiveSnapshot] = []
        for eco in self._ecosystems.values():
            result.extend(eco.primitives)
        return result

    def _find_quality_trends(self, now: float) -> List[Insight]:
        """Detect quality trends across ecosystem history."""
        insights: List[Insight] = []

        for name, snapshots in self._history.items():
            if len(snapshots) < 2:
                continue
            prev = snapshots[-2]
            curr = snapshots[-1]

            prev_scores = [p.score for p in prev.primitives if p.score is not None]
            curr_scores = [p.score for p in curr.primitives if p.score is not None]

            if not prev_scores or not curr_scores:
                continue

            prev_avg = sum(prev_scores) / len(prev_scores)
            curr_avg = sum(curr_scores) / len(curr_scores)
            delta = curr_avg - prev_avg

            if abs(delta) > 0.1:
                direction = 'improving' if delta > 0 else 'declining'
                insights.append(Insight(
                    kind=InsightKind.QUALITY_TREND,
                    title=f'Quality {direction} in {name}',
                    description=(
                        f'Average score moved from {prev_avg:.2f} '
                        f'to {curr_avg:.2f} ({delta:+.2f})'
                    ),
                    confidence=min(abs(delta) / 2.0, 1.0),
                    created_at=now,
                ))
        return insights

    def _find_composition_hotspots(self, now: float) -> List[Insight]:
        """Identify highly-reused composition patterns as hotspots."""
        insights: List[Insight] = []
        for pattern in self._patterns:
            if pattern.frequency >= self._config.pattern_threshold * 2:
                names = sorted(pattern.primitives)
                insights.append(Insight(
                    kind=InsightKind.COMPOSITION_HOTSPOT,
                    title=f'Composition hotspot: {" + ".join(names)}',
                    description=(
                        f'{" + ".join(names)} are composed together '
                        f'{pattern.frequency} times'
                    ),
                    primitives=tuple(names),
                    confidence=min(pattern.frequency / 10.0, 1.0),
                    created_at=now,
                ))
        return insights

    # -- Anomaly detection ---------------------------------------------------

    def detect_anomalies(self) -> List[Anomaly]:
        """Detect anomalies across all monitored ecosystems.

        Finds score drops, orphan primitives, circular dependencies,
        and over-composition.

        Returns:
            List of detected anomalies.
        """
        anomalies: List[Anomaly] = []
        now = time.monotonic()

        all_prims = self._all_primitives()
        all_names = {p.name for p in all_prims}

        for prim in all_prims:
            # Orphan: composes from something that doesn't exist
            for dep in prim.composes_from:
                if dep not in all_names:
                    anomaly = Anomaly(
                        kind=AnomalyKind.ORPHAN_PRIMITIVE,
                        primitive=prim.name,
                        description=f'{prim.name} depends on missing {dep}',
                        severity=0.8,
                        detected_at=now,
                    )
                    anomalies.append(anomaly)

            # Over-composition: too many dependencies
            if len(prim.composes_from) > self._config.max_composition_depth:
                anomaly = Anomaly(
                    kind=AnomalyKind.OVER_COMPOSITION,
                    primitive=prim.name,
                    description=(
                        f'{prim.name} composes from '
                        f'{len(prim.composes_from)} primitives '
                        f'(limit: {self._config.max_composition_depth})'
                    ),
                    severity=0.6,
                    detected_at=now,
                )
                anomalies.append(anomaly)

        # Score drops across history
        anomalies.extend(self._detect_score_drops(now))

        # Scores more than two standard deviations from the mean
        for n in self.score_outliers():
            anomalies.append(Anomaly(kind=AnomalyKind.SCORE_OUTLIER, primitive=n,
                                     description=f'{n} scores more than two standard deviations from the mean',
                                     severity=0.7, detected_at=now))

        for anomaly in anomalies:
            self._emit('anomaly:detected', {
                'kind': anomaly.kind.value,
                'primitive': anomaly.primitive,
            })

        self._anomalies.extend(anomalies)
        return list(anomalies)

    def _detect_score_drops(self, now: float) -> List[Anomaly]:
        """Detect individual primitive score drops between snapshots."""
        anomalies: List[Anomaly] = []
        threshold = self._config.anomaly_score_drop_threshold

        for snapshots in self._history.values():
            if len(snapshots) < 2:
                continue
            prev_map = {p.name: p.score for p in snapshots[-2].primitives
                        if p.score is not None}
            for prim in snapshots[-1].primitives:
                if prim.score is None or prim.name not in prev_map:
                    continue
                drop = prev_map[prim.name] - prim.score
                if drop >= threshold:
                    anomalies.append(Anomaly(
                        kind=AnomalyKind.SCORE_DROP,
                        primitive=prim.name,
                        description=(
                            f'{prim.name} score dropped by {drop:.1f} '
                            f'(from {prev_map[prim.name]:.1f} to {prim.score:.1f})'
                        ),
                        severity=min(drop / 5.0, 1.0),
                        detected_at=now,
                    ))
        return anomalies

    # -- The spec's names, beside the ones the code already had (added 30 Nov 2026) --

    def observe(self, name: str, primitives: List[PrimitiveSnapshot]) -> EcosystemSnapshot:
        """The spec's name for add_ecosystem."""
        return self.add_ecosystem(name, primitives)

    def unobserve(self, name: str) -> bool:
        """The spec's name for remove_ecosystem."""
        return self.remove_ecosystem(name)

    def stop(self) -> None:
        """The spec's stop. This observer runs no cycle of its own (each analysis is asked for), so
        there is nothing to stop; the method is here so that code written to the spec runs."""

    # -- Status and queries --------------------------------------------------

    def patterns(self) -> List[CompositionPattern]:
        """Return all detected composition patterns."""
        return list(self._patterns)

    def insights(self) -> List[Insight]:
        """Return all generated insights."""
        return list(self._insights)

    def anomalies(self) -> List[Anomaly]:
        """Return all detected anomalies."""
        return list(self._anomalies)

    def status(self) -> ObserverStatus:
        """Return current observer status."""
        return ObserverStatus(
            ecosystems_monitored=len(self._ecosystems),
            total_snapshots=reduce(
                lambda a, b: a + b,
                (len(s) for s in self._history.values()),
                0,
            ),
            patterns_detected=len(self._patterns),
            insights_generated=len(self._insights),
            anomalies_detected=len(self._anomalies),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to an observer event.

        Args:
            event: Event name (e.g. 'pattern:detected', 'insight:new').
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

def observer(config: Optional[ObserverConfig] = None) -> Observer:
    """Create an observer instance."""
    return Observer(config)


__all__ = [
    'observer',
    'Observer',
    'ObserverConfig',
    'ObserverStatus',
    'PrimitiveSnapshot',
    'CompositionPattern',
    'Insight',
    'InsightKind',
    'Anomaly',
    'AnomalyKind',
    'EcosystemSnapshot',
]
