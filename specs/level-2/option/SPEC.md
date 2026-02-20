# SPEC: option

## Purpose
Represent a value that may or may not exist. Replaces null/undefined with an explicit container. The "maybe" type — forces the caller to handle absence.

## Composed From (Level 0-1)
- `nothing` (Level 0) — the absence value
- `if-then` (Level 1) — branch on presence/absence
- `map` (Level 1) — transform inner value if present
- `pipe` (Level 1) — chain operations

## Interface (pseudocode)
```
some(value)  → Option<A>   (wraps a value)
none()       → Option<A>   (represents absence)

option.map(fn)       → Option<B>     (apply fn if present, stay none if absent)
option.flatMap(fn)   → Option<B>     (fn returns Option, avoids nesting)
option.getOrElse(default) → A        (unwrap or use default)
option.match({ some: fn, none: fn }) → B  (pattern match)
option.isSome()      → boolean
option.isNone()      → boolean
option.filter(pred)  → Option<A>     (keep if predicate passes, else none)
option.toResult(err) → Result<A, E>  (convert to result type)
```

## Behavior
- `some(value)` wraps any value including falsy ones (0, "", false are valid some)
- `some(null)` and `some(undefined)` → debatable. Opinionated: these become `none()` automatically
- `none()` is a singleton — all nones are equal
- `map` on none returns none (fn never called)
- `flatMap` on none returns none
- `getOrElse` on some returns the value, on none returns the default
- Composable: option operations chain via pipe
- Immutable — operations return new options, never mutate
