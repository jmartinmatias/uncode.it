# SPEC: matcher

## Purpose
Pattern matching on values. Test input against multiple patterns and execute the first matching handler. A more expressive alternative to if-then chains.

## Composed From (Level 0-1)
- `select` (Level 1) — ordered pattern testing
- `guard` (Level 1) — pattern predicates
- `pipe` (Level 1) — chain with other operations

## Interface (pseudocode)
```
matcher()
  .when(predicate, handler)
  .when(predicate, handler)
  .otherwise(handler)
  .build() → function(input) → result
```

## Behavior
- Tests predicates in order, first match wins
- Calls the winning handler with the input, returns its result
- `.otherwise()` is the default case — runs if no predicate matches
- If no match and no otherwise: throws MatchError
- Predicates are functions: input → boolean
- Convenience: .when(value, handler) — matches by equality (not just predicates)
- Convenience: .when(type, handler) — matches by is-type check
- Built matcher is a plain function, composable in pipe
- Immutable builder: each .when() returns a new matcher
- Short-circuits: stops at first match, remaining predicates not evaluated
