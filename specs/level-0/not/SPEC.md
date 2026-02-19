# SPEC: not

## Purpose
Logical negation. Inverts a boolean value. Also: wraps a predicate to invert its result.

## Interface (pseudocode)
```
not(value) → boolean            // direct negation
notFn(predicate) → predicate    // predicate inverter: notFn(isEven) = isOdd
```

## Behavior
- not(true) → false
- not(false) → true
- notFn(pred) returns a new function that returns the opposite of pred
- notFn(pred)(x) ≡ not(pred(x))
- notFn preserves the input signature of the original predicate
- notFn(notFn(pred)) ≡ pred (double negation elimination)

## Why It Exists
- Building block for all conditional logic
- filterBy(notFn(isEmpty)) — invert any predicate
- Boolean algebra foundation: NOT + AND + OR = complete logic
