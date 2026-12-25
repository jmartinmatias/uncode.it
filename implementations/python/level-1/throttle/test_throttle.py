"""
Tests for throttle primitive.
"""

import pytest
import time
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import throttle

INTERVAL = 80  # ms



def _eventually(cond, limit_s=3.0):
    """Wait until cond() holds, up to limit_s seconds (added 29 Nov 2026)."""
    deadline = time.monotonic() + limit_s
    while not cond() and time.monotonic() < deadline:
        time.sleep(0.002)

class TestThrottle:
    """Tests for throttle (leading edge, default)."""

    def test_should_execute_first_call_immediately(self):
        """First call should always execute immediately."""
        calls = []
        t = throttle(calls.append, interval_ms=INTERVAL)

        t("first")
        assert calls == ["first"]

    def test_should_ignore_rapid_calls_within_interval(self):
        """Calls within the interval should be dropped."""
        calls = []
        t = throttle(calls.append, interval_ms=INTERVAL)

        t(1)
        t(2)  # within interval — ignored
        t(3)  # within interval — ignored

        assert calls == [1]

    def test_should_allow_call_after_interval_passes(self):
        """Should allow execution again after interval."""
        calls = []
        t = throttle(calls.append, interval_ms=INTERVAL)

        t("first")
        time.sleep((INTERVAL + 20) / 1000)
        t("second")

        assert calls == ["first", "second"]

    def test_should_fire_at_most_once_per_interval(self):
        """Rapid calls should not exceed one execution per interval."""
        calls = []
        # Use a large interval so OS scheduling jitter can't cause false positives
        t = throttle(calls.append, interval_ms=500)

        # Fire 5 calls with no sleep (synchronous burst)
        for i in range(5):
            t(i)

        # Should have fired exactly once (first call)
        assert len(calls) == 1
        assert calls[0] == 0

    def test_should_return_none(self):
        """Throttled call should return None (fire-and-forget)."""
        t = throttle(lambda x: x * 2, interval_ms=INTERVAL)
        result = t(5)
        assert result is None

    def test_cancel_should_prevent_trailing_execution(self):
        """cancel() should stop any pending trailing execution."""
        calls = []
        t = throttle(calls.append, interval_ms=INTERVAL, trailing=True)

        t(1)       # fires immediately
        t(2)       # queued as trailing

        t.cancel()
        time.sleep((INTERVAL + 20) / 1000)

        assert calls == [1]  # trailing was cancelled

    def test_should_work_with_multiple_intervals(self):
        """Should fire once per interval across multiple intervals."""
        calls = []
        t = throttle(calls.append, interval_ms=INTERVAL)

        t(1)                                          # fires
        time.sleep((INTERVAL + 20) / 1000)
        t(2)                                          # fires
        time.sleep((INTERVAL + 20) / 1000)
        t(3)                                          # fires

        assert calls == [1, 2, 3]


class TestThrottleTrailing:
    """Tests for throttle with trailing=True."""

    def test_should_fire_at_end_of_interval_with_last_args(self):
        """Trailing mode should execute at end of interval with last arguments."""
        calls = []
        t = throttle(calls.append, interval_ms=INTERVAL, trailing=True)

        t(1)  # fires immediately
        t(2)  # queued for trailing
        t(3)  # updates trailing args

        _eventually(lambda: len(calls) >= 2)  # changed 29 Nov 2026: waits for the timer (a fixed sleep failed on a busy machine)

        assert calls[0] == 1   # first fired immediately
        assert calls[1] == 3   # trailing fired with last args

    def test_should_fire_leading_and_trailing(self):
        """With trailing=True, fires at both leading edge AND trailing edge."""
        calls = []
        t = throttle(calls.append, interval_ms=INTERVAL, trailing=True)

        t("start")   # leading: fires immediately
        time.sleep(0.01)
        t("middle")  # queued for trailing
        time.sleep(0.01)
        t("end")     # updates trailing args

        _eventually(lambda: "end" in calls)  # changed 29 Nov 2026: waits for the timer (a fixed sleep failed on a busy machine)

        assert "start" in calls   # leading edge
        assert "end" in calls     # trailing edge


