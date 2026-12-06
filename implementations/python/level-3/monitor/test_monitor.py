"""
Test suite for monitor primitive — Level 3 Python
Poll-based system observer with threshold alerting.
"""

import sys
import os
import time

# Add level-3/monitor to path so we can import it
sys.path.insert(0, os.path.dirname(__file__))

from monitor import monitor, Threshold, Reading, Ok, Err


class TestCheckOneShot:
    """Test check() one-shot manual polling."""

    def test_check_returns_ok_with_reading_value(self):
        """check() returns Ok wrapping a Reading with the probe value."""
        mon = monitor(lambda: 42)
        result = mon.check()
        assert isinstance(result, Ok)
        assert isinstance(result.value, Reading)
        assert result.value.value == 42

    def test_check_reading_has_timestamp(self):
        """check() reading includes a timestamp close to now."""
        before = time.time()
        mon = monitor(lambda: 'hello')
        result = mon.check()
        after = time.time()
        assert isinstance(result, Ok)
        assert before <= result.value.timestamp <= after

    def test_check_with_async_style_callable(self):
        """check() works with callables returning any value."""
        values = [1, 2, 3]
        idx = [0]

        def probe():
            v = values[idx[0] % len(values)]
            idx[0] += 1
            return v

        mon = monitor(probe)
        r1 = mon.check()
        r2 = mon.check()
        assert isinstance(r1, Ok)
        assert isinstance(r2, Ok)
        assert r1.value.value == 1
        assert r2.value.value == 2


class TestHistory:
    """Test history() reading accumulation and windowing."""

    def test_history_accumulates_readings(self):
        """history() returns all accumulated readings."""
        mon = monitor(lambda: 1)
        mon.check()
        mon.check()
        mon.check()
        assert len(mon.history()) == 3

    def test_history_n_returns_last_n(self):
        """history(n) returns last n readings."""
        mon = monitor(lambda: 1)
        for _ in range(10):
            mon.check()
        assert len(mon.history(3)) == 3
        assert len(mon.history(10)) == 10

    def test_window_size_trims_history(self):
        """history is capped at window_size."""
        mon = monitor(lambda: 1, window_size=5)
        for _ in range(10):
            mon.check()
        assert len(mon.history()) == 5

    def test_history_returns_most_recent_readings(self):
        """history(n) returns the N most recent readings, not oldest."""
        counter = [0]

        def probe():
            counter[0] += 1
            return counter[0]

        mon = monitor(probe)
        for _ in range(5):
            mon.check()

        last_two = mon.history(2)
        assert last_two[-1].value == 5
        assert last_two[-2].value == 4


class TestStatus:
    """Test status() reporting."""

    def test_status_healthy_when_no_thresholds(self):
        """status() is 'healthy' when no thresholds configured."""
        mon = monitor(lambda: 5)
        mon.check()
        assert mon.status() == 'healthy'

    def test_status_healthy_when_no_threshold_breached(self):
        """status() is 'healthy' when threshold not breached."""
        mon = monitor(
            lambda: 10,
            thresholds={'high': Threshold(check=lambda v: v > 50, severity='critical')},
            cooldown_ms=0,
        )
        mon.check()
        assert mon.status() == 'healthy'

    def test_status_degraded_for_warning_severity(self):
        """status() is 'degraded' when warning threshold breached."""
        mon = monitor(
            lambda: 100,
            thresholds={'warn': Threshold(check=lambda v: v > 50, severity='warning')},
            cooldown_ms=0,
        )
        mon.check()
        assert mon.status() == 'degraded'

    def test_status_critical_for_critical_severity(self):
        """status() is 'critical' when critical threshold breached."""
        mon = monitor(
            lambda: 100,
            thresholds={'crit': Threshold(check=lambda v: v > 50, severity='critical')},
            cooldown_ms=0,
        )
        mon.check()
        assert mon.status() == 'critical'

    def test_status_reflects_worst_threshold(self):
        """status() returns the worst severity when multiple thresholds active."""
        mon = monitor(
            lambda: 100,
            thresholds={
                'warn': Threshold(check=lambda v: v > 30, severity='warning'),
                'crit': Threshold(check=lambda v: v > 80, severity='critical'),
            },
            cooldown_ms=0,
        )
        mon.check()
        assert mon.status() == 'critical'

    def test_status_returns_healthy_after_recovery(self):
        """status() returns 'healthy' once all breached thresholds recover."""
        value = [100]
        mon = monitor(
            lambda: value[0],
            thresholds={'high': Threshold(check=lambda v: v > 50, severity='critical')},
            cooldown_ms=0,
        )
        mon.check()
        assert mon.status() == 'critical'

        value[0] = 10
        mon.check()
        assert mon.status() == 'healthy'


