# SPEC: or

## Purpose
Logical disjunction. At least one condition must be true. Also: combines predicates.

## Interface (pseudocode)
```
or(a, b) → boolean                           // direct disjunction
orFn(pred1, pred2) → predicate               // predicate combiner
orAll(...predicates) → predicate              // N-ary: at least one must be true
```

## Behavior
- or(true, anything) → true (short-circuit: if first is true, skip second)
- or(false, true) → true
- or(false, false) → false
- orFn(p1, p2)(x) ≡ or(p1(x), p2(x))
- orAll(p1, p2, ..., pN)(x) → true if ANY predicate returns true for x
- orAll short-circuits: stops at first true
- orAll with zero predicates → returns false (vacuous: no condition satisfied)

## Why It Exists
- Fallback conditions: orFn(isPremium, isAdmin) — either grants access
- Alternative matching in select
- Boolean algebra completeness with AND + NOT
