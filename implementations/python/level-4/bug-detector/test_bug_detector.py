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


# ---- one trial on an open circuit, whoever asks (7 Dec 2026) ----
# bd_no_second_trial, bd_trial_decides, bd_late_result_changes_nothing, bd_dropped_trial_frees_the_next

def _slow_detector(threshold=1, reset=10):
    """A detector whose probes stay out until the test lands them: `out` holds one future per probe."""
    clock, out, seen = [0], [], {'alerts': [], 'opened': 0, 'changes': []}

    async def probe():
        f = asyncio.get_running_loop().create_future()
        out.append(f)
        return await f
    d = bug_detector({'type': 'custom', 'probe': probe},
                     [DetectionRule(name='bad', check=lambda r: r.value == 'bad', severity='warn')],
                     lambda a: seen['alerts'].append(a.rule),
                     BugDetectorOptions(cooldown_ms=0, cb_threshold=threshold, cb_reset_ms=reset, recovery_readings=1,
                                        now=lambda: clock[0], on_state_change=lambda a, b: seen['changes'].append((a, b))))
    d.on('circuit_open', lambda e: seen.__setitem__('opened', seen['opened'] + 1))
    return d, clock, out, seen


async def _ask(d):
    task = asyncio.ensure_future(d.check())
    for _ in range(5):
        await asyncio.sleep(0)
    return task


async def _land(task, f, value=None, error=None):
    if error is not None:
        f.set_exception(error)
    else:
        f.set_result(value)
    return await task


async def _dead(d, out):
    task = await _ask(d)
    await _land(task, out.pop(), error=RuntimeError('down'))
    assert d.state() == 'dead'


@pytest.mark.asyncio
async def test_a_second_check_while_the_trial_is_out_probes_nothing():
    # 7 Dec 2026: the loop's trial and a check made by hand both passed the open circuit once the
    # reset was over, so a dead target got two probes, and each outcome moved the circuit
    d, clock, out, seen = _slow_detector()
    await _dead(d, out)
    clock[0] = 10
    trial = await _ask(d)
    assert len(out) == 1
    for t in (10, 11, 500):
        clock[0] = t
        second = await _ask(d)
        assert second.done() and str(second.result().error) == 'circuit open'
        assert len(out) == 1 and d.state() == 'dead'
    # the trial fails: dead, and the wait starts again from the time the trial asked
    clock[0] = 12
    r = await _land(trial, out.pop(), error=RuntimeError('still down'))
    assert str(r.error) == 'still down' and d.state() == 'dead' and seen['opened'] == 1
    clock[0] = 19
    assert str((await d.check()).error) == 'circuit open' and out == []
    # the next trial succeeds: one probe, and the detector is back
    clock[0] = 20
    trial = await _ask(d)
    second = await _ask(d)
    assert len(out) == 1 and second.done() and str(second.result().error) == 'circuit open'
    r = await _land(trial, out.pop(), value='bad')
    assert r.value == 'bad' and d.state() == 'degraded' and seen['alerts'] == ['bad']
    assert len(d.history()) == 3


@pytest.mark.asyncio
async def test_a_result_that_lands_after_the_circuit_opened_changes_nothing():
    # 7 Dec 2026: such a result was handled as if the circuit were closed: a failure opened it a
    # second time and moved the wait, a reading raised KeyError out of check() or set the health
    # to healthy with the circuit still open
    for late in ('ok', 'bad', RuntimeError('down')):
        d, clock, out, seen = _slow_detector()
        first, second = await _ask(d), await _ask(d)
        assert len(out) == 2
        await _land(first, out.pop(0), error=RuntimeError('down'))
        assert d.state() == 'dead' and seen['opened'] == 1
        clock[0] = 5
        r = await _land(second, out.pop(), **({'error': late} if isinstance(late, Exception) else {'value': late}))
        assert (r.error is late) if isinstance(late, Exception) else (r.value == late)
        assert d.state() == 'dead' and seen['opened'] == 1 and seen['alerts'] == [] and seen['changes'] == [('healthy', 'dead')]
        assert len(d.history()) == 2
        clock[0] = 9
        assert str((await d.check()).error) == 'circuit open'  # the wait was not moved
        clock[0] = 10
        trial = await _ask(d)
        assert len(out) == 1
        await _land(trial, out.pop(), value='ok')
        assert d.state() == 'healthy'


@pytest.mark.asyncio
async def test_a_trial_that_is_cancelled_does_not_hold_the_circuit():
    d, clock, out, seen = _slow_detector()
    await _dead(d, out)
    clock[0] = 10
    trial = await _ask(d)
    trial.cancel()
    with pytest.raises(asyncio.CancelledError):
        await trial
    out.clear()
    assert d.state() == 'dead'
    trial = await _ask(d)
    assert len(out) == 1
    await _land(trial, out.pop(), value='ok')
    assert d.state() == 'healthy'


@pytest.mark.asyncio
async def test_checks_that_overlap_on_a_closed_circuit_all_count():
    d, clock, out, seen = _slow_detector(threshold=3)
    a, b = await _ask(d), await _ask(d)
    assert len(out) == 2
    await _land(b, out.pop(), value='bad')
    assert d.state() == 'degraded' and seen['alerts'] == ['bad']
    await _land(a, out.pop(), value='ok')
    assert d.state() == 'healthy'
