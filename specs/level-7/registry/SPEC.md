# SPEC: registry

## Purpose
Semantic primitive marketplace. Stores all locked primitives with their composition graphs, metadata, and lineage. Supports semantic search (e.g. "validator for financial compliance" finds best-fit L2 variant), tracks which projects depend on which primitives, and detects breaking changes before they propagate.

## Composed From (Level 5)
- `web-service` — registry API surface

## Composed From (Level 4)
- `data-pipeline` — indexing and ingestion

## Composed From (Level 3)
- `store` — primitive catalog with metadata
- `cache` — search result caching

## Composed From (Level 2)
- `matcher` — semantic matching and scoring

## Interface (pseudocode)
```
registry(config) -> Registry

Config:
  maxResults: number      (maximum search results, default 10)

PrimitiveMetadata:
  name: string
  level: number
  lang: string
  version: number
  composesFrom: string[]
  tags: string[]
  description: string
  code?: string
  score?: number
  lockedAt?: number

RegistryEntry:
  primitive: PrimitiveMetadata
  dependents: string[]
  deprecated: boolean

registry.publish(primitive)                    -> RegistryEntry
registry.find(query)                           -> RegistryEntry[]
registry.resolve(name, lang?)                  -> RegistryEntry | null
registry.dependents(name)                      -> string[]
registry.checkBreaking(name, newComposesFrom)  -> BreakingChange[]
registry.deprecate(name)                       -> boolean
registry.status()                              -> RegistryStatus
registry.list()                                -> RegistryEntry[]
registry.on(event, handler)                    -> unsubscribe

BreakingChange:
  primitive: string
  dependent: string
  reason: string

RegistryStatus:
  totalPrimitives: number
  totalDependencies: number
  deprecated: number

Events:
  'primitive:published', 'primitive:deprecated'
  'search:hit', 'search:miss'
  'breaking:detected'
```

## Behavior
- publish() validates: name must be non-empty and not contain ":", level must be 0-7
- publish() stores the primitive and updates the dependency graph: for each composesFrom, adds this primitive as a dependent of that dependency
- publish() sets lockedAt timestamp
- find() tokenizes the query and matches tokens against name, description, tags, and composesFrom
- find() results are ranked by number of matching tokens, limited to maxResults
- find() uses a search cache; cache is invalidated on publish
- find() emits search:hit when results found, search:miss when no matches
- find() skips deprecated entries
- resolve() looks up a primitive by exact name, optionally filtered by lang; returns null if not found or deprecated
- dependents() returns all primitives that compose from the named primitive
- checkBreaking() compares new composesFrom against existing; if dependencies were removed, reports BreakingChange for each affected dependent
- deprecate() marks all entries with that name as deprecated; returns true if any found
- list() returns all non-deprecated entries
- status() returns counts: totalPrimitives, totalDependencies, deprecated
- Query length capped at 1000 characters
- Search cache evicted when size exceeds 1000 entries
- Published entries are defensive copies (mutations to returned entries do not affect the catalog)
