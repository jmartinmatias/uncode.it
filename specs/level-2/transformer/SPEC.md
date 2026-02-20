# SPEC: transformer

## Purpose
A composable data transformation pipeline. Takes input, applies a series of typed steps (map, filter, reduce, merge), and produces output. The "ETL primitive."

## Composed From (Level 0-1)
- `pipe` (Level 1) — chain steps
- `map` (Level 1) — transform elements
- `filter` (Level 1) — select elements
- `reduce` (Level 1) — aggregate
- `tap` (Level 1) — observe intermediate state

## Interface (pseudocode)
```
transformer()
  .map(fn)
  .filter(pred)
  .reduce(fn, init)
  .tap(fn)
  .build() → function(input) → output
```

## Behavior
- Builder pattern: chain steps, then .build() to get the final function
- Steps execute in order, each feeding into the next
- .map() transforms each element (collection in → collection out)
- .filter() removes elements (collection in → smaller collection out)
- .reduce() collapses (collection in → single value out)
- .tap() observes without changing (for logging/debugging)
- Built transformer is a plain function, composable in pipe
- Immutable builder: each .map()/.filter() returns a new transformer, doesn't mutate
- Type-safe: the chain tracks input/output types through each step
- Empty transformer: identity function
