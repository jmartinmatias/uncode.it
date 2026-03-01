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

        time.sleep((INTERVAL + 30) / 1000)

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

        time.sleep((INTERVAL + 30) / 1000)  # Wait for trailing

        assert "start" in calls   # leading edge
        assert "end" in calls     # trailing edge
