"""
mirror -- Level 10 Primitive

Self-modeling engine. Maintains an introspective model of the system's
own capabilities, limitations, confidence, and state. Enables the system
to reason about what it can and cannot do, track its own performance,
and adjust behaviour based on self-awareness.

Composes from L9: philosopher (self-questioning)
Composes from L4: event-bus (mirror events)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple


# -- Types -------------------------------------------------------------------

class CapabilityStatus(Enum):
    """Status of a self-modeled capability."""
    AVAILABLE = 'available'
    DEGRADED = 'degraded'
    UNAVAILABLE = 'unavailable'
    UNKNOWN = 'unknown'


class ReflectionKind(Enum):
    """Kind of self-reflection."""
    CAPABILITY = 'capability'
    LIMITATION = 'limitation'
    CONFIDENCE = 'confidence'
    CONSISTENCY = 'consistency'
    BIAS = 'bias'


class ConfidenceLevel(Enum):
    """Discrete confidence levels."""
    VERY_LOW = 'very_low'
    LOW = 'low'
    MODERATE = 'moderate'
    HIGH = 'high'
    VERY_HIGH = 'very_high'


@dataclass(frozen=True, slots=True)
class Capability:
    """A self-modeled capability of the system."""
    name: str
    domain: str
    status: CapabilityStatus = CapabilityStatus.AVAILABLE
    confidence: float = 1.0
    tags: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Limitation:
    """A known limitation of the system."""
    name: str
    description: str
    severity: float = 0.5
    mitigations: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Reflection:
    """A self-reflection observation."""
    kind: ReflectionKind
    subject: str
    observation: str
    confidence: float = 1.0
    timestamp: float = 0.0


@dataclass(frozen=True, slots=True)
class SelfAssessment:
    """Result of a comprehensive self-assessment."""
    overall_confidence: float
    capability_count: int
    available_count: int
    degraded_count: int
    limitation_count: int
    reflections: Tuple[Reflection, ...] = ()
    summary: str = ''


@dataclass(frozen=True, slots=True)
class StateSnapshot:
    """Immutable snapshot of internal state at a point in time."""
    timestamp: float
    capabilities: Tuple[Capability, ...]
    limitations: Tuple[Limitation, ...]
    reflections: Tuple[Reflection, ...]


@dataclass
class MirrorConfig:
    """Configuration for the mirror engine."""
    confidence_decay: float = 0.05
    min_confidence: float = 0.0
    max_history: int = 100
    auto_reflect: bool = True


@dataclass
class MirrorStatus:
    """Current status of the mirror engine."""
    capabilities_tracked: int = 0
    limitations_tracked: int = 0
    reflections_count: int = 0
    snapshots_count: int = 0
    overall_confidence: float = 1.0


# -- Helpers -----------------------------------------------------------------

def _classify_confidence(value: float) -> ConfidenceLevel:
    """Classify a float confidence into a discrete level."""
    if value < 0.2:
        return ConfidenceLevel.VERY_LOW
    if value < 0.4:
        return ConfidenceLevel.LOW
    if value < 0.6:
        return ConfidenceLevel.MODERATE
    if value < 0.8:
        return ConfidenceLevel.HIGH
    return ConfidenceLevel.VERY_HIGH


def _clamp(value: float, lo: float, hi: float) -> float:
    """Clamp a value between lo and hi."""
    return max(lo, min(hi, value))


# -- Mirror ------------------------------------------------------------------

class Mirror:
    """Level 10 self-modeling engine.

    Maintains an introspective model of the system's own capabilities,
    limitations, and confidence. Tracks performance over time and
    generates self-reflections.

    Usage::

        m = Mirror()
        m.register_capability(Capability('parse', 'language'))
        m.register_limitation(Limitation('no-gpu', 'No GPU available'))
        assessment = m.assess()
        snapshot = m.snapshot()
    """

    __slots__ = (
        '_config', '_capabilities', '_limitations', '_reflections',
        '_snapshots', '_handlers',
    )

    def __init__(self, config: Optional[MirrorConfig] = None) -> None:
        self._config: MirrorConfig = config or MirrorConfig()
        self._capabilities: Dict[str, Capability] = {}
        self._limitations: Dict[str, Limitation] = {}
        self._reflections: List[Reflection] = []
        self._snapshots: List[StateSnapshot] = []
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

    # -- Capability management -----------------------------------------------

    def register_capability(self, capability: Capability) -> Capability:
        """Register a capability in the self-model.

        Args:
            capability: The capability to register.

        Returns:
            The registered capability.

        Raises:
            ValueError: If capability name is empty.
        """
        if not capability.name or not capability.name.strip():
            raise ValueError('Capability name must not be empty')

        self._capabilities[capability.name] = capability
        self._emit('capability:registered', {
            'name': capability.name,
            'domain': capability.domain,
            'status': capability.status.value,
        })

        if self._config.auto_reflect:
            self._auto_reflect_capability(capability)

        return capability

    def update_capability_status(
        self,
        name: str,
        status: CapabilityStatus,
        confidence: Optional[float] = None,
    ) -> Capability:
        """Update the status and/or confidence of a registered capability.

        Args:
            name: Capability name.
            status: New status.
            confidence: New confidence (optional).

        Returns:
            Updated capability.

        Raises:
            KeyError: If capability not found.
        """
        old = self._require_capability(name)
        new_conf = confidence if confidence is not None else old.confidence
        new_conf = _clamp(new_conf, self._config.min_confidence, 1.0)

        updated = Capability(
            name=old.name,
            domain=old.domain,
            status=status,
            confidence=new_conf,
            tags=old.tags,
        )
        self._capabilities[name] = updated
        self._emit('capability:updated', {
            'name': name,
            'old_status': old.status.value,
            'new_status': status.value,
            'confidence': new_conf,
        })
        return updated

    def degrade_capability(self, name: str) -> Capability:
        """Mark a capability as degraded and reduce its confidence.

        Args:
            name: Capability name.

        Returns:
            Updated capability.

        Raises:
            KeyError: If capability not found.
        """
        old = self._require_capability(name)
        new_conf = _clamp(
            old.confidence - self._config.confidence_decay,
            self._config.min_confidence,
            1.0,
        )
        return self.update_capability_status(
            name, CapabilityStatus.DEGRADED, new_conf,
        )

    def restore_capability(self, name: str) -> Capability:
        """Restore a capability to available status with boosted confidence.

        Args:
            name: Capability name.

        Returns:
            Updated capability.

        Raises:
            KeyError: If capability not found.
        """
        old = self._require_capability(name)
        new_conf = _clamp(
            old.confidence + self._config.confidence_decay,
            self._config.min_confidence,
            1.0,
        )
        return self.update_capability_status(
            name, CapabilityStatus.AVAILABLE, new_conf,
        )

    def remove_capability(self, name: str) -> Capability:
        """Remove a capability from the self-model.

        Args:
            name: Capability name.

        Returns:
            The removed capability.

        Raises:
            KeyError: If capability not found.
        """
        cap = self._require_capability(name)
        del self._capabilities[name]
        self._emit('capability:removed', {'name': name})
        return cap

    def _require_capability(self, name: str) -> Capability:
        """Look up a capability or raise."""
        if name not in self._capabilities:
            raise KeyError(f'Capability {name!r} not found')
        return self._capabilities[name]

    # -- Limitation management -----------------------------------------------

    def register_limitation(self, limitation: Limitation) -> Limitation:
        """Register a known limitation.

        Args:
            limitation: The limitation to register.

        Returns:
            The registered limitation.

        Raises:
            ValueError: If limitation name is empty.
        """
        if not limitation.name or not limitation.name.strip():
            raise ValueError('Limitation name must not be empty')

        self._limitations[limitation.name] = limitation
        self._emit('limitation:registered', {
            'name': limitation.name,
            'severity': limitation.severity,
        })
        return limitation

    def remove_limitation(self, name: str) -> Limitation:
        """Remove a limitation (e.g. when it is resolved).

        Args:
            name: Limitation name.

        Returns:
            The removed limitation.

        Raises:
            KeyError: If limitation not found.
        """
        if name not in self._limitations:
            raise KeyError(f'Limitation {name!r} not found')
        lim = self._limitations.pop(name)
        self._emit('limitation:removed', {'name': name})
        return lim

    # -- Reflection ----------------------------------------------------------

    def reflect(
        self,
        kind: ReflectionKind,
        subject: str,
        observation: str,
        confidence: float = 1.0,
    ) -> Reflection:
        """Record a self-reflection.

        Args:
            kind: Kind of reflection.
            subject: What the reflection is about.
            observation: The observation text.
            confidence: Confidence in this observation.

        Returns:
            The recorded reflection.

        Raises:
            ValueError: If subject is empty.
        """
        if not subject or not subject.strip():
            raise ValueError('Reflection subject must not be empty')

        ref = Reflection(
            kind=kind,
            subject=subject,
            observation=observation,
            confidence=_clamp(confidence, 0.0, 1.0),
            timestamp=time.monotonic(),
        )
        self._reflections.append(ref)

        if len(self._reflections) > self._config.max_history:
            self._reflections = self._reflections[-self._config.max_history:]

        self._emit('reflection:recorded', {
            'kind': kind.value,
            'subject': subject,
        })
        return ref

    def _auto_reflect_capability(self, cap: Capability) -> None:
        """Generate automatic reflection when a capability is registered."""
        if cap.status == CapabilityStatus.UNAVAILABLE:
            self.reflect(
                ReflectionKind.LIMITATION,
                cap.name,
                f'Capability {cap.name!r} registered as unavailable',
                confidence=cap.confidence,
            )
        elif cap.confidence < 0.5:
            self.reflect(
                ReflectionKind.CONFIDENCE,
                cap.name,
                f'Capability {cap.name!r} has low confidence ({cap.confidence:.2f})',
                confidence=cap.confidence,
            )

    # -- Assessment ----------------------------------------------------------

    def assess(self) -> SelfAssessment:
        """Perform a comprehensive self-assessment.

        Returns:
            A self-assessment summarizing the current state.
        """
        caps = list(self._capabilities.values())
        available = [c for c in caps if c.status == CapabilityStatus.AVAILABLE]
        degraded = [c for c in caps if c.status == CapabilityStatus.DEGRADED]

        if caps:
            overall = sum(c.confidence for c in caps) / len(caps)
        else:
            overall = 1.0

        # Generate consistency reflections during assessment
        reflections: List[Reflection] = []
        for cap in caps:
            if cap.status == CapabilityStatus.AVAILABLE and cap.confidence < 0.3:
                ref = self.reflect(
                    ReflectionKind.CONSISTENCY,
                    cap.name,
                    (
                        f'Capability {cap.name!r} is marked available '
                        f'but has very low confidence ({cap.confidence:.2f})'
                    ),
                    confidence=0.9,
                )
                reflections.append(ref)

        level = _classify_confidence(overall)
        summary = (
            f'{len(available)}/{len(caps)} capabilities available, '
            f'{len(degraded)} degraded, '
            f'{len(self._limitations)} limitations known. '
            f'Overall confidence: {level.value} ({overall:.2f})'
        )

        assessment = SelfAssessment(
            overall_confidence=overall,
            capability_count=len(caps),
            available_count=len(available),
            degraded_count=len(degraded),
            limitation_count=len(self._limitations),
            reflections=tuple(reflections),
            summary=summary,
        )
        self._emit('assessment:completed', {
            'overall_confidence': overall,
            'summary': summary,
        })
        return assessment

    # -- Snapshots -----------------------------------------------------------

    def snapshot(self) -> StateSnapshot:
        """Take an immutable snapshot of the current self-model state.

        Returns:
            A frozen snapshot.
        """
        snap = StateSnapshot(
            timestamp=time.monotonic(),
            capabilities=tuple(self._capabilities.values()),
            limitations=tuple(self._limitations.values()),
            reflections=tuple(self._reflections),
        )
        self._snapshots.append(snap)

        if len(self._snapshots) > self._config.max_history:
            self._snapshots = self._snapshots[-self._config.max_history:]

        self._emit('snapshot:taken', {'timestamp': snap.timestamp})
        return snap

    def snapshots(self) -> List[StateSnapshot]:
        """Return all recorded snapshots."""
        return list(self._snapshots)

    def diff_snapshots(
        self,
        older: StateSnapshot,
        newer: StateSnapshot,
    ) -> Dict[str, Any]:
        """Compute differences between two snapshots.

        Args:
            older: The earlier snapshot.
            newer: The later snapshot.

        Returns:
            Dictionary describing added/removed/changed capabilities
            and limitations.
        """
        old_caps = {c.name: c for c in older.capabilities}
        new_caps = {c.name: c for c in newer.capabilities}
        old_lims = {l.name for l in older.limitations}
        new_lims = {l.name for l in newer.limitations}

        added_caps = sorted(set(new_caps) - set(old_caps))
        removed_caps = sorted(set(old_caps) - set(new_caps))

        changed_caps: List[str] = []
        for name in sorted(set(old_caps) & set(new_caps)):
            if old_caps[name] != new_caps[name]:
                changed_caps.append(name)

        return {
            'capabilities_added': added_caps,
            'capabilities_removed': removed_caps,
            'capabilities_changed': changed_caps,
            'limitations_added': sorted(new_lims - old_lims),
            'limitations_removed': sorted(old_lims - new_lims),
            'time_delta': newer.timestamp - older.timestamp,
        }

    # -- Queries -------------------------------------------------------------

    def capabilities(
        self,
        domain: Optional[str] = None,
        status: Optional[CapabilityStatus] = None,
    ) -> List[Capability]:
        """Return capabilities, optionally filtered.

        Args:
            domain: Filter by domain.
            status: Filter by status.

        Returns:
            List of matching capabilities.
        """
        result = list(self._capabilities.values())
        if domain is not None:
            result = [c for c in result if c.domain == domain]
        if status is not None:
            result = [c for c in result if c.status == status]
        return result

    def limitations(self) -> List[Limitation]:
        """Return all registered limitations."""
        return list(self._limitations.values())

    def reflections(
        self,
        kind: Optional[ReflectionKind] = None,
    ) -> List[Reflection]:
        """Return reflections, optionally filtered by kind.

        Args:
            kind: Filter by kind.

        Returns:
            List of matching reflections.
        """
        if kind is None:
            return list(self._reflections)
        return [r for r in self._reflections if r.kind == kind]

    def get_capability(self, name: str) -> Capability:
        """Get a single capability by name.

        Raises:
            KeyError: If not found.
        """
        return self._require_capability(name)

    def status(self) -> MirrorStatus:
        """Return current mirror status."""
        caps = list(self._capabilities.values())
        overall = sum(c.confidence for c in caps) / len(caps) if caps else 1.0
        return MirrorStatus(
            capabilities_tracked=len(self._capabilities),
            limitations_tracked=len(self._limitations),
            reflections_count=len(self._reflections),
            snapshots_count=len(self._snapshots),
            overall_confidence=overall,
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a mirror event.

        Args:
            event: Event name (e.g. 'capability:registered', 'reflection:recorded').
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

def mirror(config: Optional[MirrorConfig] = None) -> Mirror:
    """Create a mirror instance."""
    return Mirror(config)


__all__ = [
    'mirror',
    'Mirror',
    'MirrorConfig',
    'MirrorStatus',
    'Capability',
    'CapabilityStatus',
    'Limitation',
    'Reflection',
    'ReflectionKind',
    'ConfidenceLevel',
    'SelfAssessment',
    'StateSnapshot',
]
