# SPEC: reduce

## Purpose
Accumulate a collection into a single value. The fundamental "aggregate" primitive. Collapses N elements into 1 result through successive application of a reducer function.

## Interface (pseudocode)
```
reduce(reducer, initialValue?) → function(collection) → result

Where:
  reducer: (accumulator: B, element: A, index: number) → B
  initialValue: B (optional)
  collection: Iterable<A>
  result: B
```

## Behavior
- Iterates through collection, calling reducer(acc, element, index) for each
- First call: acc = initialValue (if provided) or first element (if not)
- If no initialValue and collection is empty: throws TypeError
- If no initialValue and collection has 1 element: returns that element without calling reducer
- Returns final accumulator value
- Does NOT mutate the original collection
- Does NOT mutate the accumulator (that's the reducer's responsibility)
- Async variant: `reduceAsync` — awaits reducer for each step, sequential
- Composable: reduce(reducer, init) returns a function, pipeable
- Curried: returns a function waiting for the collection
