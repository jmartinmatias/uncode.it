"""
monitor — Level 3 Primitive
Observe a system, detect anomalies, trigger alerts.

Idiomatic Python patterns:
  - Context manager support: `async with monitor(...) as mon:` for start/stop lifecycle
  - Native async probe function support
  - Pure asyncio-based polling (no threading)
  - Sync fallback for non-async usage via start()/stop()

Events: 'reading', 'alert', 'recovery', 'error'

Composes from L2:
  - emitter (Emitter) for event emission
  - result (Ok/Err) for check() return type
"""

from __future__ import annotations

import importlib.util
import os
import sys
import asyncio
import inspect
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

# ─── Load L2 dependencies ──────────────────────────────────────────────────────

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))


def _load_module(module_name: str, path: str):
    """Load a module from a file path, registering it under module_name."""
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


_result = _load_module(
    'result_l2_mon',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'result', '__init__.py'),
)
Ok = _result.Ok
Err = _result.Err
ok = _result.ok
err = _result.err
is_ok = _result.is_ok
Result = _result.Result

_emitter_mod = _load_module(
    'emitter_l2_mon',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'emitter', '__init__.py'),
)
Emitter = _emitter_mod.Emitter


# ─── Data types ────────────────────────────────────────────────────────────────

@dataclass
class Reading:
    """A single probe reading with timestamp."""
    value: Any
    timestamp: float = field(default_factory=time.time)
    error: Optional[Exception] = None  # set when the probe failed: an unhealthy reading


@dataclass
class Threshold:
    """A named threshold that checks a reading value."""
    check: Callable[[Any], bool]
    severity: str  # e.g. 'warning', 'critical'


# ─── Monitor class ─────────────────────────────────────────────────────────────

