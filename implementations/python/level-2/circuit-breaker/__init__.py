"""
circuit-breaker — Fault Tolerance

Provides circuit breaker pattern implementation for fault tolerance,
preventing cascading failures by monitoring and controlling access to
potentially failing services.

States: closed -> open -> half-open -> closed

Sliding-window tracking:
    Failures are tracked in a time-based sliding window
    (``failure_timeout`` seconds). Only failures within the window count
    toward the ``failure_threshold``.
"""

from __future__ import annotations

import logging
import time
import weakref
from dataclasses import dataclass
from enum import Enum
from functools import wraps
from typing import Any, Callable, Dict, Optional, Tuple, TypeVar, Union
import inspect

logger = logging.getLogger(__name__)

T = TypeVar('T')
R = TypeVar('R')


class CircuitBreakerState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreakerOptions:
    """Configuration options for circuit breaker.

    Args:
        failure_threshold: Open after this many failures within the sliding
            window.
        success_threshold: Close from half-open after this many consecutive
            successes.
        timeout: Seconds to wait before transitioning from open to half-open.
        failure_timeout: Sliding-window duration (seconds) for tracking
            failures.
        failure_exceptions: Exception types that count as failures.
        on_state_change: Optional callback ``(old, new) -> None``.
        on_failure: Optional callback ``(exc) -> None``.
        on_success: Optional callback ``(result) -> None``.

    A callback that raises changes nothing, neither the breaker nor the answer of the call: its
    error goes to the log.
    """
    failure_threshold: int = 5
    success_threshold: int = 1
    timeout: float = 60.0
    failure_timeout: float = 10.0
    failure_exceptions: Tuple[type, ...] = (Exception,)
    on_state_change: Optional[Callable[[CircuitBreakerState, CircuitBreakerState], None]] = None
    on_failure: Optional[Callable[[Exception], None]] = None
    on_success: Optional[Callable[[Any], None]] = None


class CircuitBreakerError(Exception):
    """Base exception for circuit breaker errors."""


class CircuitBreakerOpenError(CircuitBreakerError):
    """Raised when the circuit breaker prevents execution due to open state."""


