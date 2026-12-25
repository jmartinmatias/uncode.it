# 073 · web-service

Level 5 (Organisms) · family: Programs · introduced 2026-03-03

## What it is

A complete web application, composed of six level 4 bricks.

## Interface

```
webService(config) → WebService

Config:
  name: string
  port: number           (Go, whose gateway listens itself; Python and TypeScript took it until 25 Dec 2026 and listened on nothing)
  routes: RouteConfig[]
  auth: AuthConfig
  pipelines: PipelineConfig[]
  workflows: WorkflowConfig[]
  notifications: NotificationConfig

service.start()     → Promise<void>
service.stop()      → Promise<void>
service.status()    → ServiceStatus
service.health()    → HealthReport  (per-organ health)
```

## Built from

Imports, in the TypeScript code: [api-gateway](064-api-gateway.md) (level 4), [auth-system](065-auth-system.md) (level 4), [data-pipeline](067-data-pipeline.md) (level 4), [event-bus](068-event-bus.md) (level 4), [notification-system](069-notification-system.md) (level 4), [task-engine](070-task-engine.md) (level 4).

## Used by

No other brick imports it.

## Rules proved

6 theorems in `proofs/lean/Uncode/Level5.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `ws_stop_reverse_all`: Stop reaches every started part, last first, whatever fails; then nothing is running.
- `ws_start_in_order_or_undone`: A start that succeeds started every part, in order, once.
- `ws_start_stop_idempotent`: Start while running and stop while stopped change nothing.
- `ws_health`: Health is stopped exactly while the service is not running, and never healthy while a started part is unwell.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-5/web-service` |
| Python | `implementations/python/level-5/web-service` |
| Go | `implementations/go/level-5/web-service` |
| Rust | `implementations/rust/level-5/src/web_service.rs` |
| lunna | `implementations/lunna/level-5/web_service.lunna` |
| Reasoning pattern | `implementations/reasoning/level-5/web-service` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/web_service_diff.py`, 800 cases.

## Faults found

11 rows in `BUGS.md`: 6 failed the spec as it stood, 4 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 328 to 333, 416, 462, 719, 724, 841.

## Spec

`specs/level-5/web-service/SPEC.md`, `specs/level-5/web-service/SCENARIOS.md`
