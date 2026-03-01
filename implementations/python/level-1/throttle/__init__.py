"""
Throttle primitive.

Limit execution frequency. Guarantees fn runs at most once per interval,
no matter how often called. The "rate limiter" primitive.
"""

from typing import TypeVar, Callable, Any, Optional
import time
import threading

A = TypeVar('A')


class ThrottledFunction:
    """
    A throttled wrapper around a function.

    Guarantees fn runs at most once per interval.
    Leading edge fires on first call; trailing edge (optional) fires at end of interval.

    Methods:
        __call__(*args): Attempt to call fn (may be throttled).
        cancel(): Cancel any pending trailing execution.
    """

    def __init__(
        self,
        fn: Callable,
        interval_ms: float,
        trailing: bool = False,
    ) -> None:
        self._fn = fn
        self._interval_s = interval_ms / 1000.0
        self._trailing = trailing
        self._last_call_time: float = 0.0
        self._trailing_timer: Optional[threading.Timer] = None
        self._pending_args: Optional[tuple] = None
        self._pending_kwargs: Optional[dict] = None
        self._lock = threading.Lock()

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        now = time.monotonic()

        with self._lock:
            elapsed = now - self._last_call_time
            remaining = self._interval_s - elapsed

            if remaining <= 0:
                # Interval has passed — fire immediately (leading edge)
                self._last_call_time = now
                self._pending_args = None
                self._pending_kwargs = None

                # Cancel any pending trailing timer (superseded by this call)
                if self._trailing_timer is not None:
                    self._trailing_timer.cancel()
                    self._trailing_timer = None
            else:
                # Within interval — throttled
                if self._trailing:
                    # Queue for trailing edge
                    self._pending_args = args
                    self._pending_kwargs = kwargs
                    self._schedule_trailing(remaining)
                # Leading-only: just ignore this call
                return

        # Execute outside lock
        self._fn(*args, **kwargs)

    def _schedule_trailing(self, delay_s: float) -> None:
        """Schedule a trailing execution (must be called within lock)."""
        if self._trailing_timer is not None:
            self._trailing_timer.cancel()

        def fire_trailing():
            with self._lock:
                args = self._pending_args
                kwargs = self._pending_kwargs or {}
                self._pending_args = None
                self._pending_kwargs = None
                self._trailing_timer = None
                self._last_call_time = time.monotonic()

            if args is not None:
                self._fn(*args, **kwargs)

        self._trailing_timer = threading.Timer(delay_s, fire_trailing)
        self._trailing_timer.daemon = True
        self._trailing_timer.start()

    def cancel(self) -> None:
        """Cancel any pending trailing execution."""
        with self._lock:
            if self._trailing_timer is not None:
                self._trailing_timer.cancel()
                self._trailing_timer = None
            self._pending_args = None
            self._pending_kwargs = None


def throttle(
    fn: Callable,
    interval_ms: float,
    trailing: bool = False,
) -> ThrottledFunction:
    """
    Create a throttled version of fn that fires at most once per interval.

    Args:
        fn: Function to throttle. Return value is ignored (fire-and-forget).
        interval_ms: Minimum milliseconds between executions.
        trailing: If True, also fires at end of interval with last-called args.
                  Default is leading-only (fires on first call per interval).

    Returns:
        ThrottledFunction with .cancel() method.

    Example:
        >>> calls = []
        >>> t = throttle(calls.append, interval_ms=100)
        >>> t(1)  # fires immediately
        >>> t(2)  # ignored (within 100ms)
        >>> t(3)  # ignored (within 100ms)
        >>> time.sleep(0.15)
        >>> t(4)  # fires (interval passed)
        >>> calls
        [1, 4]
    """
    return ThrottledFunction(fn, interval_ms=interval_ms, trailing=trailing)


__all__ = [
    'throttle',
    'ThrottledFunction',
]
