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

## Rules proved in Lean and checked in every language (23 Nov 2026)
For iterateUntil:
- **It always ends, within the limit.**
- **The final state is the starting state with the step applied exactly as many times as it reports.**
- **It never steps past a state where the condition holds**: a state that already satisfies it comes back as it is, with no step taken.
- **If it did not finish, it used every step it was allowed**: it was the limit that stopped it.
- **Once it has finished within a limit, a larger limit changes nothing.**
- **A limit of zero or less takes no step.** (Go, where 0 means "not set", uses the default. TypeScript uses the default for a value that is not a number.)
- **iterateUntil alone cannot tell "finished" from "gave up".** The reporting form (iterateUntilReport, iterate_until_report, IterateUntilReport) returns the state, whether the condition holds, and the number of steps. Use it wherever giving up must not be mistaken for success.

mapOver, filterBy and reduceInto follow the rules of map, filter and reduce. The index is handed only to a function that takes it; in Python, only to one that requires it, so the one-argument forms in the scenarios below work as written.
