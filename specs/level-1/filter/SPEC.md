# SPEC: filter

## Purpose
Keep only elements that satisfy a predicate. The fundamental "select subset" primitive. Preserves element values, reduces collection size.

## Interface (pseudocode)
```
filter(predicate) → function(collection) → filteredCollection

Where:
  predicate: A → boolean
  collection: Iterable<A>
  result: Iterable<A> (subset where predicate returned truthy)
```

## Behavior
- Applies predicate to each element, keeps those where predicate returns truthy
- Preserves order of kept elements
- Does NOT mutate the original collection
- Predicate receives (element, index) — index is optional second argument
- Truthy, not strict true — 1, "yes", {}, [] all pass
- If predicate throws on any element, filter throws
- Empty collection → empty collection
- No matches → empty collection
- All match → same collection (new reference)
- Async variant: `filterAsync` — awaits predicate for each element
- Composable: filter(predicate) returns a function, pipeable
- Curried: filter(predicate) returns a function waiting for the collection
