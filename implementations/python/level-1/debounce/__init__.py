"""
Debounce primitive.

Delay execution until input settles. If called again before the delay expires,
reset the timer. Only the last call within a burst fires. The "wait for calm" primitive.
"""

from typing import TypeVar, Callable, Any, Optional, Tuple
import threading

A = TypeVar('A')


class DebouncedFunction:
    """
    A debounced wrapper around a function.

    Delays invocation until the delay has passed without another call.
    Only the last set of arguments within a burst is used.

    Methods:
        __call__(*args): Queue a debounced call.
        cancel(): Cancel any pending execution.
        flush(): Execute immediately if pending, cancel timer.
    """

    def __init__(
        self,
        fn: Callable,
        delay_ms: float,
        leading: bool = False,
    ) -> None:
        self._fn = fn
        self._delay_s = delay_ms / 1000.0
        self._leading = leading
        self._timer: Optional[threading.Timer] = None
        self._pending_args: Optional[Tuple] = None
        self._pending_kwargs: Optional[dict] = None
        self._lock = threading.Lock()
        self._leading_fired = False

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        with self._lock:
            self._pending_args = args
            self._pending_kwargs = kwargs

            if self._leading:
                if not self._leading_fired:
                    # Leading edge: fire immediately on first call of a burst
                    self._leading_fired = True
                    self._fn(*args, **kwargs)

                # Always start/extend the reset-only timer in leading mode
                # (extends quiet period, does NOT schedule trailing fire)
                self._start_timer(reset_only=True)
            else:
                self._start_timer()

    def _start_timer(self, reset_only: bool = False) -> None:
        """Cancel existing timer and start a new one."""
        if self._timer is not None:
            self._timer.cancel()

        def fire():
            args = None
            kwargs = {}
            with self._lock:
                if not reset_only and self._pending_args is not None:
                    args = self._pending_args
                    kwargs = self._pending_kwargs or {}
                    self._pending_args = None
                    self._pending_kwargs = None
                self._leading_fired = False
                self._timer = None

            if not reset_only and args is not None:
                self._fn(*args, **kwargs)

        self._timer = threading.Timer(self._delay_s, fire)
        self._timer.daemon = True
        self._timer.start()

    def cancel(self) -> None:
        """Cancel pending execution without calling fn."""
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self._pending_args = None
            self._pending_kwargs = None
            self._leading_fired = False

    def flush(self) -> None:
        """Execute immediately if pending, then cancel the timer."""
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            args = self._pending_args
            kwargs = self._pending_kwargs or {}
            self._pending_args = None
            self._pending_kwargs = None
            self._leading_fired = False

        if args is not None:
            self._fn(*args, **kwargs)


def debounce(
    fn: Callable,
    delay_ms: float,
    leading: bool = False,
) -> DebouncedFunction:
    """
    Create a debounced version of fn that delays invocation until input settles.

    Args:
        fn: Function to debounce. Return value is ignored (fire-and-forget).
        delay_ms: Milliseconds to wait after the last call before executing.
        leading: If True, fire on first call then wait (leading edge).
                 Default is trailing edge (fires after quiet period).

    Returns:
        DebouncedFunction with .cancel() and .flush() methods.

    Example:
        >>> calls = []
        >>> d = debounce(calls.append, delay_ms=50)
        >>> d(1)  # starts timer
        >>> d(2)  # resets timer
        >>> d(3)  # resets timer again
        >>> time.sleep(0.1)  # wait for timer
        >>> calls
        [3]  # Only last call fired

        >>> # Cancel before timer fires
        >>> d2 = debounce(calls.append, delay_ms=100)
        >>> d2("will not fire")
        >>> d2.cancel()
        >>> time.sleep(0.2)
        >>> "will not fire" not in calls
        True
    """
    return DebouncedFunction(fn, delay_ms=delay_ms, leading=leading)


__all__ = [
    'debounce',
    'DebouncedFunction',
]
