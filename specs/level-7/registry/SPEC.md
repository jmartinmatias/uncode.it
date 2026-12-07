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
- publish() validates: name must be non-empty and not contain ":", level must be 0-10 (the levels of the library; until 7 Dec 2026 the limit was 7, from the time level 7 was the top)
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

## Rules proved (29 Nov 2026)
Proved in Lean (`registry_*` in `proofs/lean/Uncode/Level7.lean`) on a model of the catalog: an
entry has a name, a language, a level, what it composes from, its words (name, description, tags,
what it composes from) and whether it is deprecated, in the order it was first published. A search
scores an entry by how many of the query's words are its words. Events, the cache and the copies
are outside the model. The code is tested against these rules.
- **A primitive with an empty name, a ":" in its name or a level past 10 changes nothing;** a valid one is in the catalog afterwards, live, in place of the entry of the same name and language.
- **A search gives only live entries that score,** at most `maxResults`, best first.
- **`resolve` never gives a deprecated entry,** and gives one in the language asked for, when one is asked for.
- **The dependents of a name are exactly the live entries that compose from it,** whatever the order they were published in.
- **A breaking check reaches exactly the dependents,** and nobody when nothing would be removed.
- **`deprecate` is true exactly when an entry of that name was there;** after it every entry of that name is deprecated.

**What a word is (6 Dec 2026).** The words of a name, description, tag or query are its runs of
letters and digits (Unicode ones, with the marks that belong to a letter, such as an accent written
apart), in lower case; every other character cuts. Before, Python and TypeScript cut at white space
and `- _ , . : ;` only, and Go at the space character and those, so "email" was not a word of
"(email, url)" nor "key" of "Key/value store", and the three disagreed on a description holding a
newline or a tab. Not changed: a query word still matches whole words only. Matching a query word
of two or more characters with the start of a longer word ("valid" finding "validator") was asked
for on 6 Dec 2026 and is held back: the Lean definition (`scripts/registry_diff.py` tests it with
the tags w7 and w70) says whole words, and it has to change first.

Choices made (29 Nov 2026): a query word matches whole words only ("id" does not match
"identity"); ties in a search, `list`, `dependents` and `resolve` without a language follow the
order the entries were first published; `checkBreaking` gives one change for each dependent, with
everything that would be removed; `status` counts what the live entries compose from, each name
once per entry. Go has `List` now.

### The code against the definition itself (29 Nov 2026)
`scripts/registry_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/RegistryDiff.lean`),
beside the registry in Python, TypeScript and Go, on series of up to fourteen operations (publish,
with bad names and levels now and then; search, often asked again; resolve, with and without a
language; deprecate, often followed by a search asked before and a resolve of that name; breaking
checks; dependents; list; status). Every answer must agree. In the test suite: 800 cases, all three
agree, and on two more seeds. Twenty-three planted faults (nine in Python, six in TypeScript, eight
in Go) were all caught on 300 cases, seven of them only after the cases were made stricter: a level
of 8, a tag that is part of another (w7 and w70), the same dependency twice, and a search asked
again after a deprecate.

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **All three: a primitive was a dependent only of what was already published,** republishing lost the dependents, and the registry handed out its own entries.
- **All three: a query word matched part of a word.**
- **Python and TypeScript: `deprecate` left the search cache, so an old search gave the deprecated entry.**
- **Python and Go: a ":" name got in (Go: a level past 7 too); `resolve` with a language gave a deprecated entry.**
- **Python: the search cache was never emptied. Go: a query was not cut at 1000 characters, and ties came in random order.**
