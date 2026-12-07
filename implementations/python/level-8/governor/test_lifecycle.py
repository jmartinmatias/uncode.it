"""Added 7 Dec 2026, when the rest of the governor (rules, conflicts, audit, status) was written
down, proved on a model in Lean (Level8.lean, `governor_*`) and compared in three languages. Each
test fails on the code as it was before that day."""

import importlib.util
import os
import sys

import pytest

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_lifecycle_governor', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)

Governor = _mod.Governor
RuleStatus = _mod.RuleStatus
RuleViolation = _mod.RuleViolation
AuditSeverity = _mod.AuditSeverity
PrimitiveView = _mod.PrimitiveView


def _ok(prim):
    return None


def _fails(prim):
    return RuleViolation('', '', prim.name, 'no', AuditSeverity.WARNING)


def _pv(name, deps=()):
    return PrimitiveView(name=name, level=0, lang='python', composes_from=tuple(deps))


def _heard(g, *events):
    said = []
    for e in events:
        g.on(e, lambda data, e=e: said.append(e))
    return said


# -- rules ---------------------------------------------------------------------

def test_a_deprecated_rule_does_not_evolve():
    g = Governor()
    rule = g.add_rule('a', 'd', _fails)
    g.deprecate_rule(rule.id)
    said = _heard(g, 'rule:evolved')
    with pytest.raises(ValueError):
        g.evolve_rule(rule.id, _fails)
    assert g.status().rules_active == 0 and g.status().rules_total == 1
    assert g.audit([_pv('p')]).findings == [] and said == []


def test_a_superseded_rule_does_not_evolve_again():
    g = Governor()
    first = g.add_rule('a', 'd', _ok)
    second = g.evolve_rule(first.id, _ok)
    with pytest.raises(ValueError):
        g.evolve_rule(first.id, _ok)
    assert [r.id for r in g.rules(active_only=True)] == [second.id]
    assert g.status().rules_total == 2


def test_only_an_active_rule_is_deprecated():
    g = Governor()
    first = g.add_rule('a', 'd', _ok)
    g.evolve_rule(first.id, _ok)
    other = g.add_rule('b', 'd', _ok)
    g.deprecate_rule(other.id)
    said = _heard(g, 'rule:deprecated')
    with pytest.raises(ValueError):
        g.deprecate_rule(first.id)   # superseded
    with pytest.raises(ValueError):
        g.deprecate_rule(other.id)   # already deprecated
    assert [r.status for r in g.rules()] == [RuleStatus.SUPERSEDED, RuleStatus.ACTIVE, RuleStatus.DEPRECATED]
    assert said == []


def test_a_rule_handed_out_is_a_copy():
    g = Governor()
    rule = g.add_rule('a', 'd', _fails)
    dead = g.deprecate_rule(rule.id)
    for held in (rule, dead, g.rules()[0]):
        held.status = RuleStatus.ACTIVE
    assert g.status().rules_active == 0
    assert g.audit([_pv('p')]).findings == []


def test_a_rule_check_must_be_a_function():
    g = Governor()
    with pytest.raises(ValueError):
        g.add_rule('a', 'd', 5)
    rule = g.add_rule('a', 'd', _ok)
    with pytest.raises(ValueError):
        g.evolve_rule(rule.id, 'not a function')
    assert [r.status for r in g.rules()] == [RuleStatus.ACTIVE]


def test_evolving_gives_a_new_id_and_the_next_version():
    g = Governor()
    first = g.add_rule('a', 'first', _ok)
    second = g.evolve_rule(first.id, _ok)
    third = g.evolve_rule(second.id, _ok, 'third')
    assert len({first.id, second.id, third.id}) == 3
    assert [(r.version, r.status, r.name, r.description) for r in g.rules()] == [
        (1, RuleStatus.SUPERSEDED, 'a', 'first'), (2, RuleStatus.SUPERSEDED, 'a', 'first'),
        (3, RuleStatus.ACTIVE, 'a', 'third')]


# -- conflicts -----------------------------------------------------------------

def test_resolving_a_conflict_is_final():
    g = Governor()
    c = g.register_conflict(['a', 'b'], 'd')
    g.resolve_conflict(c.id, 'first')
    said = _heard(g, 'conflict:resolved')
    with pytest.raises(ValueError):
        g.resolve_conflict(c.id, 'second')
    assert g.conflicts()[0].resolution == 'first' and said == []
    assert g.status().conflicts_resolved == 1


def test_a_conflict_needs_two_different_primitives():
    g = Governor()
    with pytest.raises(ValueError):
        g.register_conflict(['a', 'a'], 'd')
    assert g.status().conflicts_total == 0


