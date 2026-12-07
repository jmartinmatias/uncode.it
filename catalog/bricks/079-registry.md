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

25 theorems in `proofs/lean/Uncode/Level7.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `registry_invalid_changes_nothing`: An invalid primitive changes nothing.
- `registry_find_skips_deprecated`: A search gives no deprecated entry, only entries that score, and at most `max` of them.
- `registry_find_ranked`: A search is ranked: the scores go down.
- `registry_find_ties_in_publishing_order`: Ties follow the order of publishing: the entries of one score come in the order the catalog has them, and a search cut at `max` gives the first of them.
- `registry_unmatched_word_changes_no_score`: A word that hits no live entry changes no score, wherever it stands in the query.
- `registry_own_word_scores`: Equal words match, so a query word finds the entries that hold it: when the match is reflexive, a live entry of the catalog that holds one of the query's words scores.
- `registry_name_match_scores_at_least`: The name counts: of two entries with the same words, the one whose name is matched by every query word that matches the other's name scores at least as much.
- `registry_equal_words_match`: Equal words match.
- `registry_match_symmetric`: The match is symmetric: which word is the query's and which the entry's does not matter.
- `registry_short_word_matches_whole_words`: A short word matches whole words only: with fewer than five characters, only an equal word.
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

18 rows in `BUGS.md`: 8 failed the spec as it stood, 8 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 360 to 372, 422, 436, 529, 662, 670.

## Limits and open points

- Still open: Registry, found on 7 Dec 2026 by its first use outside its tests (`examples/catalog-on-registry/`) and not changed: since row 670 a rare word wins even by accident ("crash" finds "without crashing"); the cut of a query at 1000 characters counts code points in Python, UTF-16 units in TypeScript and bytes in Go; there is no field for a number, a day or a family; one entry per name and language; nothing is kept between runs; dependents are given one step at a time.

## Spec

`specs/level-7/registry/SPEC.md`, `specs/level-7/registry/SCENARIOS.md`