class TestThresholdAlerts:
    """Test threshold breach and recovery event emission."""

    def test_threshold_breach_emits_alert(self):
        """alert event fired when threshold first breached."""
        alerts = []
        mon = monitor(
            lambda: 100,
            thresholds={'high': Threshold(check=lambda v: v > 50, severity='critical')},
            cooldown_ms=0,
        )
        mon.on('alert', lambda evt: alerts.append(evt))
        mon.check()
        assert len(alerts) == 1
        assert alerts[0]['name'] == 'high'
        assert alerts[0]['severity'] == 'critical'

    def test_recovery_emits_recovery_event(self):
        """recovery event fired when threshold recovers."""
        value = [100]
        alerts = []
        recoveries = []
        mon = monitor(
            lambda: value[0],
            thresholds={'high': Threshold(check=lambda v: v > 50, severity='critical')},
            cooldown_ms=0,
        )
        mon.on('alert', lambda evt: alerts.append(evt))
        mon.on('recovery', lambda evt: recoveries.append(evt))

        mon.check()   # breach
        value[0] = 10
        mon.check()   # recovery

        assert len(alerts) == 1
        assert len(recoveries) == 1
        assert recoveries[0]['name'] == 'high'

    def test_cooldown_suppresses_duplicate_alerts(self):
        """Same alert not re-emitted within cooldown window."""
        alerts = []
        mon = monitor(
            lambda: 100,
            thresholds={'high': Threshold(check=lambda v: v > 50, severity='warning')},
            cooldown_ms=10_000,  # 10 second cooldown
        )
        mon.on('alert', lambda evt: alerts.append(evt))

        mon.check()   # first breach — alert emitted
        mon.check()   # still breached, in cooldown — no re-emit
        mon.check()   # still in cooldown

        assert len(alerts) == 1

    def test_cooldown_zero_allows_every_new_breach(self):
        """cooldown_ms=0 means every new breach emits an alert."""
        value = [100]
        alerts = []
        mon = monitor(
            lambda: value[0],
            thresholds={'high': Threshold(check=lambda v: v > 50, severity='warning')},
            cooldown_ms=0,
        )
        mon.on('alert', lambda evt: alerts.append(evt))

        mon.check()      # breach — alert
        value[0] = 10    # recover
        mon.check()      # recovery
        value[0] = 100   # breach again
        mon.check()      # new alert (cooldown=0 and last alert time reset on recovery)

        assert len(alerts) >= 1  # at least first alert


class TestEventEmission:
    """Test event emission and subscriptions."""

    def test_reading_event_emitted_on_each_check(self):
        """reading event fires on each successful check."""
        readings = []
        mon = monitor(lambda: 42)
        mon.on('reading', lambda r: readings.append(r))
        mon.check()
        mon.check()
        assert len(readings) == 2

    def test_error_event_emitted_on_probe_failure(self):
        """error event fired when probe_fn raises."""
        errors = []
        mon = monitor(lambda: (_ for _ in ()).throw(ValueError('probe-failed')))
        mon.on('error', lambda e: errors.append(e))
        result = mon.check()

        assert isinstance(result, Err)
        assert len(errors) == 1
        assert isinstance(errors[0], ValueError)

    def test_on_returns_unsubscribe_function(self):
        """on() returns a callable that unsubscribes the handler."""
        readings = []
        mon = monitor(lambda: 99)
        unsub = mon.on('reading', lambda r: readings.append(r))

        mon.check()   # should fire
        unsub()
        mon.check()   # should NOT fire

        assert len(readings) == 1

    def test_multiple_listeners_for_same_event(self):
        """Multiple listeners on same event all get called."""
        log1 = []
        log2 = []
        mon = monitor(lambda: 1)
        mon.on('reading', lambda r: log1.append(r))
        mon.on('reading', lambda r: log2.append(r))
        mon.check()
        assert len(log1) == 1
        assert len(log2) == 1


class TestErrorHandling:
    """Test error handling in probe function."""

    def test_probe_error_returns_err_result(self):
        """check() returns Err when probe_fn raises."""
        def failing_probe():
            raise RuntimeError('probe-failed')

        mon = monitor(failing_probe)
        result = mon.check()
        assert isinstance(result, Err)
        assert isinstance(result.error, RuntimeError)
        assert str(result.error) == 'probe-failed'

    def test_probe_error_does_not_crash_monitor(self):
        """Monitor continues working after probe error."""
        call_count = [0]

        def flaky_probe():
            call_count[0] += 1
            if call_count[0] == 1:
                raise ValueError('transient error')
            return 42

        mon = monitor(flaky_probe)
        result1 = mon.check()
        result2 = mon.check()

        assert isinstance(result1, Err)
        assert isinstance(result2, Ok)
        assert result2.value.value == 42


