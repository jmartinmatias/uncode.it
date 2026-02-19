# SPEC: partial

## Purpose
Partial application. Fix some arguments of a function, return a new function that takes the rest. The mechanism that makes all curried APIs possible.

## Interface (pseudocode)
```
partial(fn, ...fixedArgs) → function(...remainingArgs) → result
curry(fn) → auto-curried version of fn
```

## Behavior
- partial(add, 5) returns a function that takes one more arg: partial(add, 5)(3) = 8
- partial(fn, a, b) fixes first two args: partial(fn, a, b)(c) = fn(a, b, c)
- partial with all args = immediate call: partial(add, 5, 3) = 8
- partial with no extra args = fn unchanged
- curry(fn) returns a function that auto-curries: curry(add)(5)(3) = 8
- curry(fn)(a, b) also works (not strictly one-at-a-time)
- Must preserve original function's behavior exactly
- Curried functions compose naturally: compose(curry(add)(1), curry(multiply)(2))

## Why It Exists
- Transforms any multi-arg function into a pipeline-friendly single-arg function
- partial(equals, 5) → isEqualToFive (predicate factory)
- partial(compare, "asc") → ascendingComparator
- Every curried API in functional programming depends on this
