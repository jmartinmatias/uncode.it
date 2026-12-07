"""Tests for governor -- Level 8 Primitive."""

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
_mod = _load_module('test_l8_governor', os.path.join(_here, '__init__.py'))

Governor = _mod.Governor
GovernorConfig = _mod.GovernorConfig
GovernorStatus = _mod.GovernorStatus
GovernanceRule = _mod.GovernanceRule
RuleStatus = _mod.RuleStatus
RuleViolation = _mod.RuleViolation
PrimitiveView = _mod.PrimitiveView
Conflict = _mod.Conflict
ConflictSeverity = _mod.ConflictSeverity
AuditFinding = _mod.AuditFinding
AuditReport = _mod.AuditReport
AuditSeverity = _mod.AuditSeverity
CascadeBreakage = _mod.CascadeBreakage
CascadeImpact = _mod.CascadeImpact
governor_fn = _mod.governor


# -- Helpers -----------------------------------------------------------------

def _pv(name, level=0, lang='python', score=4.0, composes_from=(),
        dependents=(), deprecated=False):
    return PrimitiveView(
        name=name, level=level, lang=lang, score=score,
        composes_from=tuple(composes_from), dependents=tuple(dependents),
        deprecated=deprecated,
    )


def _no_low_score_rule(prim: PrimitiveView):
    """Rule: score must be >= 3.0."""
    if prim.score is not None and prim.score < 3.0:
        return RuleViolation(
            rule_id='', rule_name='no-low-score',
            primitive=prim.name,
            description=f'{prim.name} has score {prim.score} < 3.0',
            severity=AuditSeverity.WARNING,
        )
    return None


def _no_deprecated_rule(prim: PrimitiveView):
    """Rule: no deprecated primitives should be in use."""
    if prim.deprecated:
        return RuleViolation(
            rule_id='', rule_name='no-deprecated',
            primitive=prim.name,
            description=f'{prim.name} is deprecated',
            severity=AuditSeverity.ERROR,
        )
    return None


def _sample_ecosystem():
    return [
        _pv('core', level=0),
        _pv('identity', level=0, composes_from=('core',)),
        _pv('pipe', level=1, composes_from=('identity',)),
        _pv('map', level=1, composes_from=('identity',)),
        _pv('filter', level=1, composes_from=('pipe',)),
        _pv('reduce', level=2, composes_from=('pipe', 'map')),
        _pv('store', level=3, composes_from=('reduce',)),
        _pv('cache', level=3, composes_from=('store',)),
        _pv('router', level=4, composes_from=('pipe', 'filter')),
        _pv('app', level=5, composes_from=('router', 'cache')),
    ]


# -- Tests -------------------------------------------------------------------

class TestGovernorBasic:
    def test_factory_function(self):
        g = governor_fn()
        assert isinstance(g, Governor)

    def test_initial_status(self):
        g = Governor()
        s = g.status()
        assert isinstance(s, GovernorStatus)
        assert s.rules_active == 0
        assert s.conflicts_total == 0


class TestRuleManagement:
    def test_add_rule(self):
        g = Governor()
        rule = g.add_rule('no-low-score', 'Score >= 3.0', _no_low_score_rule)
        assert rule.name == 'no-low-score'
        assert rule.status == RuleStatus.ACTIVE
        assert g.status().rules_active == 1

    def test_add_rule_emits_event(self):
        events = []
        g = Governor()
        g.on('rule:added', lambda e: events.append(e))
        g.add_rule('r1', 'desc', _no_low_score_rule)
        assert len(events) == 1

    def test_add_rule_empty_name_raises(self):
        g = Governor()
        with pytest.raises(ValueError):
            g.add_rule('', 'desc', _no_low_score_rule)

    def test_evolve_rule(self):
        g = Governor()
        old = g.add_rule('quality', 'Score check', _no_low_score_rule)
        new = g.evolve_rule(old.id, _no_deprecated_rule, 'Updated check')
        # Changed 7 Dec 2026: a rule handed out is a copy, so the rule is read back from the governor.
        assert g.rules()[0].status == RuleStatus.SUPERSEDED
        assert new.status == RuleStatus.ACTIVE
        assert new.version == 2

    def test_evolve_emits_event(self):
        events = []
        g = Governor()
        g.on('rule:evolved', lambda e: events.append(e))
        old = g.add_rule('quality', 'Check', _no_low_score_rule)
        g.evolve_rule(old.id, _no_deprecated_rule)
        assert len(events) == 1

    def test_deprecate_rule(self):
        g = Governor()
        rule = g.add_rule('old', 'Outdated', _no_low_score_rule)
        deprecated = g.deprecate_rule(rule.id)
        assert deprecated.status == RuleStatus.DEPRECATED
        assert g.status().rules_active == 0

    def test_rules_active_only(self):
        g = Governor()
        g.add_rule('active', 'Active', _no_low_score_rule)
        old = g.add_rule('old', 'Old', _no_deprecated_rule)
        g.deprecate_rule(old.id)
        assert len(g.rules(active_only=True)) == 1
        assert len(g.rules()) == 2