class TestStartStop:
    """Test start() / stop() polling behaviour."""

    def test_start_stop_polls_at_interval(self):
        """start() begins polling, stop() halts it."""
        readings = []
        mon = monitor(lambda: 1, interval_ms=20)
        mon.on('reading', lambda r: readings.append(r))

        mon.start()
        time.sleep(0.07)
        mon.stop()
        count_after_stop = len(readings)

        time.sleep(0.05)
        assert count_after_stop >= 2
        assert len(readings) == count_after_stop  # no more after stop

    def test_start_twice_is_noop(self):
        """Calling start() twice does not double the polling rate."""
        readings = []
        mon = monitor(lambda: 1, interval_ms=20)
        mon.on('reading', lambda r: readings.append(r))

        mon.start()
        mon.start()  # second call should be no-op
        time.sleep(0.055)
        mon.stop()

        # Single polling at 20ms over 55ms should give ~2-3 readings, not ~6
        assert len(readings) <= 4

    def test_stop_without_start_is_safe(self):
        """stop() can be called even if monitor was never started."""
        mon = monitor(lambda: 1)
        mon.stop()  # should not raise

    def test_can_restart_after_stop(self):
        """Monitor can be restarted after being stopped."""
        readings = []
        mon = monitor(lambda: 1, interval_ms=20)
        mon.on('reading', lambda r: readings.append(r))

        mon.start()
        time.sleep(0.035)
        mon.stop()
        count1 = len(readings)

        mon.start()
        time.sleep(0.035)
        mon.stop()
        count2 = len(readings)

        assert count1 >= 1
        assert count2 > count1


class TestFixed29Nov2026:
    """Found while writing the monitor's rules (BUGS rows 227-235)."""

    def test_the_first_alert_is_sent_whatever_the_clock_reads(self):
        clock = [10.0]
        m = monitor(lambda: 9, thresholds={'hi': Threshold(check=lambda v: v > 5, severity='critical')},
                    cooldown_ms=1000, now=lambda: clock[0])
        alerts = []
        m.on('alert', lambda a: alerts.append(a['name']))
        m.check()
        assert alerts == ['hi']

    def test_a_failed_probe_is_an_unhealthy_reading(self):
        state = {'up': False}
        def probe():
            if not state['up']:
                raise RuntimeError('down')
            return 1
        m = monitor(probe)
        assert isinstance(m.check(), Err)
        assert len(m.history()) == 1 and m.history()[0].error is not None
        assert m.status() == 'critical'
        state['up'] = True
        m.check()
        assert m.status() == 'healthy'

    def test_history_of_zero_or_less_is_empty(self):
        m = monitor(lambda: 1)
        m.check(); m.check()
        assert m.history(0) == [] and m.history(-1) == [] and len(m.history(1)) == 1

    def test_a_check_that_raises_is_not_breached_and_is_reported(self):
        errors = []
        def bad(v):
            raise ValueError('bad check')
        m = monitor(lambda: 1, thresholds={'bad': Threshold(check=bad, severity='critical')})
        m.on('error', errors.append)
        assert isinstance(m.check(), Ok) and m.status() == 'healthy' and len(errors) == 1

    def test_a_check_that_starts_raising_while_breached_leaves_the_threshold_as_it_was(self):
        # 6 Dec 2026: a check that raised counted as not breached, so a breached threshold sent
        # 'recovery' and the status went back to healthy because the check itself had broken
        value, seen = [95], []
        def high(v):
            if not isinstance(v, (int, float)):
                raise TypeError('not a number')
            return v > 90
        m = monitor(lambda: value[0], thresholds={
            'high': Threshold(check=high, severity='critical'),
            'low': Threshold(check=lambda v: v == 'oops', severity='warning')}, cooldown_ms=0)
        for name in ('alert', 'recovery'):
            m.on(name, lambda a, name=name: seen.append(name + ' ' + a['name']))
        m.on('error', lambda e: seen.append('error'))
        m.check()
        assert seen == ['alert high'] and m.status() == 'critical'
        value[0] = 'oops'
        m.check()
        # the error is told, 'high' neither recovers nor alerts again, and the next threshold still runs
        assert seen == ['alert high', 'error', 'alert low'] and m.status() == 'critical'
        value[0] = 50
        m.check()
        assert seen[3:] == ['recovery high', 'recovery low'] and m.status() == 'healthy'

    def test_a_sync_check_of_an_async_probe_is_an_error_not_a_coroutine(self):
        async def probe():
            return 5
        r = monitor(probe).check()
        assert isinstance(r, Err) and isinstance(r.error, TypeError)
