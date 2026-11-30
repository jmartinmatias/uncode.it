# SPEC: federation

## Purpose
Multi-factory coordinator. Manages a pool of L6 factories, each potentially specialized by domain, language, or workload. Routes build requests to the best-fit factory, cascades updates across all members, and tracks cross-factory health.

## Composed From (Level 6)
- `factory` — multiple instances forming the pool

## Composed From (Level 5)
- `agent` — routing intelligence (selects best factory for each request)

## Composed From (Level 4)
- `event-bus` — cross-factory events and heartbeats
- `task-engine` — coordinated build DAGs spanning factories

## Interface (pseudocode)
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

## Behavior
- addFactory() registers a named factory with its capabilities; throws if name is empty, duplicate, or pool is full
- Factory must declare at least one language in capabilities
- removeFactory() removes by name, returns true if existed
- route() selects the best factory for a request using the configured routing strategy:
  - 'capability': scores by language match (required), level match, domain match, health
  - 'load': additionally penalizes factories with higher build counts
  - 'domain': additionally boosts domain-match score
- If no factory matches a route request, returns BuildResult with ok: false and descriptive error
- A factory is healthy or degraded. (The spec used to name a third state, offline, excluded from routing; no operation ever puts a factory in it, so it was dropped from the spec on 30 Nov 2026. The code still knows the word: `status()` reports an `offline` count, which is always 0, and a factory set to it by hand is not routed to. Neither is promised.)
- Degraded factories receive a health penalty but are still eligible
- route() increments the selected factory's buildCount and lastActive timestamp
- broadcast() sends an update to all factories in parallel; health-check type verifies factory responsiveness
- If a factory fails during broadcast, its health is set to 'degraded'
- status() aggregates pool health: count of healthy and degraded factories and total builds
- factories() returns list of registered factory names
- destroy() clears the pool and all event handlers
- Events emitted at each lifecycle point for observability

## Rules proved (29 Nov 2026)
Proved in Lean (`federation_*` in `proofs/lean/Uncode/Level7.lean`) on a model of the pool: a
factory has a name, its languages, levels and domain, its health and its build count, in the order
it was added. It is eligible for a request when it is not offline and builds the request's language.
Its score is 10, plus 10 for the level, plus 20 for the request's domain (40 under the domain
strategy), minus 5 when degraded, minus its builds under the load strategy. The builds themselves,
the events and the timestamps are outside the model. The code is tested against these rules.
- **A factory with no name, a name already in the pool, no language or a full pool changes nothing;** adding keeps the names different and the pool within its limit.
- **A request goes nowhere exactly when no factory is online and speaks its language:** an eligible factory is never left out, whatever its load.
- **The chosen factory is online, speaks the language and scores best;** ties go to the one added first.
- **Under the load strategy, of two factories alike in all but their builds, the busier one is not chosen.**
- **Outside the load strategy, when an eligible factory has the request's domain, the chosen one has it too.**
- **A route adds one build to the chosen factory and nothing to any other.**
- **After a health check, the factories that failed it are degraded and the others healthy;** any other update changes no health.

Choices made (29 Nov 2026): the load strategy takes one point per build and only orders the
eligible factories (the spec's "no factory matches" means none is eligible); ties, `factories()`
and the broadcast results follow the order the factories were added; the pool keeps its own copy of
the capabilities. Under these weights the domain strategy's extra boost changes no choice, since a
domain match already wins under the capability strategy (the theorem above). The model keeps an offline
state that nothing in the spec's operations reaches; the spec no longer names it (30 Nov 2026).

### The code against the definition itself (29 Nov 2026)
`scripts/federation_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/FederationDiff.lean`),
beside the federation in Python, TypeScript and Go, on series of operations: adding (empty names,
names already there, no language, full pools), removing, routing (now and then twelve times the
same request, so that the builds pass ten, and right after a health check), health checks with
factories that fail, other updates, status and the names. Every answer must agree. In the test
suite: 800 cases, all three agree, and on two more seeds. The old code agreed on 364 cases of 800 in
Python, 752 in TypeScript and 325 in Go. Of 21 planted faults, 19 were caught on 300 cases; the two
missed take away the offline check in Python and TypeScript, which no operation can reach (a test in
Python and in Go sets the state by hand).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **All three: under the load strategy a busy factory was left out, even when it was the only one that could build.**
- **Python and Go: a duplicate name replaced the first factory, a factory with no language got in, and there was no pool limit, no `factories()` (Python) and no `destroy()`.**
- **Go: ties, `Factories` and the broadcast results came in a random order.**
- **TypeScript: the pool kept the caller's capabilities.**