class CircuitBreaker:
    """Circuit breaker that wraps functions with fault tolerance.

    Can be used as a decorator::

        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=3))

        @cb
        def unreliable():
            ...

    Or invoked directly::

        cb.call(some_fn, arg1, arg2)
    """

    __slots__ = (
        'options', 'state', 'failure_count', 'success_count',
        'last_failure_time', 'state_change_time', 'failure_times',
        '_epoch', '_trial_in_flight', '_trial_work',
    )

    def __init__(self, options: Optional[CircuitBreakerOptions] = None) -> None:
        self.options = options or CircuitBreakerOptions()
        self.state = CircuitBreakerState.CLOSED

        self.failure_count: int = 0
        self.success_count: int = 0
        self.last_failure_time: float = 0.0
        self.state_change_time: float = time.time()

        self.failure_times: list[float] = []
        # Every change of state starts a new epoch. A call that started in an older epoch has
        # nothing to say about the present one: its result is passed on but not counted.
        self._epoch: int = 0
        # In half-open, one trial at a time. Others are refused as if the breaker were open.
        self._trial_in_flight: bool = False
        # The trial's work while it is waited for (weak: dropped work must be able to go).
        self._trial_work: Optional[weakref.ref] = None

    # ------------------------------------------------------------------
    # Decorator support
    # ------------------------------------------------------------------

    def __call__(self, func: Callable[..., R]) -> Callable[..., R]:
        """Wrap *func* with circuit breaker protection."""
        if inspect.iscoroutinefunction(func):
            @wraps(func)
            async def _async_wrapper(*args: Any, **kwargs: Any) -> R:
                return await self.call_async(func, *args, **kwargs)
            return _async_wrapper  # type: ignore[return-value]

        @wraps(func)
        def _sync_wrapper(*args: Any, **kwargs: Any) -> R:
            return self.call(func, *args, **kwargs)
        return _sync_wrapper  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Synchronous call
    # ------------------------------------------------------------------

    def call(self, func: Callable[..., R], *args: Any, **kwargs: Any) -> R:
        """Call *func* through the breaker.

        If *func* returns something to wait for (a plain function handing back a coroutine),
        the outcome is counted when that work finishes, not when it is handed back. Until
        24 Nov 2026 such work counted as a success at once and its failures were never seen.
        """
        started, is_trial = self._admit()
        try:
            result = func(*args, **kwargs)
        except self.options.failure_exceptions as exc:
            self._settle(started, is_trial, False, exc)
            raise
        except BaseException:  # also KeyboardInterrupt and the like: the trial is over
            self._settle(started, is_trial, None, None)
            raise
        if inspect.isawaitable(result):
            work = self._finish(result, started, is_trial)
            if is_trial:
                self._trial_work = weakref.ref(work)
            return work  # type: ignore[return-value]
        self._settle(started, is_trial, True, result)
        return result

    async def call_async(self, func: Callable[..., R], *args: Any, **kwargs: Any) -> R:
        """Call async *func* through the breaker."""
        started, is_trial = self._admit()
        try:
            awaitable = func(*args, **kwargs)
        except self.options.failure_exceptions as exc:
            self._settle(started, is_trial, False, exc)
            raise
        except BaseException:  # also KeyboardInterrupt and the like: the trial is over
            self._settle(started, is_trial, None, None)
            raise
        return await self._finish(awaitable, started, is_trial)

    async def _finish(self, awaitable: Any, started: int, is_trial: bool) -> Any:
        try:
            result = await awaitable
        except self.options.failure_exceptions as exc:
            self._settle(started, is_trial, False, exc)
            raise
        except BaseException:
            self._settle(started, is_trial, None, None)
            raise
        self._settle(started, is_trial, True, result)
        return result

    def _admit(self) -> Tuple[int, bool]:
        """Let a call in, or refuse it. Returns the epoch it starts in and whether it is a trial."""
        self._check_and_update_state()
        if self.state == CircuitBreakerState.OPEN:
            raise CircuitBreakerOpenError("Circuit breaker is open")
        is_trial = self.state == CircuitBreakerState.HALF_OPEN
        if is_trial:
            if self._trial_in_flight and not self._trial_was_dropped():
                raise CircuitBreakerOpenError("Circuit breaker is half-open and a trial is already running")
            self._trial_in_flight = True
            self._trial_work = None
        return self._epoch, is_trial

    def _trial_was_dropped(self) -> bool:
        """Whether the trial's work was dropped, or cancelled before its first step. Then no line of
        _finish ever ran to end the trial, and the breaker refused every call from then on."""
        if self._trial_work is None:
            return False
        work = self._trial_work()
        return work is None or inspect.getcoroutinestate(work) == inspect.CORO_CLOSED

    def _settle(self, started: int, is_trial: bool, ok: Optional[bool], payload: Any) -> None:
        """Count a finished call. ok is None for an error that is not counted as a failure."""
        if started != self._epoch:
            return
        if is_trial:
            self._trial_in_flight = False
        if ok is True:
            self._on_success(payload)
        elif ok is False:
            self._on_failure(payload)

    def _check_and_update_state(self) -> None:
        """Evaluate whether the state should transition."""
        now = time.time()
        cutoff = now - self.options.failure_timeout

        # Prune stale failures from the sliding window
        self.failure_times = [t for t in self.failure_times if t > cutoff]

        if self.state == CircuitBreakerState.CLOSED:
            if (
                self.options.failure_threshold > 0
                and len(self.failure_times) >= self.options.failure_threshold
            ):
                self._change_state(CircuitBreakerState.OPEN)

        elif self.state == CircuitBreakerState.OPEN:
            if now - self.state_change_time >= self.options.timeout:
                self._change_state(CircuitBreakerState.HALF_OPEN)

    def _on_success(self, result: Any) -> None:
        """Handle a successful execution."""
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.options.success_threshold:
                self._change_state(CircuitBreakerState.CLOSED)
        elif self.state == CircuitBreakerState.CLOSED:
            # A success wipes the count: only failures in a row (and inside the window) count.
            # Until 24 Nov 2026 a success did not, so fail, success, fail opened a breaker
            # whose limit was two failures.
            self.failure_times.clear()

        self._tell(self.options.on_success, result)

    def _on_failure(self, exception: Exception) -> None:
        """Handle a failed execution."""
        now = time.time()
        self.failure_times.append(now)
        self.last_failure_time = now

        if self.state == CircuitBreakerState.HALF_OPEN:
            self._change_state(CircuitBreakerState.OPEN)
        elif self.state == CircuitBreakerState.CLOSED:
            if len(self.failure_times) >= self.options.failure_threshold:
                self._change_state(CircuitBreakerState.OPEN)

        self._tell(self.options.on_failure, exception)

    def _change_state(self, new_state: CircuitBreakerState) -> None:
        old_state = self.state
        self.state = new_state
        self.state_change_time = time.time()
        self._epoch += 1
        self._trial_in_flight = False
        # The counts belong to the new state before anyone hears of the change. They were set
        # after the callback: one that raised left a breaker just closed with its old failures
        # counted, and it opened again without a new one.
        if new_state != CircuitBreakerState.OPEN:
            self.success_count = 0
        if new_state == CircuitBreakerState.CLOSED:
            self.failure_times.clear()
        self._tell(self.options.on_state_change, old_state, new_state)

    @staticmethod
    def _tell(callback: Optional[Callable[..., Any]], *args: Any) -> None:
        if callback is None:
            return
        try:
            callback(*args)
        except Exception as exc:
            logger.warning("Error in circuit breaker callback: %s", exc)

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def get_state(self) -> CircuitBreakerState:
        """Return the current state (after any pending transition)."""
        self._check_and_update_state()
        return self.state

    def get_failure_count(self) -> int:
        """Return the number of failures in the current sliding window."""
        self._check_and_update_state()
        return len(self.failure_times)

    def reset(self) -> None:
        """Manually reset the circuit breaker to closed."""
        self._change_state(CircuitBreakerState.CLOSED)

    def force_open(self) -> None:
        """Manually force the circuit breaker to open."""
        self._change_state(CircuitBreakerState.OPEN)

    def get_stats(self) -> Dict[str, Any]:
        """Return circuit breaker statistics."""
        self._check_and_update_state()
        return {
            "state": self.state.value,
            "failure_count": len(self.failure_times),
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
            "state_change_time": self.state_change_time,
            "time_since_state_change": time.time() - self.state_change_time,
        }


