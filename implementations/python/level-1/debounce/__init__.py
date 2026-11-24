"""debounce -- Delay execution until input settles.

If called again before the delay expires, the timer resets.  Only the last
call within a burst fires.  Provides ``.cancel()`` and ``.flush()`` methods.

Exports:
    debounce(fn, delay_ms, leading=False)
    DebouncedFunction
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Optional

__all__ = ["debounce", "DebouncedFunction"]


class DebouncedFunction:
    """Debounced wrapper around a callable.

    Args:
        fn: Function to debounce (fire-and-forget).
        delay_ms: Quiet-period in milliseconds. Not a number, or below zero, counts as 0.
            Infinite (or too long for a timer) never fires by the clock, only by flush.
        leading: When True, the first call of a burst fires at once, and the last later
            call of the burst fires when the burst ends.

    Rules proved in Lean (``debounce`` section of proofs/lean/Uncode/Level1.lean): a burst
    fires once, with the last call's arguments, after the quiet period; it never fires more
    often than it was called; cancel fires nothing; flush fires the waiting call once.

    *fn* is always called outside the lock, so it may call the debounced function, cancel
    or flush itself.
    """

    __slots__ = ("_fn", "_delay_s", "_leading", "_timer", "_pending", "_lock", "_waiting", "_gen")

    def __init__(
        self,
        fn: Callable[..., Any],
        delay_ms: float,
        leading: bool = False,
    ) -> None:
        self._fn = fn
        self._delay_s = _clean_delay(delay_ms)
        self._leading = leading
        self._timer: Optional[threading.Timer] = None
        self._pending: Optional[tuple[tuple[Any, ...], dict[str, Any]]] = None
        self._lock = threading.Lock()
        self._waiting = False  # a burst is going on
        self._gen = 0  # every new timer, cancel and flush makes older timers stale

    # -- public interface ----------------------------------------------------

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        with self._lock:
            fire_now = self._leading and not self._waiting
            self._pending = None if fire_now else (args, kwargs)
            self._waiting = True
            self._arm()
        if fire_now:
            self._fn(*args, **kwargs)

    def cancel(self) -> None:
        """Cancel any pending execution without invoking *fn*."""
        with self._lock:
            self._end_burst()

    def flush(self) -> None:
        """Execute immediately if pending, then cancel the timer."""
        with self._lock:
            pending = self._end_burst()
        if pending is not None:
            self._fn(*pending[0], **pending[1])

    # -- internals -----------------------------------------------------------

    def _arm(self) -> None:
        """Cancel the running timer and start a new one (caller holds lock)."""
        self._stop_timer()
        if self._delay_s is None:
            return
        timer = threading.Timer(self._delay_s, self._expire, args=(self._gen,))
        timer.daemon = True
        timer.start()
        self._timer = timer

    def _expire(self, gen: int) -> None:
        with self._lock:
            # A timer that was replaced or cancelled after it had already started to fire
            # must not fire the newer call early.
            if gen != self._gen:
                return
            pending = self._end_burst()
        if pending is not None:
            self._fn(*pending[0], **pending[1])

    def _end_burst(self) -> Optional[tuple[tuple[Any, ...], dict[str, Any]]]:
        """Stop the timer, forget the burst, hand back the waiting call (caller holds lock)."""
        self._stop_timer()
        pending = self._pending
        self._pending = None
        self._waiting = False
        return pending

    def _stop_timer(self) -> None:
        self._gen += 1
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None


def _clean_delay(delay_ms: Any) -> Optional[float]:
    """Seconds to wait; 0 for a delay that is no number or below zero; None for 'never by the clock'."""
    if isinstance(delay_ms, bool) or not isinstance(delay_ms, (int, float)) or delay_ms != delay_ms or delay_ms < 0:
        return 0.0
    seconds = delay_ms / 1000.0
    return None if seconds > threading.TIMEOUT_MAX else seconds


def debounce(
    fn: Callable[..., Any],
    delay_ms: float,
    leading: bool = False,
) -> DebouncedFunction:
    """Create a debounced version of *fn*.

    Args:
        fn: Function to debounce (return value is ignored).
        delay_ms: Milliseconds to wait after last call before executing.
        leading: Fire on first call of a burst (leading-edge mode).

    Returns:
        A ``DebouncedFunction`` with ``.cancel()`` and ``.flush()`` methods.
    """
    return DebouncedFunction(fn, delay_ms=delay_ms, leading=leading)
