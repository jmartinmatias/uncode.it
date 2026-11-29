"""
Tests for debounce primitive.
"""

import time
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import debounce

DELAY = 300  # ms (was 80: the gaps in a burst could pass it on a busy machine; 29 Nov 2026)



def _eventually(cond, limit_s=3.0):
    """Wait until cond() holds, up to limit_s seconds (added 29 Nov 2026)."""
    deadline = time.monotonic() + limit_s
    while not cond() and time.monotonic() < deadline:
        time.sleep(0.002)

class TestDebounce:
    """Tests for debounce (trailing edge, default)."""

    def test_should_call_fn_after_delay(self):
        """Should call fn after the delay period."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)
        d("hello")
        _eventually(lambda: calls == ["hello"])  # waits for the timer (was a fixed sleep; 29 Nov 2026)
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

        _eventually(lambda: calls == [3])  # waits for the timer (was a fixed sleep; 29 Nov 2026)
        assert calls == [3]  # Only last call fired

    def test_should_use_last_call_arguments(self):
        """Should use arguments from the last call in a burst."""
        calls = []
        d = debounce(lambda *args: calls.append(args), delay_ms=DELAY)

        d(1, 2)
        d(3, 4)
        d(5, 6)  # last

        _eventually(lambda: calls == [(5, 6)])  # waits for the timer (was a fixed sleep; 29 Nov 2026)
        assert calls == [(5, 6)]

    def test_should_fire_for_each_separate_burst(self):
        """Should fire once per distinct burst (quiet period separating them)."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY)

        d("first burst")
        _eventually(lambda: calls == ["first burst"])  # waits for the timer (29 Nov 2026)

        d("second burst")
        _eventually(lambda: len(calls) == 2)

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

    def test_leading_fires_first_and_last_of_a_burst(self):
        """Leading mode, spec S7: the first call fires at once, the last one when the burst ends.

        Until 24 Nov 2026 this test expected ["first"] only, against the spec's own scenario.
        """
        calls = []
        d = debounce(calls.append, delay_ms=DELAY, leading=True)

        d("first")
        time.sleep(0.01)
        d("second")  # Within delay, should NOT fire again
        time.sleep(0.01)
        d("third")   # Still within delay

        _eventually(lambda: calls == ["first", "third"])  # waits for the timer (was a fixed sleep; 29 Nov 2026)
        assert calls == ["first", "third"]

    def test_leading_should_allow_firing_again_after_quiet_period(self):
        """Leading mode: should fire again after quiet period."""
        calls = []
        d = debounce(calls.append, delay_ms=DELAY, leading=True)

        d("burst 1")
        time.sleep((DELAY + 50) / 1000)  # Let timer expire

        d("burst 2")  # New burst — should fire immediately
        assert calls == ["burst 1", "burst 2"]
        d.cancel()


class TestProvedRules:
    """Rules proved in Lean (debounce section of proofs/lean/Uncode/Level1.lean)."""

    def test_spec_s11_leading_single_call_fires_once(self):
        calls = []
        d = debounce(calls.append, delay_ms=20, leading=True)
        d(1)
        time.sleep(0.06)  # no second firing
        assert calls == [1]

    def test_spec_s12_flush_fires_the_waiting_call_once(self):
        calls = []
        d = debounce(calls.append, delay_ms=20)
        d(1)
        d(2)
        d.flush()
        d.flush()
        time.sleep(0.06)  # not fired again
        assert calls == [2]

    def test_spec_s12_leading_then_flush_does_not_fire_the_same_call_again(self):
        calls = []
        d = debounce(calls.append, delay_ms=20, leading=True)
        d(1)
        d.flush()
        assert calls == [1]
        time.sleep(0.06)
        d.flush()
        assert calls == [1]

    def test_spec_s13_leading_flush_ends_the_burst(self):
        calls = []
        d = debounce(calls.append, delay_ms=40, leading=True)
        d(1)
        d.flush()
        d(2)
        assert calls == [1, 2]
        d.cancel()

    def test_spec_s14_never_fires_more_often_than_called(self):
        fired = []
        d = debounce(fired.append, delay_ms=5, leading=True)
        called = 0
        for i in range(20):
            d(i)
            called += 1
            if i % 3 == 0:
                d.flush()
            if i % 5 == 0:
                d.cancel()
            if i % 4 == 0:
                time.sleep(0.008)
        time.sleep(0.03)
        assert 0 < len(fired) <= called
        assert set(fired) <= set(range(20))

    def test_spec_s15_a_timer_that_was_replaced_cannot_fire_the_newer_call_early(self):
        calls = []
        d = debounce(calls.append, delay_ms=60)
        d(1)
        stale = d._timer
        d(2)
        # The old timer had already started to fire when the new call arrived.
        stale.function(*stale.args)
        assert calls == []
        _eventually(lambda: calls == [2])  # waits for the timer (was a fixed sleep; 29 Nov 2026)
        assert calls == [2]

    def test_spec_s16_a_delay_that_is_no_number_or_below_zero_counts_as_zero(self):
        calls = []
        for bad in (float("nan"), -50, "soon", None):
            debounce(calls.append, delay_ms=bad)(bad)
        _eventually(lambda: len(calls) == 4)  # waits for the timer (was a fixed sleep; 29 Nov 2026)
        assert len(calls) == 4

    def test_spec_s17_an_infinite_delay_fires_only_by_flush(self):
        calls = []
        for big in (float("inf"), 1e30):
            d = debounce(calls.append, delay_ms=big)
            d(big)
            time.sleep(0.02)
            assert calls == []
            d.flush()
            assert calls == [big]
            calls.clear()

    def test_spec_s18_the_function_may_cancel_flush_or_call_from_inside(self):
        import threading

        calls = []

        def fn(x):
            calls.append(x)
            d.cancel()
            d.flush()
            if x < 2:
                d(x + 1)

        d = debounce(fn, delay_ms=10, leading=True)
        t = threading.Thread(target=lambda: d(1), daemon=True)
        t.start()
        t.join(1)
        assert not t.is_alive(), "hung: the function was called while the lock was held"
        _eventually(lambda: calls == [1, 2])  # waits for the timer (was a fixed sleep; 29 Nov 2026)
        assert calls == [1, 2]
