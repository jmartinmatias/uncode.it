# Level 7: The Ecosystem

## Purpose

Level 7 is the **ecosystem layer** — the jump from a single self-building factory to a network of cooperating factories. Where L6 is the ouroboros (one factory building itself), L7 is horizontal composition: multiple factories coordinating, sharing primitives, and spawning new factories on demand.

## Primitives

### 1. `federation` — Multi-Factory Coordinator

Manages a pool of L6 factories, each potentially specialized by domain, language, or workload. Routes build requests to the best-fit factory, cascades primitive updates across all members, and tracks cross-factory dependencies.

**Interface:**
```
federation(config) → Federation

Federation.addFactory(name, factory, capabilities)  → void
Federation.removeFactory(name)                      → boolean
Federation.route(request)                           → BuildResult
Federation.broadcast(update)                        → BroadcastResult[]
Federation.status()                                 → FederationStatus
Federation.on(event, handler)                       → unsubscribe
```

**Composed From:**
- L6: `factory` (multiple instances — the pool)
- L5: `agent` (routing intelligence — selects best factory for each request)
- L4: `event-bus` (cross-factory events and heartbeats)
- L4: `task-engine` (coordinated build DAGs spanning factories)

**Events:**
- `factory:added`, `factory:removed`
- `request:routed`, `request:completed`, `request:failed`
- `broadcast:sent`, `broadcast:applied`

---

### 2. `registry` — Semantic Primitive Marketplace

Stores all locked primitives with their composition graphs, metadata, and lineage. Supports semantic search ("validator for financial compliance" → best-fit L2 variant), tracks which projects depend on which primitives, and detects breaking changes before they propagate.

**Interface:**
```
registry(config) → Registry

Registry.publish(primitive)                         → RegistryEntry
Registry.find(query)                                → RegistryEntry[]
Registry.resolve(name, constraints)                 → RegistryEntry | null
Registry.dependents(name)                           → string[]
Registry.checkBreaking(name, newVersion)             → BreakingChange[]
Registry.on(event, handler)                         → unsubscribe
```

**Composed From:**
- L5: `web-service` (registry API surface)
- L4: `data-pipeline` (indexing and ingestion)
- L3: `store` (primitive catalog with metadata)
- L3: `cache` (search result caching)
- L2: `matcher` (semantic matching and scoring)

**Events:**
- `primitive:published`, `primitive:deprecated`
- `search:hit`, `search:miss`
- `breaking:detected`

---

### 3. `genesis` — Factory-of-Factories

Takes a domain specification and produces a specialized L6 factory. Decomposes the domain into subsystems, maps subsystems to existing primitives via the registry, identifies gaps, and spawns a new factory with tuned council weights and domain-specific primitives pre-loaded.

**Interface:**
```
genesis(config) → Genesis

Genesis.analyze(domainSpec)                         → DomainAnalysis
Genesis.spawn(domainSpec)                           → Factory
Genesis.status()                                    → GenesisStatus
Genesis.on(event, handler)                          → unsubscribe
```

**Composed From:**
- L6: `factory` + `council` + `evolver` (the spawned factory template)
- L5: `agent` (domain decomposition intelligence)
- L4: `task-engine` (factory construction DAG)

**Events:**
- `domain:analyzed`
- `factory:spawning`, `factory:spawned`, `factory:failed`
- `primitive:mapped`, `primitive:gap`

## Composition Rule

L7 composes L6 the same way L6 composes L5: by orchestrating multiple instances. The key difference is horizontal — L6 is vertical (building levels 0→5), L7 is horizontal (coordinating across factory instances, primitive registries, and domain-spawned factories).
