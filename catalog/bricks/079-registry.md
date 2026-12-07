# 079 · registry

Level 7 (Ecosystem) · family: Self-building · introduced 2026-03-19

## What it is

Semantic primitive marketplace. Stores all locked primitives with their composition graphs, metadata, and lineage. Supports semantic search (e.g. "validator for financial compliance" finds best-fit L2 variant), tracks which projects depend on which primitives, and detects breaking changes before they propagate.

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

13 theorems in `proofs/lean/Uncode/Level7.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `registry_invalid_changes_nothing`: An invalid primitive changes nothing.
- `registry_find_skips_deprecated`: A search gives no deprecated entry, only entries that match, and at most `max` of them.
- `registry_find_ranked`: A search is ranked: the scores go down.
- `registry_resolve_is_live`: `resolve` gives an entry of that name, in that language when one is asked for, and never a deprecated one.
- `registry_dependents_exact`: The dependents of a name are exactly the live entries that compose from it, whatever order they were published in.
- `registry_breaking_reaches_the_dependents`: A breaking change is reported to each dependent, and only when something is removed.
- `registry_published_is_in`: After a valid publish the primitive is in the catalog, live.
- `registry_deprecate`: `deprecate` is true exactly when an entry of that name was there; after it no entry of that name is found, resolved or a dependent.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-7/registry` |
| Python | `implementations/python/level-7/registry` |
| Go | `implementations/go/level-7/registry` |
| Rust | `implementations/rust/level-7/src/registry.rs` |
| lunna | `implementations/lunna/level-7/registry.lunna` |
| Reasoning pattern | `implementations/reasoning/level-7/registry` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/registry_diff.py`, 800 cases.

## Faults found

16 rows in `BUGS.md`: 8 failed the spec as it stood, 7 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 360 to 372, 422, 436, 529.

## Limits and open points

- Still open: Registry, found on 7 Dec 2026 by its first use outside its tests (`examples/catalog-on-registry/`), not changed, waiting for the owner: `publish` takes levels 0 to 7 only, so the registry cannot hold the 9 bricks of levels 8 to 10 (the limit is a proved rule and the Lean definition must change first); every word of a query counts the same, so "that" and "a" bring in unrelated bricks; a brick's own name weighs no more than a word of a description; there is no field for a number, a day or a family.
- Still open: Registry: a search word does not match the start of a longer word (row 529). The Lean definition tests whole words and must change first.

## Spec

`specs/level-7/registry/SPEC.md`, `specs/level-7/registry/SCENARIOS.md`
