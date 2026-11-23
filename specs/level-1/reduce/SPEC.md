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

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **With a start value, an empty collection gives the start value back.** Without one, an empty collection is refused, one element is returned as it is without calling the reducer, and otherwise the first element is the start.
- **A collection in parts can be reduced part by part**: reduce the first part, then go on from there.
- **Counting, map and filter are each a reduce.**
- **Whether a start value was given is read from the call, not from the value.** An explicit empty value (undefined, None) is a start value.
- **The reducer is called exactly once per element it combines, in order.**
- **The index** is the third argument. In Python it is given only to a reducer that requires it (three required positional parameters), so `operator.add`, `min` and `lambda acc, x: ...` work as they are.
- **Whatever the reducer returns is waited for** in the async variant, one step after the other.
