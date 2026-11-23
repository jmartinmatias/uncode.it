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

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **Same number of elements, same order**: what is at position i afterwards is fn of what was there before.
- **Mapping the identity changes nothing; two maps in a row are one map of the two functions chained.**
- **A collection in parts can be mapped part by part.**
- **fn is called exactly once per element, in order.**
- **The index** is the second argument. It is given to a function that takes it. In Python it is given only to a function that requires it (two required positional parameters): an optional second parameter keeps its default, so `map(round)` rounds to whole numbers. In TypeScript every function is handed it, as with the built-in map: `map(parseInt)` is the well-known trap there.
- **Whatever fn returns is waited for** in the async variant, and the order of the results is the order of the input.
