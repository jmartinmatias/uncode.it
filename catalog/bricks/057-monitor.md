# 057 · monitor

Level 3 (Components) · family: Observation · introduced 2026-03-03

## What it is

Observe a system or value over time, detect anomalies, and trigger alerts. The "watchdog" cell: polls, compares, and acts when thresholds are breached.

## Interface

```
monitor(probeFn, options?) → Monitor

Options:
  intervalMs: number (polling interval)
  thresholds: { [name]: { check: (value) → boolean, severity: 'info' | 'warn' | 'critical' } }
  windowSize: number (optional: rolling window for trend detection)
  cooldownMs: number (optional: suppress duplicate alerts)

monitor.start()           → void
monitor.stop()            → void
monitor.check()           → Promise<Result>  (manual one-shot check)
monitor.status()          → 'healthy' | 'degraded' | 'critical'
monitor.history(n?)       → Reading[]  (last N readings)
monitor.on(event, fn)     → unsubscribe

Events: 'reading', 'alert', 'recovery', 'error'
```

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2).

## Used by

[api-gateway](064-api-gateway.md) (level 4), [bug-detector](066-bug-detector.md) (level 4).

A change here reaches 3 bricks in all. Beyond the ones above, through them: [web-service](073-web-service.md) (level 5).

## Rules proved

9 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `monitor_alert_needs_a_new_breach`: A threshold alerts only on a new breach: the reading breaches it and it was not breached.
- `monitor_recovery_needs_a_breach`: A threshold recovers only when a reading no longer breaches it after it was breached.
- `monitor_cooldown`: The cooldown: two alerts of the same threshold are never closer than the cooldown, even when it recovers and breaches again in between.
- `monitor_failure`: A failed reading: an error, no threshold changes, and the status is critical.
- `monitor_history_window`: The history is the last `w` readings, failures included, in order.
- `monitor_history_bounded`: The history is never longer than the window.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/monitor` |
| Python | `implementations/python/level-3/monitor` |
| Go | `implementations/go/level-3/monitor` |
| Rust | `implementations/rust/level-3/src/monitor.rs` |
| lunna | `implementations/lunna/level-3/monitor.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/monitor` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/monitor_diff.py`, 800 cases.

## Faults found

12 rows in `BUGS.md`: 8 failed the spec as it stood, 4 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 227 to 235, 454, 525, 715.

## Spec

`specs/level-3/monitor/SPEC.md`, `specs/level-3/monitor/SCENARIOS.md`