class TestProvedRules:
    """Rules proved in Lean (throttle section of proofs/lean/Uncode/Level1.lean)."""

    def test_spec_s9_zero_interval_every_call_fires(self):
        calls = []
        t = throttle(calls.append, interval_ms=0)
        t(1)
        t(2)
        t(3)
        assert calls == [1, 2, 3]

    def test_spec_s10_leading_off_trailing_on_skips_first_and_fires_last(self):
        calls = []
        t = throttle(calls.append, interval_ms=40, leading=False, trailing=True)
        t(1)
        t(2)
        t(3)
        assert calls == []
        _eventually(lambda: calls == [3])  # changed 29 Nov 2026: waits for the timer (a fixed sleep failed on a busy machine)
        assert calls == [3]

    def test_spec_s11_firings_are_never_closer_than_the_interval(self):
        for options in ({}, {"trailing": True}, {"leading": False, "trailing": True}):
            stamps = []
            t = throttle(lambda: stamps.append(time.monotonic()), interval_ms=30, **options)
            for i in range(40):
                t()
                # Changed 7 Dec 2026: a cancel every 7 calls came about 28 ms apart, inside the 30 ms
                # interval, so with leading off every waiting call could be cancelled before it fired
                # and the test then saw one firing (it failed so on a busy machine). Every 13 calls
                # leaves room for a firing between two cancels.
                if i % 13 == 0:
                    t.cancel()
                time.sleep(0.004)
            _eventually(lambda: len(stamps) >= 2)
            assert len(stamps) >= 2
            # No slack: the stamps are taken inside the function, and the interval is counted from
            # the moment the function comes back, so two stamps cannot be closer than the interval.
            assert all(b - a >= 0.030 for a, b in zip(stamps, stamps[1:])), (options, stamps)

    def test_spec_no_run_starts_while_the_last_one_still_runs(self):
        # Found 25 Dec 2026 by scripts/throttle_diff.py. "The next run cannot start sooner than one
        # interval after the last one ended" (SPEC.md). A function slower than the interval ran twice
        # at once: the interval was over before the function came back.
        import threading

        for trailing in (False, True):
            runs, began, may_end = [], threading.Event(), threading.Event()

            def fn(x):
                start = time.monotonic()
                if x == 1:
                    began.set()
                    may_end.wait(5)
                runs.append((x, start, time.monotonic()))

            t = throttle(fn, interval_ms=10, trailing=trailing)
            first = threading.Thread(target=t, args=(1,))
            first.start()
            began.wait(5)
            time.sleep(0.04)  # longer than the interval, and call 1 still runs
            t(2)
            time.sleep(0.04)
            assert runs == []
            may_end.set()
            first.join()
            _eventually(lambda: len(runs) == 1 + trailing)
            assert [x for x, _, _ in runs] == ([1, 2] if trailing else [1])
            assert all(b[1] - a[2] >= 0.010 for a, b in zip(runs, runs[1:])), runs

    def test_spec_s12_the_trailing_firing_starts_the_next_interval(self):
        calls = []
        t = throttle(calls.append, interval_ms=200, trailing=True)
        t(1)
        t(2)
        _eventually(lambda: calls == [1, 2])  # changed 29 Nov 2026: waits for the timer (a fixed sleep failed on a busy machine); 200 ms leaves room
        t(3)  # inside the interval the trailing firing opened
        assert calls == [1, 2]
        _eventually(lambda: calls == [1, 2, 3])
        assert calls == [1, 2, 3]

    def test_spec_s13_never_fires_more_often_than_called(self):
        fired = []
        t = throttle(fired.append, interval_ms=5, trailing=True)
        for i in range(20):
            t(i)
            if i % 4 == 0:
                time.sleep(0.007)
        time.sleep(0.03)
        assert 0 < len(fired) <= 20
        assert set(fired) <= set(range(20))

    def test_spec_s14_an_interval_that_is_no_number_or_below_zero_counts_as_zero(self):
        calls = []
        for bad in (float("nan"), -50, "soon", None):
            t = throttle(calls.append, interval_ms=bad)
            t(1)
            t(2)
        assert len(calls) == 8

    def test_spec_s15_the_first_call_fires_however_long_the_interval(self):
        # The interval is longer than this machine has been running. Until 24 Nov 2026 the
        # first call was swallowed: "never fired" was stored as time 0 on a clock that
        # starts at an arbitrary point.
        for big in ((time.monotonic() + 3600) * 1000, float("inf")):
            calls = []
            t = throttle(calls.append, interval_ms=big, trailing=True)
            t(1)
            t(2)
            assert calls == [1]
            t.cancel()

    def test_spec_s16_a_function_that_raises_still_closes_the_gate(self):
        runs = []

        def boom():
            runs.append(1)
            raise ValueError("boom")

        t = throttle(boom, interval_ms=50)
        with pytest.raises(ValueError):
            t()
        t()
        assert runs == [1]

    def test_spec_s17_cancel_does_not_reopen_the_gate(self):
        calls = []
        t = throttle(calls.append, interval_ms=50)
        t(1)
        t.cancel()
        t(2)
        assert calls == [1]

    def test_spec_s18_a_cancelled_timer_that_already_started_to_fire_does_nothing(self):
        calls = []
        t = throttle(calls.append, interval_ms=40, trailing=True)
        t(1)
        t(2)
        stale = t._timer
        t.cancel()
        t(3)  # waits again, with a new timer
        stale.function(*stale.args)
        assert calls == [1]
        _eventually(lambda: calls == [1, 3])  # changed 29 Nov 2026: waits for the timer (a fixed sleep failed on a busy machine)
        assert calls == [1, 3]

    def test_spec_s19_the_function_may_call_back_in(self):
        import threading

        calls = []

        def fn(x):
            calls.append(x)
            t.cancel()
            t(x + 1)

        t = throttle(fn, interval_ms=30, trailing=True)
        th = threading.Thread(target=lambda: t(1), daemon=True)
        th.start()
        th.join(1)
        assert not th.is_alive()
        _eventually(lambda: len(calls) >= 2)  # changed 29 Nov 2026: waits for the timer (a fixed sleep failed on a busy machine)
        t.cancel()
        assert calls[:2] == [1, 2]
