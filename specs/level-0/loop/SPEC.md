# SPEC: loop

## Purpose
Composable iteration primitives. Functional wrappers for transform, filter, accumulate, and iterate-until patterns.

## Interface (pseudocode)
```
mapOver(fn)       → function(items) → transformed items
filterBy(pred)    → function(items) → filtered items
reduceInto(reducer, initial) → function(items) → accumulated value
iterateUntil(step, done, maxIter?) → function(initial) → final state

Where:
  fn:       (item, index) → new_item
  pred:     (item, index) → boolean
  reducer:  (accumulator, item, index) → new_accumulator
  step:     state → new_state
  done:     state → boolean
  maxIter:  integer (safety limit, default 10000)
```

## Behavior
- All return functions (curried for pipe compatibility)
- mapOver: apply fn to each element, return new collection
- filterBy: keep elements where predicate is true
- reduceInto: fold collection into single value using reducer
- iterateUntil: repeatedly apply `step` until `done` returns true or maxIter reached
- iterateUntil safety: must stop at maxIter to prevent infinite loops
- Must not mutate input collections (return new ones)
- Must handle empty collections gracefully
- Async variants: mapOverAsync, filterByAsync, reduceIntoAsync
