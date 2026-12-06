"""Tests for bug-detector — Level 4"""

import asyncio
import importlib.util
import os
import sys

import pytest

# ─── Load module ──────────────────────────────────────────────────────────────

_here = os.path.dirname(os.path.abspath(__file__))

def _load_module(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_mod = _load_module('test_l4_bug_detector', os.path.join(_here, '__init__.py'))
bug_detector = _mod.bug_detector
BugDetector = _mod.BugDetector
BugDetectorOptions = _mod.BugDetectorOptions
DetectionRule = _mod.DetectionRule
ProbeResult = _mod.ProbeResult
Alert = _mod.Alert


# ─── Tests ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_manual_check_healthy():
    """One-shot check on healthy target returns probe result."""
    alerts = []
    detector = bug_detector(
        target={'type': 'function', 'fn': lambda: 42},
        rules=[DetectionRule(name='always_ok', check=lambda r: False, severity='warn')],
        alert_fn=lambda a: alerts.append(a),
    )

    result = await detector.check()
    assert result.value == 42
    assert result.error is None
    assert detector.state() == 'healthy'
    assert len(alerts) == 0


@pytest.mark.asyncio
async def test_manual_check_anomaly():
    """Alert fires when rule detects anomaly."""
    alerts = []
    detector = bug_detector(
        target={'type': 'function', 'fn': lambda: 'error'},
        rules=[DetectionRule(
            name='is_error',
            check=lambda r: r.value == 'error',
            severity='warn',
        )],
        alert_fn=lambda a: alerts.append(a),
        options=BugDetectorOptions(cooldown_ms=0),
    )

    await detector.check()
    assert len(alerts) == 1
    assert alerts[0].rule == 'is_error'
    assert alerts[0].severity == 'warn'
    assert detector.state() == 'degraded'


@pytest.mark.asyncio
async def test_critical_severity():
    """Critical rule transitions state to 'critical'."""
    alerts = []
    detector = bug_detector(
        target={'type': 'function', 'fn': lambda: 'bad'},
        rules=[DetectionRule(
            name='critical_check',
            check=lambda r: True,
            severity='critical',
        )],
        alert_fn=lambda a: alerts.append(a),
        options=BugDetectorOptions(cooldown_ms=0),
    )

    await detector.check()
    assert detector.state() == 'critical'


@pytest.mark.asyncio
async def test_consecutive_rule():
    """Consecutive mode requires N consecutive anomalies before alerting."""
    call_count = 0

    def probe():
        nonlocal call_count
        call_count += 1
        return call_count

    alerts = []
    detector = bug_detector(
        target={'type': 'function', 'fn': probe},
        rules=[DetectionRule(
            name='consecutive',
            check=lambda r: True,
            severity='warn',
            consecutive=3,
        )],
        alert_fn=lambda a: alerts.append(a),
        options=BugDetectorOptions(cooldown_ms=0),
    )

    await detector.check()  # 1 consecutive
    assert len(alerts) == 0

    await detector.check()  # 2 consecutive
    assert len(alerts) == 0

    await detector.check()  # 3 consecutive -> alert!
    assert len(alerts) == 1


@pytest.mark.asyncio
async def test_window_rule():
    """Window mode fires when threshold of N readings are anomalous."""
    readings = iter([True, False, True, True])

    def probe():
        return next(readings, False)

    alerts = []
    detector = bug_detector(
        target={'type': 'function', 'fn': probe},
        rules=[DetectionRule(
            name='window_check',
            check=lambda r: r.value is True,
            severity='warn',
            window={'size': 4, 'threshold': 3},
        )],
        alert_fn=lambda a: alerts.append(a),
        options=BugDetectorOptions(cooldown_ms=0),
    )

    await detector.check()  # True: 1/1
    assert len(alerts) == 0

    await detector.check()  # False: 1/2
    assert len(alerts) == 0

    await detector.check()  # True: 2/3
    assert len(alerts) == 0

    await detector.check()  # True: 3/4 -> alert!
    assert len(alerts) == 1


@pytest.mark.asyncio
async def test_recovery():
    """Recovery event fires when anomaly resolves."""
    recoveries = []
    call_count = 0

    def probe():
        nonlocal call_count
        call_count += 1
        return 'error' if call_count <= 1 else 'ok'

    detector = bug_detector(
        target={'type': 'function', 'fn': probe},
        rules=[DetectionRule(
            name='error_check',
            check=lambda r: r.value == 'error',
            severity='warn',
        )],
        alert_fn=lambda a: None,
        options=BugDetectorOptions(cooldown_ms=0),
    )
    detector.on('recovery', lambda e: recoveries.append(e))

    await detector.check()  # error -> alert, state=degraded
    assert detector.state() == 'degraded'

    # (6 Dec 2026: the rule recovers on the first clean reading; the health is healthy again after
    # three clean readings in a row, the default, where this test took one)
    await detector.check()  # ok -> the rule recovers
    assert len(recoveries) == 1 and detector.state() == 'degraded'
    await detector.check()
    assert detector.state() == 'degraded'
    await detector.check()  # the third clean reading
    assert detector.state() == 'healthy'
    assert len(recoveries) == 1


@pytest.mark.asyncio
async def test_cooldown():
    """Alert is suppressed within cooldown period."""
    alerts = []
    call_count = 0

    def probe():
        nonlocal call_count
        call_count += 1
        return 'error'

    detector = bug_detector(
        target={'type': 'function', 'fn': probe},
        rules=[DetectionRule(
            name='error_check',
            check=lambda r: r.value == 'error',
            severity='warn',
        )],
        alert_fn=lambda a: alerts.append(a),
        options=BugDetectorOptions(cooldown_ms=60_000),
    )

    await detector.check()  # first alert
    assert len(alerts) == 1

    # Reset active state to simulate fresh detection on same rule
    detector._active_rules['error_check'] = False
    await detector.check()  # within cooldown - suppressed
    assert len(alerts) == 1  # still 1


@pytest.mark.asyncio
async def test_probe_error():
    """Probe errors are captured in result."""
    def bad_probe():
        raise RuntimeError('probe failed')

    detector = bug_detector(
        target={'type': 'function', 'fn': bad_probe},
        rules=[],
        alert_fn=lambda a: None,
    )

    result = await detector.check()
    assert result.error is not None
    assert 'probe failed' in str(result.error)


@pytest.mark.asyncio
async def test_history():
    """History tracks probe results."""
    call_count = 0

    def probe():
        nonlocal call_count
        call_count += 1
        return call_count

    detector = bug_detector(
        target={'type': 'function', 'fn': probe},
        rules=[],
        alert_fn=lambda a: None,
    )

    await detector.check()
    await detector.check()
    await detector.check()

    h = detector.history()
    assert len(h) == 3
    assert h[0].value == 1
    assert h[2].value == 3

    # With limit
    h2 = detector.history(2)
    assert len(h2) == 2


@pytest.mark.asyncio
async def test_add_remove_rule():
    """Rules can be hot-added and removed."""
    alerts = []
    detector = bug_detector(
        target={'type': 'function', 'fn': lambda: 'x'},
        rules=[],
        alert_fn=lambda a: alerts.append(a),
        options=BugDetectorOptions(cooldown_ms=0),
    )

    await detector.check()
    assert len(alerts) == 0

    detector.add_rule(DetectionRule(
        name='new_rule',
        check=lambda r: True,
        severity='warn',
    ))
    await detector.check()
    assert len(alerts) == 1

    detector.remove_rule('new_rule')
    # Reset for clean state
    detector._active_rules.clear()
    await detector.check()
    # No new alerts after removal
    assert len(alerts) == 1


@pytest.mark.asyncio
async def test_custom_probe_type():
    """Custom probe type works."""
    detector = bug_detector(
        target={'type': 'custom', 'probe': lambda: {'cpu': 50}},
        rules=[DetectionRule(
            name='high_cpu',
            check=lambda r: isinstance(r.value, dict) and r.value.get('cpu', 0) > 80,
            severity='warn',
        )],
        alert_fn=lambda a: None,
        options=BugDetectorOptions(cooldown_ms=0),
    )

    result = await detector.check()
    assert result.value == {'cpu': 50}
    assert detector.state() == 'healthy'


@pytest.mark.asyncio
async def test_async_probe():
    """Async probe functions work."""
    async def async_probe():
        await asyncio.sleep(0.001)
        return 'async_result'

    detector = bug_detector(
        target={'type': 'function', 'fn': async_probe},
        rules=[],
        alert_fn=lambda a: None,
    )

    result = await detector.check()
    assert result.value == 'async_result'


@pytest.mark.asyncio
async def test_event_emission():
    """Detector emits probe events."""
    probes = []
    detector = bug_detector(
        target={'type': 'function', 'fn': lambda: 1},
        rules=[],
        alert_fn=lambda a: None,
    )
    detector.on('probe', lambda e: probes.append(e))

    await detector.check()
    assert len(probes) == 1


@pytest.mark.asyncio
async def test_state_change_events():
    """State change events are emitted."""
    changes = []
    call_count = 0

    def probe():
        nonlocal call_count
        call_count += 1
        return 'bad' if call_count == 1 else 'good'

    detector = bug_detector(
        target={'type': 'function', 'fn': probe},
        rules=[DetectionRule(name='r', check=lambda r: r.value == 'bad', severity='warn')],
        alert_fn=lambda a: None,
        # one clean reading is asked for here: this test is about the events (the default is 3 since 6 Dec 2026)
        options=BugDetectorOptions(cooldown_ms=0, recovery_readings=1),
    )
    detector.on('state_change', lambda e: changes.append(e))

    await detector.check()  # healthy -> degraded
    await detector.check()  # degraded -> healthy

    assert len(changes) == 2
    assert changes[0]['to'] == 'degraded'
    assert changes[1]['to'] == 'healthy'


# ─── Found while writing the bug detector's rules (29 Nov 2026) ───

def _clocked(rules, values, **opts):
    clock, cur, alerts = [0], [None], []

    def probe():
        if cur[0] == 'e':
            raise RuntimeError('down')
        return cur[0]
    d = bug_detector({'type': 'custom', 'probe': probe}, rules, alerts.append,
                     BugDetectorOptions(now=lambda: clock[0], **opts))

    async def at(t, v):
        clock[0], cur[0] = t, v
        return await d.check()
    return d, alerts, at


@pytest.mark.asyncio
async def test_a_lasting_anomaly_alerts_again_after_the_cooldown():
    d, alerts, at = _clocked([DetectionRule(name='hot', check=lambda r: r.value == 'bad', severity='warn')], None, cooldown_ms=10)
    for t in (0, 5, 10):
        await at(t, 'bad')
    assert len(alerts) == 2 and alerts[1].timestamp == 10


@pytest.mark.asyncio
async def test_an_info_rule_does_not_change_the_health():
    d, alerts, at = _clocked([DetectionRule(name='note', check=lambda r: True, severity='info')], None)
    await at(0, 'x')
    assert len(alerts) == 1 and d.state() == 'healthy'


@pytest.mark.asyncio
async def test_a_check_honours_the_open_circuit_by_the_clock():
    d, alerts, at = _clocked([], None, cb_threshold=2, cb_reset_ms=100)
    await at(0, 'e')
    await at(1, 'e')
    assert d.state() == 'dead'
    r = await at(50, 'ok')
    assert str(r.error) == 'circuit open' and d.state() == 'dead'
    await at(101, 'ok')
    assert d.state() == 'healthy'


# ─── start and stop, untested until 29 Nov 2026 ───

@pytest.mark.asyncio
async def test_start_probes_on_the_interval_and_stop_ends_it():
    calls = []
    detector = bug_detector(
        target={'type': 'function', 'fn': lambda: calls.append(1) or 1},
        rules=[DetectionRule(name='never', check=lambda r: False, severity='warn')],
        alert_fn=lambda a: None, options=BugDetectorOptions(interval_ms=20),
    )
    detector.start()
    detector.start()  # a second start starts no second loop
    await asyncio.sleep(0.11)
    detector.stop()
    n = len(calls)
    assert 3 <= n <= 7, n  # about one probe each 20 ms, from one loop
    await asyncio.sleep(0.06)
    assert len(calls) == n  # stopped
    detector.stop()  # stopping again is harmless


@pytest.mark.asyncio
async def test_an_alert_names_the_function_it_watches():
    # found by a mutation sweep (29 Nov 2026): no test looked at the name an alert gives
    alerts = []

    def checkout_probe():
        return 1

    detector = bug_detector(target={'type': 'function', 'fn': checkout_probe},
                            rules=[DetectionRule(name='always', check=lambda r: True, severity='warn')],
                            alert_fn=alerts.append)
    await detector.check()
    assert alerts and alerts[0].process == 'checkout_probe'


# ─── 6 Dec 2026 ───

@pytest.mark.asyncio
async def test_three_clean_readings_bring_the_health_back_by_default():
    # the default was 1 in Python and Go, and TypeScript's 3 had been brought down to 1; the spec
    # says "for N consecutive readings"
    assert BugDetectorOptions().recovery_readings == 3
    d, alerts, at = _clocked([DetectionRule(name='r', check=lambda r: r.value == 'bad', severity='critical')], None, cooldown_ms=0)
    states = []
    for t, v in enumerate(['bad', 'ok', 'ok', 'bad', 'ok', 'ok', 'ok', 'ok']):
        await at(t, v)
        states.append(d.state())
    assert states == ['critical'] * 6 + ['healthy'] * 2
    one, _, at1 = _clocked([DetectionRule(name='r', check=lambda r: r.value == 'bad', severity='warn')], None, recovery_readings=1)
    await at1(0, 'bad')
    await at1(1, 'ok')
    assert one.state() == 'healthy'


@pytest.mark.asyncio
async def test_a_check_that_starts_raising_leaves_its_rule_as_it_was():
    # a rule whose check raised counted as "no anomaly": an active rule recovered and the health
    # improved because the check itself had broken, and nothing was said
    def hot(r):
        if r.value == 'broken':
            raise TypeError('cannot read the value')
        return r.value == 'bad'
    d, alerts, at = _clocked([DetectionRule(name='hot', check=hot, severity='critical'),
                              DetectionRule(name='other', check=lambda r: r.value == 'broken', severity='info')],
                             None, cooldown_ms=0, recovery_readings=2)
    seen = []
    d.on('recovery', lambda e: seen.append('recovery ' + e['rule']))
    d.on('error', lambda e: seen.append('error'))
    await at(0, 'bad')
    assert d.state() == 'critical' and [a.rule for a in alerts] == ['hot']
    await at(1, 'broken')
    # the error is told; 'hot' neither recovers nor alerts again; the rule after it is still checked
    assert seen == ['error'] and d.state() == 'critical' and [a.rule for a in alerts] == ['hot', 'other']
    await at(2, 'ok')
    assert seen == ['error', 'recovery hot', 'recovery other'] and d.state() == 'critical'
    await at(3, 'broken')   # not known to be clean: it neither counts towards the recovery nor undoes it
    assert d.state() == 'critical'
    await at(4, 'ok')       # the second clean reading
    assert d.state() == 'healthy'
    await at(5, 'broken')   # a rule that was not active stays not active
    assert d.state() == 'healthy' and seen.count('error') == 3
