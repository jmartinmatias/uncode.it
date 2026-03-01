"""
Tests for debounce primitive.
"""

import pytest
import time
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import debounce

DELAY = 80  # ms


class TestDebounce:
    """Tests for debounce (trailing edge, default)."""

    def test_should_call_fn_after_delay(self):
        """Should call fn after the delay period."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)
        d("hello")
        time.sleep((DELAY + 40) / 1000)  # wait beyond delay
        assert calls == ["hello"]

    def test_should_reset_timer_on_rapid_calls(self):
        """Should only fire once for a burst of calls."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)

        d(1)
        time.sleep(0.02)
        d(2)
        time.sleep(0.02)
        d(3)

        time.sleep((DELAY + 40) / 1000)
        assert calls == [3]  # Only last call fired

    def test_should_use_last_call_arguments(self):
        """Should use arguments from the last call in a burst."""
        calls = []
        d = debounce(lambda *args: calls.append(args), delay_ms=DELAY)

        d(1, 2)
        d(3, 4)
        d(5, 6)  # last

        time.sleep((DELAY + 40) / 1000)
        assert calls == [(5, 6)]

    def test_should_fire_for_each_separate_burst(self):
        """Should fire once per distinct burst (quiet period separating them)."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)

        d("first burst")
        time.sleep((DELAY + 50) / 1000)  # Wait for first burst to fire

        d("second burst")
        time.sleep((DELAY + 50) / 1000)  # Wait for second burst

        assert calls == ["first burst", "second burst"]

    def test_should_not_fire_if_cancelled(self):
        """Should not execute fn if cancel() is called before timer fires."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)

        d("will not fire")
        d.cancel()

        time.sleep((DELAY + 40) / 1000)
        assert calls == []

    def test_cancel_should_clear_pending_state(self):
        """After cancel, flush should do nothing."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)

        d("pending")
        d.cancel()
        d.flush()  # Nothing pending after cancel

        time.sleep(0.05)
        assert calls == []

    def test_should_flush_immediately(self):
        """flush() should execute pending call immediately."""
        calls = []
        d = debounce(calls.append, delay_ms=5000)  # Long delay

        d("pending call")
        time.sleep(0.01)  # Not enough time for timer to fire
        assert calls == []  # Not fired yet

        d.flush()  # Execute immediately
        assert calls == ["pending call"]

    def test_flush_should_cancel_pending_timer(self):
        """After flush(), timer should not fire again."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)

        d("value")
        d.flush()  # Fires immediately

        time.sleep((DELAY + 40) / 1000)  # Wait for original timer
        assert calls == ["value"]  # Should only have fired once

    def test_flush_with_nothing_pending_should_do_nothing(self):
        """flush() with no pending call should be a no-op."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)

        d.flush()  # Nothing pending
        assert calls == []

    def test_should_return_void_from_call(self):
        """Debounced call returns None (fire-and-forget)."""
        d = debounce(lambda x: x * 2, delay_ms=DELAY)
        result = d(5)
        assert result is None
        d.cancel()


class TestDebounceLeading:
    """Tests for leading edge debounce."""

    def test_should_fire_immediately_on_first_call_leading(self):
        """Leading mode: should fire on first call of a burst."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY, leading=True)

        d("immediate")
        # Should have fired immediately
        assert calls == ["immediate"]

    def test_leading_should_not_fire_again_during_wait_period(self):
        """Leading mode: subsequent calls in burst should NOT fire."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY, leading=True)

        d("first")
        time.sleep(0.01)
        d("second")  # Within delay, should NOT fire again
        time.sleep(0.01)
        d("third")   # Still within delay

        time.sleep((DELAY + 40) / 1000)  # Wait out the delay
        assert calls == ["first"]  # Only first fired

    def test_leading_should_allow_firing_again_after_quiet_period(self):
        """Leading mode: should fire again after quiet period."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY, leading=True)

        d("burst 1")
        time.sleep((DELAY + 50) / 1000)  # Let timer expire

        d("burst 2")  # New burst — should fire immediately
        assert calls == ["burst 1", "burst 2"]
        d.cancel()
