# SPEC: monitor

## Purpose
Observe a system or value over time, detect anomalies, and trigger alerts. The "watchdog" cell — polls, compares, and acts when thresholds are breached.

## Composed From (Level 2)
- `stream` — continuous observation
- `validator` — threshold checking
- `emitter` — alert notifications
- `circuit-breaker` — avoid alert storms

## Interface (pseudocode)
```
monitor(probeFn, options?) → Monitor

Options:
  intervalMs: number (polling interval)
  thresholds: { [name]: { check: (value) → boolean, severity: 'info' | 'warn' | 'critical' } }
  windowSize: number (optional — rolling window for trend detection)
  cooldownMs: number (optional — suppress duplicate alerts)

monitor.start()           → void
monitor.stop()            → void
monitor.check()           → Promise<Result>  (manual one-shot check)
monitor.status()          → 'healthy' | 'degraded' | 'critical'
monitor.history(n?)       → Reading[]  (last N readings)
monitor.on(event, fn)     → unsubscribe

Events: 'reading', 'alert', 'recovery', 'error'
```

## Behavior
- Polls probeFn at intervalMs, stores reading
- Checks each reading against thresholds
- Breached threshold → emits 'alert' with severity and reading
- Recovery → emits 'recovery' when previously breached threshold passes
- Cooldown: same alert not re-emitted within cooldownMs
- Window: keeps last N readings for trend detection (averaging, rate of change)
- status() reflects worst active threshold breach
- If probeFn throws: emits 'error', counts as unhealthy reading
- history returns recent readings for external analysis
- Composable: monitor can observe any async function

## Rules proved (29 Nov 2026)
Proved in Lean (`monitor_*` in `proofs/lean/Uncode/Level3.lean`) on a model: each reading is taken
at a time and is a value or a failure; each threshold has a check and is critical or not. Timers
(`start`, `stop`) are outside the model. The code is tested against these rules.
- **A threshold alerts only on a new breach,** and **recovers only after it was breached.**
- **Two alerts of the same threshold are never closer than the cooldown,** even when it recovers
  and breaches again in between (the last alert is not forgotten on recovery).
- **A failed reading emits an error, changes no threshold, and makes the status critical** until the next good reading.
- **The history is the last `windowSize` readings, failures included, in order,** and never longer.
- The status is critical with a failure or a critical threshold breached, degraded with any other
  breached, healthy otherwise (the definition the rules use).

### The code against the definition itself (29 Nov 2026)
`scripts/monitor_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/MonitorDiff.lean`), beside the monitor in Python, TypeScript and Go, driving each
with its own clock and `check()`: up to three thresholds, twelve readings, failures among them, and
cooldowns from 0 to 200 ms. The events in order, the status and the history must agree. In the test
suite: 800 cases, all three agree. Five faults planted in the Python monitor were caught: alerting
again while breached (246 of 800 cases disagreed), the cooldown forgotten on recovery (75), a
failure leaving the status as it was (73), a window one too long (517), an alert held back at
exactly the cooldown (6).

### Fixed (29 Nov 2026, reproduced before the fix)
- **TypeScript: the first alert was held back** when the clock read less than the cooldown.
- **Go: the cooldown did not hold across a flap,** and Go re-alerted while a breach lasted.
- **Python and TypeScript: a failed probe did not count** as an unhealthy reading.
- **Go: a panic in a probe or a check ended the program.**
- **Python and TypeScript: `history(0)` gave every reading.**
- **Python: the sync `check()` of an async probe kept an un-awaited coroutine.**

### Choices made where this spec was silent (29 Nov 2026)
- **A failure sends only the `error` event,** not a reading event; it is kept in the history with its error.
- **Events of one reading come in threshold order:** the reading, then each threshold's alert or recovery.
- **A check that throws changes nothing for its threshold, and its error is emitted.** The threshold
  stays as it was, breached or not: no alert, no recovery, and the status does not move. The
  thresholds after it are still checked. (Changed 6 Dec 2026. The choice of 29 Nov was "counts as not
  breached", so when the check of a threshold that was already breached began to throw, the monitor
  sent `recovery` and the status improved: it reported a recovery because its own check had broken.)
- **`start()` takes the first reading at once.**
- **A threshold breached again within the cooldown is breached (it counts for the status) but sends no alert;** its recovery is still sent.
- Added 29 Nov 2026, not counted as faults: a clock option in Python (`now`, in ms) and Go (`Now`), as TypeScript had; TypeScript's severity type now also takes the spec's `'info'` and `'warn'`.
- Go keeps its defaults (`Cooldown` 0, `Interval` 1 s, and `History(n)` with n ≤ 0 giving all); Python and TypeScript default to a 60 s cooldown and a 5 s interval.

- **A polled reading that comes back after `stop()` is not kept** (29 Nov 2026, SCENARIOS S10). TypeScript and Go kept it; Python takes the first reading inside `start`.
- **Not settled: SCENARIOS S3** subscribes to alerts while a threshold is already breached, raises the value further, and expects an alert. Every language sends one alert per breach (the rule above), so none is sent there; the scenario and the rule disagree, and the rule is what the code follows.
