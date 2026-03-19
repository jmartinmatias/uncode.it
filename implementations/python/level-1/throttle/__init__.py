"""throttle -- Limit execution frequency.

Guarantees *fn* runs at most once per interval.  Leading-edge fires
immediately on first call; optional trailing-edge fires at end of interval.

Exports:
    throttle(fn, interval_ms, trailing=False)
    ThrottledFunction
"""

from __future__ import annotations

import threading
import time
from typing import Any, Callable, Optional

__all__ = ["throttle", "ThrottledFunction"]


class ThrottledFunction:
    """Rate-limited wrapper around a callable.

    Args:
        fn: Function to throttle (fire-and-forget).
        interval_ms: Minimum milliseconds between executions.
        trailing: Also fire at end of interval with last-called args.
    """

    __slots__ = (
        "_fn",
        "_interval_s",
        "_trailing",
        "_last_call_time",
        "_trailing_timer",
        "_pending_args",
        "_pending_kwargs",
        "_lock",
    )

    def __init__(
        self,
        fn: Callable[..., Any],
        interval_ms: float,
        trailing: bool = False,
    ) -> None:
        self._fn = fn
        self._interval_s = interval_ms / 1000.0
        self._trailing = trailing
        self._last_call_time: float = 0.0
        self._trailing_timer: Optional[threading.Timer] = None
        self._pending_args: Optional[tuple[Any, ...]] = None
        self._pending_kwargs: Optional[dict[str, Any]] = None
        self._lock = threading.Lock()

    # -- public interface ----------------------------------------------------

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        now = time.monotonic()

        with self._lock:
            elapsed = now - self._last_call_time

            if elapsed >= self._interval_s:
                # Interval passed -- fire immediately (leading edge).
                self._last_call_time = now
                self._pending_args = None
                self._pending_kwargs = None
                self._cancel_trailing()
            else:
                # Within interval -- throttled.
                if self._trailing:
                    self._pending_args = args
                    self._pending_kwargs = kwargs
                    self._schedule_trailing(self._interval_s - elapsed)
                return

        self._fn(*args, **kwargs)

    def cancel(self) -> None:
        """Cancel any pending trailing execution."""
        with self._lock:
            self._cancel_trailing()
            self._pending_args = None
            self._pending_kwargs = None

    # -- internals -----------------------------------------------------------

    def _schedule_trailing(self, delay_s: float) -> None:
        """Schedule a trailing-edge fire (caller holds lock)."""
        self._cancel_trailing()

        def _fire() -> None:
            with self._lock:
                args = self._pending_args
                kwargs = self._pending_kwargs or {}
                self._pending_args = None
                self._pending_kwargs = None
                self._trailing_timer = None
                self._last_call_time = time.monotonic()

            if args is not None:
                self._fn(*args, **kwargs)

        timer = threading.Timer(delay_s, _fire)
        timer.daemon = True
        timer.start()
        self._trailing_timer = timer

    def _cancel_trailing(self) -> None:
        """Cancel the active trailing timer (caller holds lock)."""
        if self._trailing_timer is not None:
            self._trailing_timer.cancel()
            self._trailing_timer = None


def throttle(
    fn: Callable[..., Any],
    interval_ms: float,
    trailing: bool = False,
) -> ThrottledFunction:
    """Create a throttled version of *fn*.

    Args:
        fn: Function to throttle (return value is ignored).
        interval_ms: Minimum milliseconds between executions.
        trailing: Also fire at end of interval with last args.

    Returns:
        A ``ThrottledFunction`` with a ``.cancel()`` method.
    """
    return ThrottledFunction(fn, interval_ms=interval_ms, trailing=trailing)
