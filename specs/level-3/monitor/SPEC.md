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