class Monitor:
    """
    Observes a system by polling a probe function and detecting anomalies.

    Supports both sync and async probe functions natively.

    Example with context manager:
        async with monitor(probe, interval_ms=1000) as mon:
            mon.on('alert', handler)
            # monitor is polling...
        # monitor is stopped

    Example without context manager:
        mon = monitor(probe, interval_ms=1000)
        mon.start()
        ...
        mon.stop()
    """

    def __init__(
        self,
        probe_fn: Callable[[], Any],
        interval_ms: int = 5000,
        thresholds: Optional[Dict[str, Threshold]] = None,
        window_size: int = 100,
        cooldown_ms: int = 60_000,
        now: Optional[Callable[[], float]] = None,
    ):
        self._probe_fn = probe_fn
        # The clock, in milliseconds (added 29 Nov 2026, as TypeScript has it); readings keep
        # their timestamp in seconds, as before.
        self._now: Callable[[], float] = now or (lambda: time.time() * 1000.0)
        self._failed_last = False
        self._is_async_probe = inspect.iscoroutinefunction(probe_fn)
        self._interval_ms = interval_ms
        self._thresholds: Dict[str, Threshold] = thresholds or {}
        self._window_size = window_size
        self._cooldown_ms = cooldown_ms

        self._emitter = Emitter()
        self._history: List[Reading] = []
        self._running = False

        # asyncio task for polling
        self._poll_task: Optional[asyncio.Task] = None
        # threading fallback for non-async contexts
        import threading
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()

        # Threshold state tracking
        self._active_alerts: Dict[str, bool] = {}
        self._last_alert_time: Dict[str, float] = {}

    # ─── Context manager support ─────────────────────────────────────────────

    async def __aenter__(self) -> 'Monitor':
        """Start monitoring on entry to async with block."""
        self._start_async()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Stop monitoring on exit from async with block."""
        self._stop_async()

    # ─── Internal ───────────────────────────────────────────────────────────

    _SEVERITY_RANKS = {'warning': 1, 'degraded': 1, 'critical': 2}

    def _severity_rank(self, severity: str) -> int:
        """Map severity string to numeric rank for comparison."""
        return self._SEVERITY_RANKS.get(severity, 1)

    async def _call_probe(self) -> Any:
        """Call the probe function, handling both sync and async probes."""
        if self._is_async_probe:
            return await self._probe_fn()
        else:
            return self._probe_fn()

    def _failed(self, e: Exception):
        """A failed probe counts as an unhealthy reading (until 29 Nov 2026 it was not kept and the
        status did not change): kept in the history, the status critical until the next good one."""
        with self._lock:
            self._failed_last = True
            self._remember(Reading(value=None, timestamp=self._now() / 1000.0, error=e))
        self._emitter.emit('error', e)
        return err(e)

    def _remember(self, reading: 'Reading') -> None:
        self._history.append(reading)
        while len(self._history) > max(0, self._window_size):
            self._history.pop(0)

    def _took(self, value: Any):
        t_ms = self._now()
        reading = Reading(value=value, timestamp=t_ms / 1000.0)
        with self._lock:
            self._failed_last = False
            self._remember(reading)
        self._emitter.emit('reading', reading)
        self._evaluate_thresholds(value, reading, t_ms)
        return ok(reading)

    def _perform_check_sync(self):
        """Synchronous implementation of a single probe-and-evaluate cycle."""
        try:
            value = self._probe_fn()
            if inspect.isawaitable(value):
                # Until 29 Nov 2026 the un-awaited coroutine was kept as the reading's value.
                if inspect.iscoroutine(value):
                    value.close()
                raise TypeError('the probe is async: use acheck(), or async with monitor(...)')
        except Exception as e:
            return self._failed(e)
        return self._took(value)

    async def _perform_check_async(self):
        """Async implementation of a single probe-and-evaluate cycle."""
        try:
            value = self._probe_fn()
            if inspect.isawaitable(value):
                value = await value
        except Exception as e:
            return self._failed(e)
        return self._took(value)

    def _evaluate_thresholds(self, value: Any, reading: Reading, now: float) -> None:
        """Check all thresholds and emit alert/recovery events as needed."""
        for name, threshold in self._thresholds.items():
            # A check that raises says nothing about the value: its error is emitted and this
            # threshold stays exactly as it was, with no alert and no recovery. (6 Dec 2026: since
            # 29 Nov it counted as not breached, so a threshold that was breached "recovered" and
            # the status improved, because the check itself had broken.)
            try:
                breached = threshold.check(value) is True
            except Exception as e:
                self._emitter.emit('error', e)
                continue

            was_breached = self._active_alerts.get(name, False)

            if breached and not was_breached:
                # The first alert is never held back, whatever the clock reads.
                last_alert = self._last_alert_time.get(name)
                within_cooldown = last_alert is not None and (now - last_alert) < self._cooldown_ms

                if not within_cooldown:
                    self._active_alerts[name] = True
                    self._last_alert_time[name] = now
                    self._emitter.emit('alert', {
                        'name': name,
                        'severity': threshold.severity,
                        'reading': reading,
                    })
                else:
                    # Still in cooldown — mark active but don't re-emit
                    self._active_alerts[name] = True

            elif not breached and was_breached:
                self._active_alerts[name] = False
                self._emitter.emit('recovery', {
                    'name': name,
                    'severity': threshold.severity,
                    'reading': reading,
                })

    async def _async_poll_loop(self) -> None:
        """Asyncio-based polling loop."""
        await self._perform_check_async()
        while self._running:
            await asyncio.sleep(self._interval_ms / 1000.0)
            if self._running:
                await self._perform_check_async()

    def _start_async(self) -> None:
        """Start polling using asyncio task."""
        if self._running:
            return
        self._running = True
        loop = asyncio.get_event_loop()
        self._poll_task = loop.create_task(self._async_poll_loop())

    def _stop_async(self) -> None:
        """Stop asyncio-based polling."""
        self._running = False
        if self._poll_task is not None:
            self._poll_task.cancel()
            self._poll_task = None

    def _schedule_next(self) -> None:
        """Schedule the next poll if still running (threading fallback)."""
        import threading
        if not self._running:
            return

        def _tick():
            if self._running:
                self._perform_check_sync()
                self._schedule_next()

        self._timer = threading.Timer(self._interval_ms / 1000.0, _tick)
        self._timer.daemon = True
        self._timer.start()

    # ─── Public API ─────────────────────────────────────────────────────────

    def start(self) -> None:
        """Begin polling. Calling start() while already running is a no-op.

        Uses threading.Timer for sync contexts. For async contexts,
        use `async with monitor(...) as mon:` instead.
        """
        if self._running:
            return
        self._running = True
        # Do first poll synchronously (ensures it always happens before returning),
        # then schedule recurring polls via threading.Timer
        self._perform_check_sync()
        self._schedule_next()

    def stop(self) -> None:
        """Stop polling."""
        self._running = False
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        if self._poll_task is not None:
            self._poll_task.cancel()
            self._poll_task = None

    def check(self) -> Result:
        """
        Perform a one-shot probe and threshold evaluation (sync).

        Returns:
            Ok(Reading) on success, Err(exception) on probe failure
        """
        return self._perform_check_sync()

    async def acheck(self) -> Result:
        """
        Perform a one-shot probe and threshold evaluation (async).

        Supports async probe functions natively.

        Returns:
            Ok(Reading) on success, Err(exception) on probe failure
        """
        return await self._perform_check_async()

    def status(self) -> str:
        """
        Return the worst active threshold severity.

        Returns:
            'healthy', 'degraded', or 'critical'
        """
        worst_rank = 2 if self._failed_last else 0
        worst_status = 'critical' if self._failed_last else 'healthy'

        for name, active in self._active_alerts.items():
            if active:
                threshold = self._thresholds.get(name)
                if threshold:
                    rank = self._severity_rank(threshold.severity)
                    if rank > worst_rank:
                        worst_rank = rank
                        worst_status = 'critical' if rank >= 2 else 'degraded'

        return worst_status

    def history(self, n: Optional[int] = None) -> List[Reading]:
        """
        Return the reading history.

        Args:
            n: Return last n readings, or all if None

        Returns:
            List of Reading objects
        """
        with self._lock:
            snapshot = list(self._history)
        if n is None:
            return snapshot
        # 0 or less gives none (until 29 Nov 2026 0 gave all of them, and -1 all but the last).
        return snapshot[-n:] if n > 0 else []

    def on(self, event: str, fn: Callable) -> Callable:
        """
        Subscribe to monitor events.

        Events:
            'reading' — emitted on each successful probe
            'alert'   — emitted when a threshold is first breached
            'recovery' — emitted when a breached threshold passes again
            'error'   — emitted when probe_fn raises

        Args:
            event: Event name
            fn: Handler callable

        Returns:
            Unsubscribe function
        """
        return self._emitter.on(event, fn)


# ─── Factory ───────────────────────────────────────────────────────────────────

def monitor(
    probe_fn: Callable[[], Any],
    interval_ms: int = 5000,
    thresholds: Optional[Dict[str, Threshold]] = None,
    window_size: int = 100,
    cooldown_ms: int = 60_000,
    now: Optional[Callable[[], float]] = None,
) -> Monitor:
    """
    Create a Monitor that polls probe_fn at interval_ms.

    Supports both sync and async probe functions.

    Args:
        probe_fn:     Callable returning a reading value (sync or async)
        interval_ms:  Poll interval in milliseconds (default 5000)
        thresholds:   Dict of name -> Threshold objects
        window_size:  Max history size (default 100)
        cooldown_ms:  Minimum ms between same-name alerts (default 60_000)

    Returns:
        Monitor instance

    Example (sync):
        mon = monitor(lambda: get_cpu(), interval_ms=1000)
        mon.start()
        ...
        mon.stop()

    Example (async context manager):
        async with monitor(async_probe, interval_ms=1000) as mon:
            mon.on('alert', handler)
    """
    return Monitor(
        probe_fn=probe_fn,
        interval_ms=interval_ms,
        thresholds=thresholds or {},
        window_size=window_size,
        cooldown_ms=cooldown_ms,
        now=now,
    )


__all__ = [
    'Monitor',
    'monitor',
    'Threshold',
    'Reading',
    'Ok',
    'Err',
    'ok',
    'err',
    'is_ok',
]
