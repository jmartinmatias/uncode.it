# SPEC: map

## Purpose
Apply a transformation function to each element in a collection. The fundamental "transform all" primitive. Preserves collection structure, changes element values.

## Interface (pseudocode)
```
map(fn) → function(collection) → transformedCollection

Where:
  fn: A → B
  collection: Iterable<A>
  result: Iterable<B> of same structure
```

## Behavior
- Applies fn to each element, returns new collection with results
- Preserves collection length — input has N items, output has N items
- Preserves order — element[i] in output corresponds to element[i] in input
- Does NOT mutate the original collection — always returns new
- Works on arrays, and optionally on iterables/generators
- fn receives (element, index) — index is optional second argument
- If fn throws on any element, map throws — no partial results
- Empty collection → empty collection (same type)
- Async variant: `mapAsync` — runs fn on each element, awaits all, preserves order
- Composable: map(fn) returns a function, pipeable
- Curried: map(fn) returns a function waiting for the collection
