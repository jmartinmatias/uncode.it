# SPEC: genesis

## Purpose
Factory-of-factories. Takes a domain specification and produces a specialized L6 factory. Decomposes the domain into subsystems, maps subsystems to existing primitives via known primitives list, identifies gaps (subsystems with no matching primitives), and spawns a new factory with domain-specific primitives pre-loaded.

## Composed From (Level 6)
- `factory` + `council` + `evolver` — the spawned factory template

## Composed From (Level 5)
- `agent` — domain decomposition intelligence

## Composed From (Level 4)
- `task-engine` — factory construction DAG

## Interface (pseudocode)
```
genesis(config) -> Genesis

Config:
  knownPrimitives: string[]              (available primitives for mapping)
  factoryTemplate: Partial<FactoryConfig> (template config for spawned factories)
  maxSpawned: number                     (maximum spawnable factories, default 100)

genesis.analyze(domainSpec)              -> DomainAnalysis
genesis.spawn(domainSpec, extraConfig?, existingAnalysis?)  -> Promise<SpawnedFactory>
genesis.spawned()                        -> SpawnedFactory[]
genesis.status()                         -> GenesisStatus
genesis.on(event, handler)               -> unsubscribe
genesis.destroy()                        -> void

DomainAnalysis:
  domain: string
  subsystems: Subsystem[]
  coverage: number        (0-1, fraction of subsystems with mapped primitives)
  gaps: string[]          (subsystems with no matching primitives)

Subsystem:
  name: string
  description: string
  mappedPrimitives: string[]
  gaps: string[]

SpawnedFactory:
  name: string
  domain: string
  factory: Factory
  analysis: DomainAnalysis
  spawnedAt: number

GenesisStatus:
  spawned: number
  totalSubsystems: number
  totalGaps: number

Events:
  'domain:analyzed'
  'factory:spawning', 'factory:spawned', 'factory:failed'
  'primitive:mapped', 'primitive:gap'
```

## Behavior
- analyze() decomposes a domain spec into subsystems by splitting on sentence/line boundaries
- Each subsystem's words are matched against the known primitives set (case-insensitive)
- Subsystems with no matching primitives are recorded as gaps
- Coverage = (subsystems with at least one mapped primitive) / total subsystems
- Domain name is extracted from the first line/sentence of the spec, sanitized to alphanumeric/spaces/hyphens, capped at 50 chars
- analyze() emits primitive:mapped for each match and primitive:gap for each gap
- spawn() calls analyze() (or uses provided existingAnalysis), then creates an L6 factory
- Spawned factory name is auto-generated: "factory-{domain}-{timestamp}"
- Gap primitives are extracted from gap descriptions and used as the factory's initial primitive set
- If no gaps found, factory starts with ["domain-core"] as default primitive
- Factory config merges factoryTemplate with any extraConfig overrides
- spawn() throws if domainSpec is empty
- spawn() throws if maxSpawned limit reached
- If factory creation fails, factory:failed event is emitted and error is re-thrown
- spawned() returns a copy of all spawned factories
- status() aggregates: total spawned, total subsystems across all spawned, total gaps across all spawned
- destroy() clears spawned factories list and event handlers
