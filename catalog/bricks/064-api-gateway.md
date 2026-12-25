# 064 · api-gateway

Level 4 (Systems) · family: Systems · introduced 2026-03-03

## What it is

External-facing HTTP service layer. Routes requests, applies auth, rate limits, and forwards to internal handlers. The "front door" organ.

## Interface

```
apiGateway(config) → Gateway

Config:
  port: number           (Go, which listens itself; in Python and TypeScript the host program does. They took it until 25 Dec 2026 and never read it)
  routes: RouteConfig[]
  middleware: MiddlewareConfig[]
  rateLimit: { windowMs, max }
  cors: CorsConfig
  auth: AuthConfig

gateway.start()              → Promise<void>
gateway.stop()               → Promise<void>  (graceful drain)
gateway.route(method, path, handler) → void
gateway.use(middleware)       → void
gateway.status()             → { uptime, requests, errors, activeConnections }
gateway.on(event, fn)        → unsubscribe

Events: 'request', 'response', 'error', 'start', 'stop'
```

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2), [cache](055-cache.md) (level 3), [middleware](056-middleware.md) (level 3), [monitor](057-monitor.md) (level 3), [router](060-router.md) (level 3), [state-machine](061-state-machine.md) (level 3).

## Used by

[web-service](073-web-service.md) (level 5).

## Rules proved

7 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `gateway_stopped_refuses`: A gateway that is not running refuses every request, and nothing changes.
- `gateway_auth_comes_first`: A request with no user never reaches a cached answer or a handler: it is refused, as unauthorized or, when its client's window is full, as limited, and the cache is as it was.
- `gateway_refused_logins_are_limited`: Refused logins are limited too (decided 6 Dec 2026): a request with no user counts in its client's window like any other, so once the window is full the next one is refused as limited before any credential is looked at.
- `gateway_window_holds`: The window: a request, with a user or without, is let through only while fewer than `max` of the same client's were let through in the window, so after it there are at most `max`; a refused one changes nothing.
- `gateway_cache_is_per_identity`: A cached answer goes only to a GET for the same path from the same user: one stored for another user, another path, or another method is never given.
- `gateway_failure_not_cached`: A handler that fails gives a 500 and is not cached: nothing is stored.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/api-gateway` |
| Python | `implementations/python/level-4/api-gateway` |
| Go | `implementations/go/level-4/api-gateway` |
| Rust | `implementations/rust/level-4/src/api_gateway.rs` |
| lunna | `implementations/lunna/level-4/api_gateway.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/api-gateway` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/gateway_diff.py`, 800 cases.

## Faults found

21 rows in `BUGS.md`: 18 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 276 to 283, 462 to 464, 494, 503 to 507, 715, 720, 724, 841.

## Spec

`specs/level-4/api-gateway/SPEC.md`, `specs/level-4/api-gateway/SCENARIOS.md`
