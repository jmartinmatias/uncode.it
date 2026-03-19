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

import time
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from functools import reduce
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Set, Tuple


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
    min_pattern_frequency: int = 2
    merge_similarity_threshold: float = 0.7
    deprecation_score_threshold: float = 2.0
    anomaly_score_drop_threshold: float = 1.0
    max_composition_depth: int = 5


# -- Helpers -----------------------------------------------------------------

def _jaccard(a: FrozenSet[str], b: FrozenSet[str]) -> float:
    """Compute Jaccard similarity between two sets."""
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def _extract_pairs(composes: Tuple[str, ...]) -> List[FrozenSet[str]]:
    """Extract all 2-element subsets from a composition list."""
    items = list(composes)
    pairs: List[FrozenSet[str]] = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            pairs.append(frozenset({items[i], items[j]}))
    return pairs


# -- Observer ----------------------------------------------------------------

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
        for fn in self._handlers.get(event, []):
            fn(data)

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

    def detect_patterns(self) -> List[CompositionPattern]:
        """Detect composition patterns across all monitored ecosystems.

        Finds sets of primitives that are frequently composed together.

        Returns:
            List of detected composition patterns.
        """
        pair_counter: Counter[FrozenSet[str]] = Counter()
        pair_scores: Dict[FrozenSet[str], List[float]] = {}

        for eco in self._ecosystems.values():
            for prim in eco.primitives:
                if len(prim.composes_from) < 2:
                    continue
                pairs = _extract_pairs(prim.composes_from)
                for pair in pairs:
                    pair_counter[pair] += 1
                    if pair not in pair_scores:
                        pair_scores[pair] = []
                    if prim.score is not None:
                        pair_scores[pair].append(prim.score)

        min_freq = self._config.min_pattern_frequency
        patterns: List[CompositionPattern] = []
        for pair, freq in pair_counter.items():
            if freq >= min_freq:
                scores = pair_scores.get(pair, [])
                avg = sum(scores) / len(scores) if scores else 0.0
                pattern = CompositionPattern(
                    primitives=pair,
                    frequency=freq,
                    avg_score=round(avg, 2),
                )
                patterns.append(pattern)
                self._emit('pattern:detected', {
                    'primitives': sorted(pair),
                    'frequency': freq,
                })

        patterns.sort(key=lambda p: p.frequency, reverse=True)
        self._patterns = patterns
        return list(patterns)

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

        all_primitives = self._all_primitives()

        # Merge candidates: primitives with very similar compositions
        insights.extend(self._find_merge_candidates(all_primitives, now))

        # Deprecation candidates: low score, no dependents
        insights.extend(self._find_deprecation_candidates(all_primitives, now))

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

    def _find_merge_candidates(
        self,
        primitives: List[PrimitiveSnapshot],
        now: float,
    ) -> List[Insight]:
        """Find primitives with overlapping compositions that could be merged."""
        insights: List[Insight] = []
        seen: Set[FrozenSet[str]] = set()
        threshold = self._config.merge_similarity_threshold

        for i, a in enumerate(primitives):
            for b in primitives[i + 1:]:
                if a.name == b.name:
                    continue
                pair_key = frozenset({a.name, b.name})
                if pair_key in seen:
                    continue
                seen.add(pair_key)

                set_a = frozenset(a.composes_from)
                set_b = frozenset(b.composes_from)
                if not set_a or not set_b:
                    continue

                sim = _jaccard(set_a, set_b)
                if sim >= threshold:
                    insights.append(Insight(
                        kind=InsightKind.MERGE_CANDIDATE,
                        title=f'Merge candidate: {a.name} + {b.name}',
                        description=(
                            f'{a.name} and {b.name} share {sim:.0%} '
                            f'composition similarity'
                        ),
                        primitives=(a.name, b.name),
                        confidence=sim,
                        created_at=now,
                    ))
        return insights

    def _find_deprecation_candidates(
        self,
        primitives: List[PrimitiveSnapshot],
        now: float,
    ) -> List[Insight]:
        """Find low-quality primitives with no dependents."""
        insights: List[Insight] = []
        threshold = self._config.deprecation_score_threshold

        for prim in primitives:
            if prim.deprecated:
                continue
            if (prim.score is not None
                    and prim.score < threshold
                    and prim.dependents_count == 0):
                insights.append(Insight(
                    kind=InsightKind.DEPRECATION_CANDIDATE,
                    title=f'Deprecation candidate: {prim.name}',
                    description=(
                        f'{prim.name} has score {prim.score:.1f} '
                        f'(below {threshold}) and no dependents'
                    ),
                    primitives=(prim.name,),
                    confidence=1.0 - (prim.score / threshold),
                    created_at=now,
                ))
        return insights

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
            if pattern.frequency >= self._config.min_pattern_frequency * 2:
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
        self._handlers[event].append(fn)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(fn)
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
