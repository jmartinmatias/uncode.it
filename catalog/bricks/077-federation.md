# 077 · federation

Level 7 (Ecosystem) · family: Self-building · introduced 2026-03-19

## What it is

Multi-factory coordinator. Manages a pool of L6 factories, each potentially specialized by domain, language, or workload. Routes build requests to the best-fit factory, cascades updates across all members, and tracks cross-factory health.

## Interface

```
federation(config) -> Federation

Config:
  routingStrategy: 'capability' | 'load' | 'domain'  (default 'capability')
  maxFactories: number                                 (pool size limit, default 100)

federation.addFactory(name, factory, capabilities)  -> void
federation.removeFactory(name)                      -> boolean
federation.route(request)                           -> Promise<BuildResult>
federation.broadcast(update)                        -> Promise<BroadcastResult[]>
federation.status()                                 -> FederationStatus
federation.factories()                              -> string[]
federation.on(event, handler)                       -> unsubscribe
federation.destroy()                                -> void

FactoryCapabilities:
  languages: string[]
  levels: number[]
  domain?: string
  maxConcurrency?: number

RouteRequest:
  lang: string
  level: number
  primitive: string
  domain?: string

BroadcastUpdate:
  type: 'primitive-update' | 'config-change' | 'health-check'
  payload: Record<string, unknown>

BroadcastResult:
  factory: string
  applied: boolean
  error?: string

FederationStatus:
  factories: number
  healthy: number
  degraded: number
  offline: number            (always 0; kept by the code, no longer promised)
  totalBuilds: number

Events:
  'factory:added', 'factory:removed'
  'request:routed', 'request:completed', 'request:failed'
  'broadcast:sent', 'broadcast:applied'
```

## Built from

Imports, in the TypeScript code: [factory](076-factory.md) (level 6).

## Used by

No other brick imports it.

## Rules proved

14 theorems in `proofs/lean/Uncode/Level7.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `federation_route_none_iff`: A request goes nowhere exactly when no factory is eligible: none is online and speaks the language.
- `federation_route_best`: The chosen factory is in the pool, online, speaks the language, and no eligible factory scores more.
- `federation_route_ties_to_first`: Ties go to the factory added first: every factory before the chosen one is either not eligible or scores less.
- `federation_load_prefers_fewer`: Under the load strategy, of two factories alike in all but their builds, the busier one is never chosen over the other.
- `federation_domain_match_wins`: Outside the load strategy, when an eligible factory has the request's domain, the chosen one has it too.
- `federation_route_counts`: Routing adds one build to the chosen factory and nothing to any other; a request that goes nowhere changes nothing.
- `federation_add`: An invalid factory (no name, a name already there, no language, a full pool) changes nothing; a valid one is added at the end, healthy and with no builds.
- `federation_add_keeps`: Adding keeps the names different and the pool within its limit.
- `federation_remove`: `removeFactory` is true exactly when the name was there; afterwards it is not, and every other factory is kept as it was.
- `federation_broadcast`: After a health check every factory that failed is degraded and every other is healthy; any other update changes nothing.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-7/federation` |
| Python | `implementations/python/level-7/federation` |
| Go | `implementations/go/level-7/federation` |
| Rust | `implementations/rust/level-7/src/federation.rs` |
| lunna | `implementations/lunna/level-7/federation.lunna` |
| Reasoning pattern | `implementations/reasoning/level-7/federation` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/federation_diff.py`, 800 cases.

## Faults found

14 rows in `BUGS.md`: 5 failed the spec as it stood, 6 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 373 to 382, 423, 437, 496, 833.

## Spec

`specs/level-7/federation/SPEC.md`, `specs/level-7/federation/SCENARIOS.md`
