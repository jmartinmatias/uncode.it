# SPEC: and

## Purpose
Logical conjunction. Both conditions must be true. Also: combines predicates.

## Interface (pseudocode)
```
and(a, b) → boolean                          // direct conjunction
andFn(pred1, pred2) → predicate              // predicate combiner
andAll(...predicates) → predicate             // N-ary: all must be true
```

## Behavior
- and(true, true) → true
- and(true, false) → false
- and(false, anything) → false (short-circuit: if first is false, skip second)
- andFn(p1, p2)(x) ≡ and(p1(x), p2(x))
- andAll(p1, p2, ..., pN)(x) → true only if ALL predicates return true for x
- andAll short-circuits: stops at first false
- andAll with zero predicates → returns true (vacuous truth)

## Why It Exists
- guard conditions: andAll(isNotNull, isPositive, isEven)
- Compound predicates for select/if-then
- Boolean algebra: AND + OR + NOT = complete logic