# ------------------------------------------------------------------
# Convenience decorator
# ------------------------------------------------------------------

def circuit_breaker(
    func: Optional[Callable] = None,
    *,
    failure_threshold: int = 5,
    success_threshold: int = 1,
    timeout: float = 60.0,
    failure_timeout: float = 10.0,
    failure_exceptions: Tuple[type, ...] = (Exception,),
    on_state_change: Optional[Callable] = None,
    on_failure: Optional[Callable] = None,
    on_success: Optional[Callable] = None,
) -> Union[Callable, CircuitBreaker]:
    """Create a circuit breaker wrapper for a function.

    Usable as a decorator with or without arguments::

        @circuit_breaker
        def my_fn():
            ...

        @circuit_breaker(failure_threshold=3)
        def my_fn():
            ...

    Or as a direct wrapper::

        wrapped = circuit_breaker(my_fn, failure_threshold=3)
    """
    options = CircuitBreakerOptions(
        failure_threshold=failure_threshold,
        success_threshold=success_threshold,
        timeout=timeout,
        failure_timeout=failure_timeout,
        failure_exceptions=failure_exceptions,
        on_state_change=on_state_change,
        on_failure=on_failure,
        on_success=on_success,
    )
    breaker = CircuitBreaker(options)

    if func is None:
        return breaker
    return breaker(func)


# ------------------------------------------------------------------
# Named registry (opt-in shared instances)
# ------------------------------------------------------------------

_circuit_breakers: Dict[str, CircuitBreaker] = {}


def get_circuit_breaker(
    name: str,
    options: Optional[CircuitBreakerOptions] = None,
) -> CircuitBreaker:
    """Get or create a named circuit breaker instance.

    Args:
        name: Circuit breaker name.
        options: Configuration (used only when creating a new instance).

    Returns:
        The ``CircuitBreaker`` registered under *name*.
    """
    if name not in _circuit_breakers:
        _circuit_breakers[name] = CircuitBreaker(options)
    return _circuit_breakers[name]


def clear_circuit_breakers() -> None:
    """Remove all entries from the global registry (useful for testing)."""
    _circuit_breakers.clear()


# ------------------------------------------------------------------
# Bulkhead pattern
# ------------------------------------------------------------------

class BulkheadCircuitBreaker:
    """Separate circuit breakers per logical resource (bulkhead pattern)."""

    def __init__(self, default_options: Optional[CircuitBreakerOptions] = None) -> None:
        self.default_options = default_options or CircuitBreakerOptions()
        self.breakers: Dict[str, CircuitBreaker] = {}

    def get_breaker(
        self,
        resource: str,
        options: Optional[CircuitBreakerOptions] = None,
    ) -> CircuitBreaker:
        """Return the breaker for *resource*, creating one if necessary."""
        if resource not in self.breakers:
            self.breakers[resource] = CircuitBreaker(options or self.default_options)
        return self.breakers[resource]

    def wrap(
        self,
        resource: str,
        func: Callable,
        options: Optional[CircuitBreakerOptions] = None,
    ) -> Callable:
        """Wrap *func* with the breaker for *resource*."""
        return self.get_breaker(resource, options)(func)

    def get_stats(self) -> Dict[str, Dict[str, Any]]:
        """Return statistics for every tracked resource."""
        return {name: breaker.get_stats() for name, breaker in self.breakers.items()}


__all__ = [
    'CircuitBreaker', 'CircuitBreakerState', 'CircuitBreakerOptions',
    'CircuitBreakerError', 'CircuitBreakerOpenError',
    'circuit_breaker', 'get_circuit_breaker', 'clear_circuit_breakers',
    'BulkheadCircuitBreaker',
]
