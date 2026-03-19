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
  offline: number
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
- Offline factories are excluded from routing (score = -1)
- Degraded factories receive a health penalty but are still eligible
- route() increments the selected factory's buildCount and lastActive timestamp
- broadcast() sends an update to all factories in parallel; health-check type verifies factory responsiveness
- If a factory fails during broadcast, its health is set to 'degraded'
- status() aggregates pool health: count of healthy, degraded, offline factories and total builds
- factories() returns list of registered factory names
- destroy() clears the pool and all event handlers
- Events emitted at each lifecycle point for observability
