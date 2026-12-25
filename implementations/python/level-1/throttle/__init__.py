"""throttle -- Limit execution frequency.

Guarantees *fn* runs at most once per interval.  Leading-edge fires
immediately on first call; optional trailing-edge fires at end of interval.

Exports:
    throttle(fn, interval_ms, trailing=False, leading=True)
    ThrottledFunction
"""

from __future__ import annotations

import math
import threading
import time
from typing import Any, Callable, Optional

__all__ = ["throttle", "ThrottledFunction"]


class ThrottledFunction:
    """Rate-limited wrapper around a callable.

    Args:
        fn: Function to throttle (fire-and-forget).
        interval_ms: Minimum milliseconds between executions. Not a number, or below zero,
            counts as 0 (every call fires). Infinite lets one call through, ever.
        trailing: Also fire at the end of the interval with the last args that arrived inside it.
        leading: Fire on the first call of each interval (default). With both off nothing fires.

    Rules proved in Lean (``throttle`` section of proofs/lean/Uncode/Level1.lean): two firings
    are never closer than the interval, in any mode; it never fires more often than it was
    called; the trailing firing starts the next interval; cancel drops the waiting call and
    does not reopen the gate.

    *fn* is always called outside the lock, so it may call the throttled function or cancel.
    """

    __slots__ = ("_fn", "_interval_s", "_trailing", "_leading", "_window_end", "_timer", "_pending", "_lock", "_gen")

    def __init__(
        self,
        fn: Callable[..., Any],
        interval_ms: float,
        trailing: bool = False,
        leading: bool = True,
    ) -> None:
        self._fn = fn
        self._interval_s = _clean_interval(interval_ms)
        self._trailing = trailing
        self._leading = leading
        # None until the first interval opens. Never compared with zero: the monotonic
        # clock starts at an arbitrary point, often the time the machine was started.
        self._window_end: Optional[float] = None
        self._timer: Optional[threading.Timer] = None
        self._pending: Optional[tuple[tuple[Any, ...], dict[str, Any]]] = None
        self._lock = threading.Lock()
        self._gen = 0  # every new timer and cancel makes older timers stale

    # -- public interface ----------------------------------------------------

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        late = None
        fire_now = False
        with self._lock:
            now = time.monotonic()
            if self._window_end is not None and now < self._window_end:
                self._wait(args, kwargs, self._window_end - now)
            elif self._pending is not None:
                # The interval is over but its timer has not run yet: the waiting call goes
                # first, and this one waits in the interval that firing opens.
                late = self._take_waiting(now)
                self._wait(args, kwargs, self._window_end - now)
            elif self._leading:
                self._open(now)
                fire_now = True
            else:
                self._window_end = now + self._interval_s
                self._wait(args, kwargs, self._interval_s)
        if late is not None:
            self._run(late[0], late[1])
        if fire_now:
            self._run(args, kwargs)

    def cancel(self) -> None:
        """Drop the waiting trailing call. The interval itself keeps running."""
        with self._lock:
            self._stop_timer()
            self._pending = None

    # -- internals -----------------------------------------------------------

    def _open(self, now: float) -> None:
        """Open the interval of a call that fires. It has no end until the function has come back and
        ``_run`` sets one. An interval of 0 holds nothing back, not even a call that *fn* makes
        (caller holds lock)."""
        self._window_end = math.inf if self._interval_s else now

    def _wait(self, args: tuple[Any, ...], kwargs: dict[str, Any], remaining_s: float) -> None:
        """Keep this call for the end of the interval (caller holds lock)."""
        if not self._trailing:
            return
        self._pending = (args, kwargs)
        self._arm(remaining_s)

    def _arm(self, remaining_s: float) -> None:
        """Start the timer for the waiting call, unless one is running (caller holds lock)."""
        if self._timer is None and remaining_s <= threading.TIMEOUT_MAX:
            timer = threading.Timer(max(remaining_s, 0.0), self._expire, args=(self._gen,))
            timer.daemon = True
            timer.start()
            self._timer = timer

    def _take_waiting(self, now: float) -> Optional[tuple[tuple[Any, ...], dict[str, Any]]]:
        """Hand back the waiting call and open the next interval for it (caller holds lock)."""
        self._stop_timer()
        pending = self._pending
        self._pending = None
        if pending is not None:
            self._open(now)
        return pending

    def _expire(self, gen: int) -> None:
        with self._lock:
            # A timer that was cancelled or replaced after it had already started to fire.
            if gen != self._gen:
                return
            now = time.monotonic()
            if self._window_end is not None and now < self._window_end and self._pending is not None:
                # A timer can run a little early: wait out the rest.
                self._timer = None
                self._arm(self._window_end - now)
                return
            pending = self._take_waiting(now)
        if pending is not None:
            self._run(pending[0], pending[1])

    def _run(self, args: tuple[Any, ...], kwargs: dict[str, Any]) -> None:
        """Call the function, then count the interval from the moment it came back.

        Deciding to fire and running are not the same instant: seen from inside the function two
        runs could be a hair closer than the interval (29.93 ms on 30 was measured), and a function
        slower than the interval ran twice at once. So the interval opened by ``_open`` ends one
        interval after the function came back, and the next run cannot start before that. The calls
        that arrive while the function runs are held back like any other inside the interval."""
        try:
            self._fn(*args, **kwargs)
        finally:
            with self._lock:
                self._window_end = time.monotonic() + self._interval_s
                if self._pending is not None:
                    self._arm(self._interval_s)

    def _stop_timer(self) -> None:
        self._gen += 1
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None


def _clean_interval(interval_ms: Any) -> float:
    """Seconds between firings; 0 for an interval that is no number or below zero."""
    if isinstance(interval_ms, bool) or not isinstance(interval_ms, (int, float)) or interval_ms != interval_ms or interval_ms < 0:
        return 0.0
    return math.inf if interval_ms == math.inf else interval_ms / 1000.0


def throttle(
    fn: Callable[..., Any],
    interval_ms: float,
    trailing: bool = False,
    leading: bool = True,
) -> ThrottledFunction:
    """Create a throttled version of *fn*.

    Args:
        fn: Function to throttle (return value is ignored).
        interval_ms: Minimum milliseconds between executions.
        trailing: Also fire at end of interval with last args.
        leading: Fire on the first call of each interval (default True).

    Returns:
        A ``ThrottledFunction`` with a ``.cancel()`` method.
    """
    return ThrottledFunction(fn, interval_ms=interval_ms, trailing=trailing, leading=leading)
