"""
governor -- Level 8 Primitive

Meta-governance engine. Governs a federation by evolving evaluation
rules, resolving conflicts between primitives, running systemic audits,
and detecting cascade breakage across the ecosystem.

Composes from L7: federation (governed ecosystem),
                  registry (primitive catalog)
Composes from L6: council (rule evaluation), evolver (rule evolution)
Composes from L4: event-bus (governance events)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple


# -- Types -------------------------------------------------------------------

class RuleStatus(Enum):
    """Lifecycle status of a governance rule."""
    ACTIVE = 'active'
    PROPOSED = 'proposed'
    DEPRECATED = 'deprecated'
    SUPERSEDED = 'superseded'


class ConflictSeverity(Enum):
    """Severity of a detected conflict."""
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'


class AuditSeverity(Enum):
    """Severity of an audit finding."""
    INFO = 'info'
    WARNING = 'warning'
    ERROR = 'error'
    CRITICAL = 'critical'


class CascadeImpact(Enum):
    """Impact level of cascade breakage."""
    CONTAINED = 'contained'
    SPREADING = 'spreading'
    SYSTEMIC = 'systemic'


@dataclass
class GovernanceRule:
    """A governance rule that defines ecosystem constraints."""
    id: str
    name: str
    description: str
    check_fn: Callable[[PrimitiveView], RuleViolation | None]
    status: RuleStatus = RuleStatus.ACTIVE
    version: int = 1
    created_at: float = 0.0
    updated_at: float = 0.0


@dataclass(frozen=True, slots=True)
class PrimitiveView:
    """Lightweight read-only view of a primitive for rule checks."""
    name: str
    level: int
    lang: str
    score: Optional[float] = None
    composes_from: Tuple[str, ...] = ()
    dependents: Tuple[str, ...] = ()
    deprecated: bool = False


@dataclass(frozen=True, slots=True)
class RuleViolation:
    """A violation of a governance rule."""
    rule_id: str
    rule_name: str
    primitive: str
    description: str
    severity: AuditSeverity = AuditSeverity.WARNING


@dataclass(frozen=True, slots=True)
class Conflict:
    """A conflict between primitives."""
    id: str
    primitives: Tuple[str, ...]
    description: str
    severity: ConflictSeverity
    resolution: Optional[str] = None
    resolved: bool = False


@dataclass(frozen=True, slots=True)
class AuditFinding:
    """A finding from a systemic audit."""
    rule_id: str
    primitive: str
    description: str
    severity: AuditSeverity


@dataclass
class AuditReport:
    """Complete report from a systemic audit."""
    findings: List[AuditFinding] = field(default_factory=list)
    rules_checked: int = 0
    primitives_checked: int = 0
    passed: int = 0
    failed: int = 0
    run_at: float = 0.0


@dataclass(frozen=True, slots=True)
class CascadeBreakage:
    """A detected cascade breakage scenario."""
    root_primitive: str
    affected: Tuple[str, ...]
    impact: CascadeImpact
    description: str
    detected_at: float = 0.0
    distances: Tuple[Tuple[str, int], ...] = ()  # each affected primitive with its fewest steps


@dataclass
class GovernorStatus:
    """Current status of the governor."""
    rules_active: int = 0
    rules_total: int = 0
    conflicts_total: int = 0
    conflicts_resolved: int = 0
    audits_run: int = 0
    cascades_detected: int = 0


@dataclass
class GovernorConfig:
    """Configuration for the governor."""
    cascade_depth: int = 3  # how many steps deep a change is followed (the spec's cascadeDepth)
    auto_deprecate_on_cascade: bool = False
    conflict_resolution_strategy: str = 'manual'  # 'manual', 'auto-higher-score'


# -- Helpers -----------------------------------------------------------------

_rule_counter: int = 0
_conflict_counter: int = 0


def _next_rule_id() -> str:
    global _rule_counter
    _rule_counter += 1
    return f'rule-{_rule_counter:04d}'


def _next_conflict_id() -> str:
    global _conflict_counter
    _conflict_counter += 1
    return f'conflict-{_conflict_counter:04d}'


def _build_dependency_graph(
    primitives: List[PrimitiveView],
) -> Dict[str, List[str]]:
    """Build a reverse dependency map: name -> list of dependents."""
    graph: Dict[str, List[str]] = {}
    for prim in primitives:
        graph.setdefault(prim.name, [])
        for dep in prim.composes_from:
            graph.setdefault(dep, []).append(prim.name)
    return graph


def _traverse_dependents(
    root: str,
    graph: Dict[str, List[str]],
    depth_limit: int,
) -> List[Tuple[str, int]]:
    """Every primitive a change to `root` reaches in 1 to `depth_limit` steps, with the fewest
    steps, by distance then name; never `root` itself. The rules are proved in Lean (Level8.lean,
    `governor_*`). Until 29 Nov 2026 the depth was 10 by default, not the spec's 3, and the affected
    primitives came in the order they were found, without their distance."""
    dist: Dict[str, int] = {root: 0}
    frontier = [root]
    for step in range(1, depth_limit + 1):
        nxt = []
        for node in frontier:
            for dependent in graph.get(node, []):
                if dependent not in dist:
                    dist[dependent] = step
                    nxt.append(dependent)
        frontier = nxt
    return sorted(((n, d) for n, d in dist.items() if n != root), key=lambda nd: (nd[1], nd[0]))


# -- Governor ----------------------------------------------------------------

class Governor:
    """Level 8 meta-governance engine.

    Governs a federation by managing evaluation rules, resolving
    conflicts, running systemic audits, and detecting cascade breakage.

    Usage::

        gov = Governor()
        gov.add_rule('no-orphans', 'Primitives must have deps', check_fn)
        report = gov.audit(primitives)
        cascades = gov.detect_cascades(primitives, 'broken-prim')
    """

    __slots__ = (
        '_config', '_rules', '_conflicts', '_audit_reports',
        '_cascades', '_handlers',
    )

    def __init__(self, config: Optional[GovernorConfig] = None) -> None:
        self._config: GovernorConfig = config or GovernorConfig()
        self._rules: Dict[str, GovernanceRule] = {}
        self._conflicts: Dict[str, Conflict] = {}
        self._audit_reports: List[AuditReport] = []
        self._cascades: List[CascadeBreakage] = []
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

    # -- Rule management -----------------------------------------------------

    def add_rule(
        self,
        name: str,
        description: str,
        check_fn: Callable[[PrimitiveView], RuleViolation | None],
    ) -> GovernanceRule:
        """Add a governance rule.

        Args:
            name: Human-readable rule name.
            description: What the rule enforces.
            check_fn: Function that checks a primitive and returns a
                      RuleViolation if it fails, or None if it passes.

        Returns:
            The created rule.

        Raises:
            ValueError: If name is empty.
        """
        if not name or not name.strip():
            raise ValueError('Rule name must not be empty')

        now = time.monotonic()
        rule = GovernanceRule(
            id=_next_rule_id(),
            name=name,
            description=description,
            check_fn=check_fn,
            status=RuleStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        self._rules[rule.id] = rule

        self._emit('rule:added', {'id': rule.id, 'name': name})
        return rule

    def evolve_rule(
        self,
        rule_id: str,
        new_check_fn: Callable[[PrimitiveView], RuleViolation | None],
        new_description: Optional[str] = None,
    ) -> GovernanceRule:
        """Evolve an existing rule with a new check function.

        The old rule is marked SUPERSEDED and a new version is created.

        Args:
            rule_id: ID of the rule to evolve.
            new_check_fn: Updated check function.
            new_description: Updated description (optional).

        Returns:
            The new rule version.

        Raises:
            KeyError: If rule not found.
        """
        old = self._get_rule(rule_id)
        old.status = RuleStatus.SUPERSEDED
        old.updated_at = time.monotonic()

        now = time.monotonic()
        new_rule = GovernanceRule(
            id=_next_rule_id(),
            name=old.name,
            description=new_description or old.description,
            check_fn=new_check_fn,
            status=RuleStatus.ACTIVE,
            version=old.version + 1,
            created_at=now,
            updated_at=now,
        )
        self._rules[new_rule.id] = new_rule

        self._emit('rule:evolved', {
            'old_id': rule_id,
            'new_id': new_rule.id,
            'version': new_rule.version,
        })
        return new_rule

    def deprecate_rule(self, rule_id: str) -> GovernanceRule:
        """Deprecate a governance rule.

        Args:
            rule_id: ID of the rule to deprecate.

        Returns:
            Updated rule.

        Raises:
            KeyError: If rule not found.
        """
        rule = self._get_rule(rule_id)
        rule.status = RuleStatus.DEPRECATED
        rule.updated_at = time.monotonic()

        self._emit('rule:deprecated', {'id': rule_id, 'name': rule.name})
        return rule

    def _get_rule(self, rule_id: str) -> GovernanceRule:
        if rule_id not in self._rules:
            raise KeyError(f'Rule {rule_id} not found')
        return self._rules[rule_id]

    def rules(self, active_only: bool = False) -> List[GovernanceRule]:
        """Return governance rules.

        Args:
            active_only: If True, only return ACTIVE rules.
        """
        if active_only:
            return [r for r in self._rules.values()
                    if r.status == RuleStatus.ACTIVE]
        return list(self._rules.values())

    # -- Conflict resolution -------------------------------------------------

    def register_conflict(
        self,
        primitives: List[str],
        description: str,
        severity: ConflictSeverity = ConflictSeverity.MEDIUM,
    ) -> Conflict:
        """Register a conflict between primitives.

        Args:
            primitives: Names of conflicting primitives.
            description: Description of the conflict.
            severity: Conflict severity level.

        Returns:
            The registered conflict.

        Raises:
            ValueError: If fewer than 2 primitives.
        """
        if len(primitives) < 2:
            raise ValueError('A conflict must involve at least 2 primitives')

        conflict = Conflict(
            id=_next_conflict_id(),
            primitives=tuple(primitives),
            description=description,
            severity=severity,
        )
        self._conflicts[conflict.id] = conflict

        self._emit('conflict:registered', {
            'id': conflict.id,
            'primitives': list(primitives),
            'severity': severity.value,
        })
        return conflict

    def resolve_conflict(
        self,
        conflict_id: str,
        resolution: str,
    ) -> Conflict:
        """Resolve a registered conflict.

        Args:
            conflict_id: ID of the conflict.
            resolution: Description of how it was resolved.

        Returns:
            A new resolved Conflict instance.

        Raises:
            KeyError: If conflict not found.
        """
        old = self._get_conflict(conflict_id)
        resolved = Conflict(
            id=old.id,
            primitives=old.primitives,
            description=old.description,
            severity=old.severity,
            resolution=resolution,
            resolved=True,
        )
        self._conflicts[conflict_id] = resolved

        self._emit('conflict:resolved', {
            'id': conflict_id,
            'resolution': resolution,
        })
        return resolved

    def _get_conflict(self, conflict_id: str) -> Conflict:
        if conflict_id not in self._conflicts:
            raise KeyError(f'Conflict {conflict_id} not found')
        return self._conflicts[conflict_id]

    def conflicts(self, unresolved_only: bool = False) -> List[Conflict]:
        """Return registered conflicts.

        Args:
            unresolved_only: If True, only return unresolved conflicts.
        """
        if unresolved_only:
            return [c for c in self._conflicts.values() if not c.resolved]
        return list(self._conflicts.values())

    # -- Systemic audit ------------------------------------------------------

    def audit(self, primitives: List[PrimitiveView]) -> AuditReport:
        """Run a systemic audit across all active rules.

        Args:
            primitives: Primitives to audit.

        Returns:
            Complete audit report.
        """
        active_rules = self.rules(active_only=True)
        findings: List[AuditFinding] = []
        passed = 0
        failed = 0

        for prim in primitives:
            for rule in active_rules:
                violation = rule.check_fn(prim)
                if violation is not None:
                    findings.append(AuditFinding(
                        rule_id=rule.id,
                        primitive=prim.name,
                        description=violation.description,
                        severity=violation.severity,
                    ))
                    failed += 1
                else:
                    passed += 1

        report = AuditReport(
            findings=findings,
            rules_checked=len(active_rules),
            primitives_checked=len(primitives),
            passed=passed,
            failed=failed,
            run_at=time.monotonic(),
        )
        self._audit_reports.append(report)

        self._emit('audit:completed', {
            'findings': len(findings),
            'passed': passed,
            'failed': failed,
        })

        for finding in findings:
            self._emit('audit:finding', {
                'rule_id': finding.rule_id,
                'primitive': finding.primitive,
                'severity': finding.severity.value,
            })

        return report

    def audit_reports(self) -> List[AuditReport]:
        """Return all audit reports."""
        return list(self._audit_reports)

    # -- Cascade breakage detection ------------------------------------------

    def detect_cascades(
        self,
        primitives: List[PrimitiveView],
        broken_primitive: str,
    ) -> CascadeBreakage:
        """Detect cascade breakage if a primitive breaks.

        Args:
            primitives: All primitives in the ecosystem.
            broken_primitive: Name of the broken primitive.

        Returns:
            Cascade breakage analysis.

        Raises:
            ValueError: If broken_primitive not found.
        """
        names = {p.name for p in primitives}
        if broken_primitive not in names:
            raise ValueError(f'Primitive {broken_primitive} not found')

        graph = _build_dependency_graph(primitives)
        reached = _traverse_dependents(
            broken_primitive,
            graph,
            self._config.cascade_depth,
        )
        affected = [n for n, _ in reached]

        total = len(names)
        affected_ratio = len(affected) / total if total > 0 else 0.0

        if affected_ratio > 0.3:
            impact = CascadeImpact.SYSTEMIC
        elif affected_ratio > 0.1:
            impact = CascadeImpact.SPREADING
        else:
            impact = CascadeImpact.CONTAINED

        cascade = CascadeBreakage(
            root_primitive=broken_primitive,
            affected=tuple(affected),
            impact=impact,
            description=(
                f'Breaking {broken_primitive} affects '
                f'{len(affected)}/{total} primitives '
                f'({affected_ratio:.0%})'
            ),
            detected_at=time.monotonic(),
            distances=tuple(reached),
        )
        self._cascades.append(cascade)

        self._emit('cascade:detected', {
            'root': broken_primitive,
            'affected_count': len(affected),
            'impact': impact.value,
        })

        return cascade

    def cascades(self) -> List[CascadeBreakage]:
        """Return all detected cascade breakages."""
        return list(self._cascades)

    # -- Status --------------------------------------------------------------

    def status(self) -> GovernorStatus:
        """Return current governor status."""
        active = sum(1 for r in self._rules.values()
                     if r.status == RuleStatus.ACTIVE)
        resolved = sum(1 for c in self._conflicts.values() if c.resolved)

        return GovernorStatus(
            rules_active=active,
            rules_total=len(self._rules),
            conflicts_total=len(self._conflicts),
            conflicts_resolved=resolved,
            audits_run=len(self._audit_reports),
            cascades_detected=len(self._cascades),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a governor event.

        Args:
            event: Event name (e.g. 'rule:added', 'cascade:detected').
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

def governor(config: Optional[GovernorConfig] = None) -> Governor:
    """Create a governor instance."""
    return Governor(config)


__all__ = [
    'governor',
    'Governor',
    'GovernorConfig',
    'GovernorStatus',
    'GovernanceRule',
    'RuleStatus',
    'RuleViolation',
    'PrimitiveView',
    'Conflict',
    'ConflictSeverity',
    'AuditFinding',
    'AuditReport',
    'AuditSeverity',
    'CascadeBreakage',
    'CascadeImpact',
]
