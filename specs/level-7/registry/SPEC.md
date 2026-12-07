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
- A query word matches an entry word when they are equal, or when their first five characters are the same ("approve" matches "approval", "valid" matches "validator"); a word of fewer than five characters matches whole words only ("id" does not match "identity"). Characters are counted in the lowered words, as the words are cut
- A query word weighs N div df (whole division): N is the number of live entries, df the number of live entries it matches. A word that matches nothing weighs nothing. No word is ignored by a list
- The score of an entry is the sum, over the distinct query words that match it, of the word's weight, twice when the word matches a word of the entry's name
- find() gives the live entries with a score above 0, best first, ties in the order first published, limited to maxResults
- find() uses a search cache; the whole cache is invalidated on publish and on deprecate (either changes N and df, so the weight of every word)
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
what it composes from), the words of its name, and whether it is deprecated, in the order it was
first published. Events, the cache and the copies are outside the model. The code is tested against
these rules. The search rules are of 7 Dec 2026; in the model a word is a number and whether two
words match is a relation given from outside, as the ":" of a name is, and the rule of the code
(`rgMatch`: equal, or the same first five characters) is proved on words as lists of characters.
- **A primitive with an empty name, a ":" in its name or a level past 10 changes nothing;** a valid one is in the catalog afterwards, live, in place of the entry of the same name and language.
- **A search gives only live entries that score,** at most `maxResults`, best first (`registry_find_skips_deprecated`, `registry_find_ranked`).
- **Ties follow the order of publishing:** the entries of one score come in the order the catalog has them, and a search cut at `maxResults` gives the first of them (`registry_find_ties_in_publishing_order`).
- **A word that matches no live entry changes no score,** wherever it stands in the query (`registry_unmatched_word_changes_no_score`).
- **The name counts:** of two entries with the same words, the one whose name the query matches scores at least as much (`registry_name_match_scores_at_least`).
- **Equal words match, and the match is symmetric;** a word of fewer than five characters matches only an equal word (`registry_equal_words_match`, `registry_match_symmetric`, `registry_short_word_matches_whole_words`). So, whenever the match is reflexive, a live entry that holds one of the query's words scores (`registry_own_word_scores`).
- **`resolve` never gives a deprecated entry,** and gives one in the language asked for, when one is asked for.
- **The dependents of a name are exactly the live entries that compose from it,** whatever the order they were published in.
- **A breaking check reaches exactly the dependents,** and nobody when nothing would be removed.
- **`deprecate` is true exactly when an entry of that name was there;** after it every entry of that name is deprecated.

**What a word is (6 Dec 2026).** The words of a name, description, tag or query are its runs of
letters and digits (Unicode ones, with the marks that belong to a letter, such as an accent written
apart), in lower case; every other character cuts. Before, Python and TypeScript cut at white space
and `- _ , . : ;` only, and Go at the space character and those, so "email" was not a word of
"(email, url)" nor "key" of "Key/value store", and the three disagreed on a description holding a
newline or a tab. Matching the start of a longer word ("valid" finding "validator") was asked for
that day and held back until the Lean definition changed; it changed on 7 Dec 2026, below.

**The search (7 Dec 2026).** The first use of the registry outside its tests
(`examples/catalog-on-registry`, the 98 bricks of this library) found three faults: "approve" did not
find a brick described with "approval"; every word counted the same, so "log that survives a crash"
brought in bricks on "that" and "a"; and a brick's own name weighed no more than a word of a
description, so "retry" listed fallback before retry. The Lean definition was changed first, then
the code. Choices made, where the spec was silent:
- A query word matches an equal word or one with the same first five characters. Five keeps short
  words whole: "id" does not match "identity", "log" does not match "logic".
- No list of ignored words. A word weighs by how rare it is: the number of live entries divided by
  the number it matches, whole division.
- A query word that matches a word of the entry's name counts twice.
- A word asked twice counts once.
Limits, said plainly: the match is about letters, not meaning, so two words that share five letters
match whatever they mean, and a rare word that is in a description by accident outweighs common
words that are there on purpose. There is no way to ask for all the words. The weights are worked
out again at each search that is not cached, over every live entry.

Choices made (29 Nov 2026): a query word matches whole words only ("id" does not match
"identity"; since 7 Dec 2026 this holds for words of fewer than five characters); ties in a search, `list`, `dependents` and `resolve` without a language follow the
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

Since 7 Dec 2026 a word in these cases is a number whose characters are its decimal digits, so that
the start of a word can be compared: the names 1234561, 1234562 and 1234571 match each other,
1234611 matches none of them, the tag 12345 matches the three and the tag 1234 nothing else, and a
tag can be a name. Python, TypeScript and Go get the digits as text and cut and match them with
their own code; the Rust and lunna models work on the numbers. 800 cases, all five agree, and on two
more seeds. Twenty-eight planted faults (ten in Python, six in TypeScript, six in Go, three in Rust,
three in lunna: four or six characters in place of five, the start of the entry word in place of a
common start, every word weighing 1, the weight rounded up, the name counting once, a word asked
twice counting twice, ties reversed, a cache kept after a publish or a deprecate, the deprecated
entries counted among the live ones) were all caught on 300 cases, the last one only after the cases
were made to search again after each deprecate.

### Fixed (7 Dec 2026, each shown by a test that fails on the old code)
- **All five: "approve" did not find "approval", nor "valid" "validator"** (row 529).
- **All five: every query word counted the same,** so common words brought unrelated entries in.
- **All five: a name weighed no more than a word of a description.**

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **All three: a primitive was a dependent only of what was already published,** republishing lost the dependents, and the registry handed out its own entries.
- **All three: a query word matched part of a word.**
- **Python and TypeScript: `deprecate` left the search cache, so an old search gave the deprecated entry.**
- **Python and Go: a ":" name got in (Go: a level past 7 too); `resolve` with a language gave a deprecated entry.**
- **Python: the search cache was never emptied. Go: a query was not cut at 1000 characters, and ties came in random order.**