def test_a_conflict_needs_a_description_and_a_resolution_needs_words():
    g = Governor()
    with pytest.raises(ValueError):
        g.register_conflict(['a', 'b'], '  ')
    c = g.register_conflict(['a', 'b'], 'd')
    with pytest.raises(ValueError):
        g.resolve_conflict(c.id, '')
    assert g.status().conflicts_total == 1 and g.status().conflicts_resolved == 0


def test_an_unknown_severity_registers_nothing():
    g = Governor()
    with pytest.raises(ValueError):
        g.register_conflict(['a', 'b'], 'd', 'bogus')
    assert g.status().conflicts_total == 0
    assert g.register_conflict(['a', 'b'], 'd', 'high').severity == _mod.ConflictSeverity.HIGH


# -- audit ---------------------------------------------------------------------

def test_a_check_that_raises_is_a_finding_and_the_audit_goes_on():
    def boom(prim):
        raise RuntimeError('broken check')
    g = Governor()
    bad = g.add_rule('boom', 'd', boom)
    g.add_rule('ok', 'd', _ok)
    report = g.audit([_pv('p'), _pv('q')])
    assert [(f.rule_id, f.primitive, f.severity) for f in report.findings] == [
        (bad.id, 'p', AuditSeverity.ERROR), (bad.id, 'q', AuditSeverity.ERROR)]
    assert (report.passed, report.failed) == (2, 2)
    assert g.status().audits_run == 1


def test_a_check_that_gives_no_verdict_is_a_finding():
    g = Governor()
    g.add_rule('yes', 'd', lambda prim: True)
    g.add_rule('sev', 'd', lambda prim: RuleViolation('', '', prim.name, 'd', 'loud'))
    said = _heard(g, 'audit:completed', 'audit:finding')
    report = g.audit([_pv('p')])
    assert [f.severity for f in report.findings] == [AuditSeverity.ERROR, AuditSeverity.ERROR]
    assert said == ['audit:completed', 'audit:finding', 'audit:finding']


def test_an_audit_counts_add_up_and_skip_rules_that_are_not_active():
    g = Governor()
    a = g.add_rule('a', 'd', _fails)
    b = g.add_rule('b', 'd', _fails)
    c = g.add_rule('c', 'd', lambda prim: _fails(prim) if prim.name == 'q' else None)
    b2 = g.evolve_rule(b.id, _ok)
    g.deprecate_rule(a.id)
    report = g.audit([_pv('p'), _pv('q')])
    assert [(f.rule_id, f.primitive) for f in report.findings] == [(c.id, 'q')]
    assert (report.rules_checked, report.primitives_checked, report.passed, report.failed) == (2, 2, 3, 1)
    assert b2.id not in [f.rule_id for f in report.findings]


# -- cascade -------------------------------------------------------------------

def test_a_change_that_reaches_nothing_is_not_a_cascade():
    g = Governor()
    said = _heard(g, 'cascade:detected')
    prims = [_pv('a'), _pv('b', ['a'])]
    assert g.detect_cascades(prims, 'b').affected == ()
    assert g.status().cascades_detected == 0 and g.cascades() == [] and said == []
    g.detect_cascades(prims, 'a')
    assert g.status().cascades_detected == 1 and len(g.cascades()) == 1 and said == ['cascade:detected']


@pytest.mark.parametrize('depth', [-1, 1.5, None, True])
def test_a_depth_that_is_not_a_whole_number_of_steps_is_the_default(depth):
    chain = [_pv('p0')] + [_pv(f'p{k}', [f'p{k - 1}']) for k in range(1, 6)]
    g = Governor(_mod.GovernorConfig(cascade_depth=depth))
    assert g.detect_cascades(chain, 'p0').affected == ('p1', 'p2', 'p3')


# -- status --------------------------------------------------------------------

def test_status_counts_add_up():
    g = Governor()
    a = g.add_rule('a', 'd', _ok)
    b = g.add_rule('b', 'd', _ok)
    g.evolve_rule(a.id, _ok)
    g.deprecate_rule(b.id)
    c1 = g.register_conflict(['a', 'b'], 'd')
    g.register_conflict(['a', 'c'], 'd')
    g.resolve_conflict(c1.id, 'merged')
    for bad in (lambda: g.deprecate_rule(b.id), lambda: g.resolve_conflict(c1.id, 'again'),
                lambda: g.evolve_rule(a.id, _ok)):
        with pytest.raises(ValueError):
            bad()
    g.audit([])
    s = g.status()
    assert (s.rules_active, s.rules_total, s.conflicts_total, s.conflicts_resolved, s.audits_run) == (1, 3, 2, 1, 1)
    by = {st: sum(1 for r in g.rules() if r.status == st) for st in RuleStatus}
    assert by[RuleStatus.ACTIVE] + by[RuleStatus.DEPRECATED] + by[RuleStatus.SUPERSEDED] == s.rules_total
    assert len(g.conflicts(unresolved_only=True)) + s.conflicts_resolved == s.conflicts_total