class TestConflictResolution:
    def test_register_conflict(self):
        g = Governor()
        c = g.register_conflict(['pipe', 'compose'], 'Overlap in functionality')
        assert c.id is not None
        assert not c.resolved
        assert g.status().conflicts_total == 1

    def test_register_conflict_emits_event(self):
        events = []
        g = Governor()
        g.on('conflict:registered', lambda e: events.append(e))
        g.register_conflict(['pipe', 'compose'], 'Overlap')
        assert len(events) == 1

    def test_register_conflict_too_few_raises(self):
        g = Governor()
        with pytest.raises(ValueError):
            g.register_conflict(['solo'], 'Not a conflict')

    def test_resolve_conflict(self):
        g = Governor()
        c = g.register_conflict(['pipe', 'compose'], 'Overlap')
        resolved = g.resolve_conflict(c.id, 'Merged into pipe')
        assert resolved.resolved is True
        assert resolved.resolution == 'Merged into pipe'
        assert g.status().conflicts_resolved == 1

    def test_resolve_unknown_raises(self):
        g = Governor()
        with pytest.raises(KeyError):
            g.resolve_conflict('nope', 'fix')

    def test_unresolved_filter(self):
        g = Governor()
        c1 = g.register_conflict(['a', 'b'], 'Conflict 1')
        g.register_conflict(['c', 'd'], 'Conflict 2')
        g.resolve_conflict(c1.id, 'Fixed')
        assert len(g.conflicts(unresolved_only=True)) == 1


class TestAudit:
    def test_audit_finds_violations(self):
        g = Governor()
        g.add_rule('quality', 'Score >= 3.0', _no_low_score_rule)
        prims = [_pv('good', score=4.0), _pv('bad', score=1.5)]
        report = g.audit(prims)
        assert report.failed == 1
        assert report.passed == 1
        assert len(report.findings) == 1
        assert report.findings[0].primitive == 'bad'

    def test_audit_emits_events(self):
        events = []
        g = Governor()
        g.on('audit:completed', lambda e: events.append(e))
        g.add_rule('quality', 'Score >= 3.0', _no_low_score_rule)
        g.audit([_pv('ok', score=4.0)])
        assert len(events) == 1

    def test_audit_multiple_rules(self):
        g = Governor()
        g.add_rule('quality', 'Score >= 3.0', _no_low_score_rule)
        g.add_rule('no-deprecated', 'No deprecated', _no_deprecated_rule)
        prims = [_pv('bad', score=1.0, deprecated=True)]
        report = g.audit(prims)
        assert report.failed == 2

    def test_audit_reports_stored(self):
        g = Governor()
        g.add_rule('quality', 'Score check', _no_low_score_rule)
        g.audit([_pv('a', score=4.0)])
        g.audit([_pv('b', score=4.0)])
        assert len(g.audit_reports()) == 2
        assert g.status().audits_run == 2


class TestCascadeDetection:
    def test_detects_cascade(self):
        g = Governor()
        eco = _sample_ecosystem()
        cascade = g.detect_cascades(eco, 'identity')
        assert len(cascade.affected) > 0
        assert cascade.root_primitive == 'identity'

    def test_cascade_impact_levels(self):
        g = Governor()
        eco = _sample_ecosystem()
        # identity is a root dep — breaking it should cascade widely
        cascade = g.detect_cascades(eco, 'identity')
        assert cascade.impact in (CascadeImpact.SPREADING, CascadeImpact.SYSTEMIC)

    def test_contained_cascade(self):
        g = Governor()
        eco = _sample_ecosystem()
        cascade = g.detect_cascades(eco, 'app')
        assert cascade.impact == CascadeImpact.CONTAINED
        assert len(cascade.affected) == 0

    def test_cascade_emits_event(self):
        events = []
        g = Governor()
        g.on('cascade:detected', lambda e: events.append(e))
        g.detect_cascades(_sample_ecosystem(), 'core')
        assert len(events) == 1

    def test_cascade_unknown_primitive_raises(self):
        g = Governor()
        with pytest.raises(ValueError):
            g.detect_cascades(_sample_ecosystem(), 'nonexistent')

    def test_cascades_stored(self):
        g = Governor()
        g.detect_cascades(_sample_ecosystem(), 'core')
        g.detect_cascades(_sample_ecosystem(), 'pipe')
        assert len(g.cascades()) == 2
        assert g.status().cascades_detected == 2


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        g = Governor()
        unsub = g.on('rule:added', lambda e: events.append(1))
        g.add_rule('a', 'desc', _no_low_score_rule)
        unsub()
        g.add_rule('b', 'desc', _no_deprecated_rule)
        assert len(events) == 1


# ─── Found while writing the governor's cascade rules (29 Nov 2026) ───

def _chain(n):
    return [PrimitiveView(name=f'p{k}', level=k, lang='python', composes_from=(f'p{k - 1}',) if k else ()) for k in range(n)]


def test_a_cascade_goes_three_steps_by_default_with_distances():
    c = Governor().detect_cascades(_chain(6), 'p0')
    assert c.distances == (('p1', 1), ('p2', 2), ('p3', 3))
    assert c.affected == ('p1', 'p2', 'p3')


def test_a_loop_back_does_not_count_the_changed_primitive():
    prims = [PrimitiveView(name='a', level=0, lang='python', composes_from=('b',)),
             PrimitiveView(name='b', level=0, lang='python', composes_from=('a',))]
    assert Governor().detect_cascades(prims, 'a').distances == (('b', 1),)
