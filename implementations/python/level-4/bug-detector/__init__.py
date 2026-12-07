"""
bug-detector — Level 4 Primitive

Anomaly detection with probes, rules, health states, and alerts.
The "immune system" organ.

Composes from L3: monitor, pipeline, state-machine
Composes from L2: result, validator, emitter
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
from collections import deque
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Deque, Dict, List, Optional,
)

# ─── Module loader ────────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# ─── L3 imports ───────────────────────────────────────────────────────────────

_monitor_mod = _load_module('l4_bd_monitor', os.path.join(_l3, 'monitor', '__init__.py'))
Monitor = _monitor_mod.Monitor

_sm_mod = _load_module('l4_bd_sm', os.path.join(_l3, 'state-machine', '__init__.py'))
state_machine = _sm_mod.state_machine

# ─── L2 imports ───────────────────────────────────────────────────────────────

_result_mod = _load_module('l4_bd_result', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

_emitter_mod = _load_module('l4_bd_emitter', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter


def _is_ok(x):
    return type(x).__name__ == 'Ok'

# ─── Data types ───────────────────────────────────────────────────────────────

@dataclass
class ProbeResult:
    value: Any
    response_ms: float
    error: Optional[Exception] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DetectionRule:
    name: str
    check: Callable[[ProbeResult], bool]  # True = anomaly
    severity: str = 'warn'  # 'info', 'warn', 'critical'
    consecutive: int = 1
    window: Optional[Dict[str, int]] = None  # {'size': N, 'threshold': M}


@dataclass
class Alert:
    rule: str
    severity: str
    reading: ProbeResult
    history: List[ProbeResult]
    timestamp: float
    process: str
    state: str
    message: str


@dataclass
class BugDetectorOptions:
    interval_ms: float = 5000
    cooldown_ms: float = 60_000
    max_history: int = 100
    cb_threshold: int = 10
    cb_reset_ms: float = 300_000
    # Added 29 Nov 2026: the clock in ms (time.time() * 1000 when None), how many clean readings
    # in a row bring the health back to healthy, and the two callbacks the spec lists.
    now: Optional[Callable[[], float]] = None
    # 3 by default (6 Dec 2026: it was 1 here and in Go since 29 Nov, and TypeScript, which had 3,
    # was brought down to 1; the spec says "for N consecutive readings", and one clean reading
    # after a breach is not yet a recovery).
    recovery_readings: int = 3
    on_state_change: Optional[Callable[[str, str], None]] = None
    on_recovery: Optional[Callable[[Any], None]] = None


HealthState = str  # 'healthy', 'degraded', 'critical', 'dead'


# ─── Bug Detector ─────────────────────────────────────────────────────────────

class BugDetector:
    """
    Observe a target, detect anomalies via rules, manage health state.

    Usage:
        detector = bug_detector(
            target={'type': 'function', 'fn': my_probe},
            rules=[DetectionRule(name='slow', check=lambda r: r.response_ms > 1000, severity='warn')],
            alert_fn=lambda alert: print(alert),
        )
        detector.start()
        ...
        detector.stop()
    """

    def __init__(
        self,
        target: Dict[str, Any],
        rules: List[DetectionRule],
        alert_fn: Callable[[Alert], None],
        options: Optional[BugDetectorOptions] = None,
    ):
        opts = options or BugDetectorOptions()
        self._target = target
        self._rules = list(rules)
        self._alert_fn = alert_fn
        self._interval_ms = opts.interval_ms
        self._cooldown_ms = opts.cooldown_ms
        self._max_history = opts.max_history
        self._cb_threshold = opts.cb_threshold
        self._cb_reset_ms = opts.cb_reset_ms
        self._now_ms: Callable[[], float] = opts.now or (lambda: time.time() * 1000)
        self._recovery_readings = opts.recovery_readings
        self._on_state_change = opts.on_state_change
        self._on_recovery = opts.on_recovery
        self._clean = 0  # readings in a row with no warning or critical rule active

        self._emitter = Emitter()
        self._history: Deque[ProbeResult] = deque(maxlen=opts.max_history)
        self._running = False
        self._poll_task: Optional[asyncio.Task] = None
        self._process_name = self._resolve_process_name()

        # Rule state tracking
        self._consecutive_counts: Dict[str, int] = {}  # rule_name -> consecutive anomaly count
        self._window_history: Dict[str, Deque[bool]] = {}  # rule_name -> deque of bools
        self._active_rules: Dict[str, bool] = {}  # rule_name -> currently anomalous
        self._last_alert_time: Dict[str, float] = {}

        # Circuit breaker state
        self._consecutive_failures = 0
        self._cb_open = False
        self._cb_reset_at: Optional[float] = None
        self._cb_trying = False  # the trial's probe is out: it was let through the open circuit and has not landed

        # State machine for health
        self._sm = state_machine(
            initial='healthy',
            states={
                'healthy': {'on': {
                    'WARN': 'degraded',
                    'CRITICAL': 'critical',
                    'DEAD': 'dead',
                }},
                'degraded': {'on': {
                    'CRITICAL': 'critical',
                    'RECOVER': 'healthy',
                    'DEAD': 'dead',
                }},
                'critical': {'on': {
                    'DEGRADE': 'degraded',
                    'RECOVER': 'healthy',
                    'DEAD': 'dead',
                }},
                'dead': {'on': {
                    'REVIVE': 'healthy',
                }},
            },
        )

    def _resolve_process_name(self) -> str:
        t = self._target.get('type', 'unknown')
        if t == 'function':
            fn = self._target.get('fn')
            return getattr(fn, '__name__', 'function')
        elif t == 'http':
            return self._target.get('url', 'http')
        elif t == 'process':
            return f'pid:{self._target.get("pid", "?")}'
        elif t == 'custom':
            return 'custom'
        return t

    # ── Context manager ──────────────────────────────────────────────────────

    async def __aenter__(self) -> 'BugDetector':
        self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()

    # ── Probe execution ──────────────────────────────────────────────────────

    async def _probe(self) -> ProbeResult:
        t = self._target.get('type', 'custom')
        start = time.monotonic()
        try:
            if t == 'function':
                fn = self._target['fn']
                if asyncio.iscoroutinefunction(fn):
                    value = await asyncio.wait_for(fn(), timeout=self._interval_ms * 2 / 1000)
                else:
                    value = fn()
            elif t == 'custom':
                probe_fn = self._target['probe']
                if asyncio.iscoroutinefunction(probe_fn):
                    value = await asyncio.wait_for(probe_fn(), timeout=self._interval_ms * 2 / 1000)
                else:
                    value = probe_fn()
            else:
                value = None

            elapsed = (time.monotonic() - start) * 1000
            result = ProbeResult(value=value, response_ms=elapsed)
            return result

        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return ProbeResult(value=None, response_ms=elapsed, error=e)

    # ── Detection pipeline ───────────────────────────────────────────────────

    _EVENTS = {('healthy', 'degraded'): 'WARN', ('healthy', 'critical'): 'CRITICAL',
               ('degraded', 'critical'): 'CRITICAL', ('degraded', 'healthy'): 'RECOVER',
               ('critical', 'degraded'): 'DEGRADE', ('critical', 'healthy'): 'RECOVER',
               ('dead', 'healthy'): 'REVIVE'}

    def _set_state(self, to: str) -> None:
        old = self._sm.state()
        if old == to:
            return
        self._sm.send('DEAD' if to == 'dead' else self._EVENTS[(old, to)])
        self._emitter.emit('state_change', {'from': old, 'to': to})
        if self._on_state_change:
            self._on_state_change(old, to)

    def _evaluate_rules(self, reading: ProbeResult, t: float) -> None:
        """Every rule on one reading, then the health (the rules proved in Lean, Level4.lean).

        Until 29 Nov 2026 a rule alerted only when it became active, so an anomaly that went on
        never alerted again after the cooldown; an info rule degraded the health; and the alert
        carried the state from before the reading.
        """
        alerts, recoveries = [], []
        unknown = False  # a warning or critical rule could not be checked on this reading
        for rule in list(self._rules):
            # A check that raises says nothing about the reading: its error is emitted and the
            # rule stays exactly as it was, active or not, with its streak, its window and its
            # cooldown. (6 Dec 2026: it counted as "no anomaly", so an active rule recovered and
            # the health improved because the check itself had broken.)
            try:
                is_anomaly = bool(rule.check(reading))
            except Exception as e:
                unknown = unknown or rule.severity in ('critical', 'warn')
                self._emitter.emit('error', e)
                continue
            streak = self._consecutive_counts.get(rule.name, 0) + 1 if is_anomaly else 0
            self._consecutive_counts[rule.name] = streak
            if rule.window is not None:
                win = self._window_history.setdefault(rule.name, deque(maxlen=rule.window['size']))
                win.append(is_anomaly)
                triggered = sum(1 for x in win if x) >= rule.window['threshold']
            elif rule.consecutive > 1:
                triggered = is_anomaly and streak >= rule.consecutive
            else:
                triggered = is_anomaly
            was_active = self._active_rules.get(rule.name, False)
            self._active_rules[rule.name] = triggered
            if triggered:
                last = self._last_alert_time.get(rule.name)
                if last is None or last + self._cooldown_ms <= t:
                    self._last_alert_time[rule.name] = t
                    alerts.append(rule)
            elif was_active:
                recoveries.append(rule)

        active = [r for r in self._rules if self._active_rules.get(r.name, False)]
        critical = any(r.severity == 'critical' for r in active)
        warn = any(r.severity == 'warn' for r in active)
        # A reading on which a warning or critical rule could not be checked is not known to be
        # clean: it does not count towards the recovery, and does not undo the count either.
        self._clean = 0 if critical or warn else self._clean + (0 if unknown else 1)
        self._sm.state()
        if critical:
            self._set_state('critical')
        elif warn:
            self._set_state('degraded')
        elif self._clean >= self._recovery_readings:
            self._set_state('healthy')

        for rule in alerts:
            alert = Alert(rule=rule.name, severity=rule.severity, reading=reading, history=list(self._history),
                          timestamp=t, process=self._process_name, state=self._sm.state(),
                          message=f'Anomaly detected by rule "{rule.name}"')
            self._alert_fn(alert)
            self._emitter.emit('alert', alert)
        for rule in recoveries:
            info = {'rule': rule.name, 'reading': reading, 'severity': rule.severity, 'state': self._sm.state()}
            self._emitter.emit('recovery', info)
            if self._on_recovery:
                self._on_recovery(info)

    async def check(self) -> ProbeResult:
        """One probe, by the same rules as the loop, which calls this: while the circuit is open and
        its reset has not passed nothing is probed (the reading says so and is not kept); after the
        reset one probe decides. Until 29 Nov 2026 a manual check ignored the circuit, and the
        circuit waited by the real clock only.

        That one probe is the trial, and there is one: while it is out, every other check, from
        the loop or made by hand, probes nothing and is told `circuit open`. (7 Dec 2026: any check
        that came while the trial was out probed too, so a dead target got two probes and each
        outcome moved the circuit.) A result that lands on an open circuit and is not the trial's
        (its probe was started before the circuit opened) is kept in the history and changes
        nothing else. (It was handled as on a closed circuit: a failure opened the circuit again
        and moved the wait; a reading raised KeyError or made the health healthy with the circuit
        still open.) Lean: bAsk, bLand, bd_no_second_trial, bd_late_result_changes_nothing.
        """
        t = self._now_ms()
        trial = False
        if self._cb_open:
            if self._cb_trying or t < self._cb_reset_at:
                return ProbeResult(value=None, response_ms=0, error=RuntimeError('circuit open'), timestamp=t / 1000)
            self._cb_trying = trial = True
        try:
            reading = await self._probe()
        finally:
            # also when the check is cancelled with its probe out: the next check may be the trial
            if trial:
                self._cb_trying = False
        self._history.append(reading)
        self._emitter.emit('probe', reading)
        if self._cb_open:
            if not trial:
                return reading
            if reading.error is not None:
                self._cb_reset_at = t + self._cb_reset_ms
                return reading
            self._cb_open = False
            self._consecutive_failures = 0
            self._clean = 0
            self._set_state('healthy')
            self._evaluate_rules(reading, t)
            return reading
        self._consecutive_failures = self._consecutive_failures + 1 if reading.error is not None else 0
        if self._consecutive_failures >= self._cb_threshold:
            self._cb_open = True
            self._cb_reset_at = t + self._cb_reset_ms
            self._emitter.emit('circuit_open', {'failures': self._consecutive_failures})
            self._set_state('dead')
            return reading
        self._evaluate_rules(reading, t)
        return reading

    async def _poll_loop(self) -> None:
        while self._running:
            await self.check()
            await asyncio.sleep(self._interval_ms / 1000)

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        loop = asyncio.get_running_loop()
        self._poll_task = loop.create_task(self._poll_loop())

    def stop(self) -> None:
        self._running = False
        if self._poll_task:
            self._poll_task.cancel()
            self._poll_task = None

    def state(self) -> HealthState:
        return self._sm.state()

    def history(self, n: Optional[int] = None) -> List[ProbeResult]:
        h = list(self._history)
        if n is not None:
            return h[-n:]
        return h

    def add_rule(self, rule: DetectionRule) -> None:
        self._rules.append(rule)

    def remove_rule(self, name: str) -> None:
        self._rules = [r for r in self._rules if r.name != name]
        self._active_rules.pop(name, None)
        self._consecutive_counts.pop(name, None)
        self._window_history.pop(name, None)

    def on(self, event: str, fn: Callable) -> Callable:
        return self._emitter.on(event, fn)


# ─── Factory ──────────────────────────────────────────────────────────────────

def bug_detector(
    target: Dict[str, Any],
    rules: List[DetectionRule],
    alert_fn: Callable[[Alert], None],
    options: Optional[BugDetectorOptions] = None,
) -> BugDetector:
    """Create a bug detector."""
    return BugDetector(target, rules, alert_fn, options)


__all__ = [
    'bug_detector',
    'BugDetector',
    'BugDetectorOptions',
    'DetectionRule',
    'ProbeResult',
    'Alert',
    'HealthState',
]
