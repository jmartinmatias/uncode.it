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
        delay_ms: Quiet-period in milliseconds.
        leading: When True, fires on first call then waits.
    """

    __slots__ = (
        "_fn",
        "_delay_s",
        "_leading",
        "_timer",
        "_pending_args",
        "_pending_kwargs",
        "_lock",
        "_leading_fired",
    )

    def __init__(
        self,
        fn: Callable[..., Any],
        delay_ms: float,
        leading: bool = False,
    ) -> None:
        self._fn = fn
        self._delay_s = delay_ms / 1000.0
        self._leading = leading
        self._timer: Optional[threading.Timer] = None
        self._pending_args: Optional[tuple[Any, ...]] = None
        self._pending_kwargs: Optional[dict[str, Any]] = None
        self._lock = threading.Lock()
        self._leading_fired = False

    # -- public interface ----------------------------------------------------

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        with self._lock:
            self._pending_args = args
            self._pending_kwargs = kwargs

            if self._leading and not self._leading_fired:
                self._leading_fired = True
                self._start_timer(reset_only=True)
                # Release lock before calling fn.
                self._fn(*args, **kwargs)
                return

            self._start_timer(reset_only=self._leading)

    def cancel(self) -> None:
        """Cancel any pending execution without invoking *fn*."""
        with self._lock:
            self._cancel_timer()
            self._pending_args = None
            self._pending_kwargs = None
            self._leading_fired = False

    def flush(self) -> None:
        """Execute immediately if pending, then cancel the timer."""
        with self._lock:
            self._cancel_timer()
            args = self._pending_args
            kwargs = self._pending_kwargs or {}
            self._pending_args = None
            self._pending_kwargs = None
            self._leading_fired = False

        if args is not None:
            self._fn(*args, **kwargs)

    # -- internals -----------------------------------------------------------

    def _start_timer(self, *, reset_only: bool = False) -> None:
        """Cancel existing timer and start a new one (caller holds lock)."""
        self._cancel_timer()

        def _fire() -> None:
            with self._lock:
                if not reset_only and self._pending_args is not None:
                    args = self._pending_args
                    kwargs = self._pending_kwargs or {}
                    self._pending_args = None
                    self._pending_kwargs = None
                else:
                    args = None
                    kwargs = {}
                self._leading_fired = False
                self._timer = None

            if not reset_only and args is not None:
                self._fn(*args, **kwargs)

        timer = threading.Timer(self._delay_s, _fire)
        timer.daemon = True
        timer.start()
        self._timer = timer

    def _cancel_timer(self) -> None:
        """Cancel the active timer if any (caller holds lock)."""
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None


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
