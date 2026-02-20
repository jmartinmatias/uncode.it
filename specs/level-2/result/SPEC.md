# SPEC: result

## Purpose
Represent success or failure explicitly. Replaces try/catch with a value. The "either" type specialized for error handling — forces callers to handle both paths.

## Composed From (Level 0-1)
- `if-then` (Level 1) — branch on ok/error
- `map` (Level 1) — transform success value
- `try-catch` (Level 1) — capture errors into result
- `pipe` (Level 1) — chain operations

## Interface (pseudocode)
```
ok(value)     → Result<A, E>   (success)
error(reason) → Result<A, E>   (failure)

result.map(fn)         → Result<B, E>     (apply fn if ok, pass through if error)
result.mapError(fn)    → Result<A, F>     (apply fn if error, pass through if ok)
result.flatMap(fn)     → Result<B, E>     (fn returns Result, avoids nesting)
result.getOrElse(def)  → A               (unwrap or default)
result.getOrThrow()    → A               (unwrap or throw the error)
result.match({ ok, error }) → B          (pattern match)
result.isOk()          → boolean
result.isError()       → boolean
result.toOption()      → Option<A>       (ok → some, error → none)

fromTryCatch(fn)       → Result<A, E>    (wrap throwable into result)
```

## Behavior
- `ok(value)` wraps any value as success
- `error(reason)` wraps any value as failure
- `map` on error returns the same error (fn never called)
- `flatMap` on error returns the same error
- `mapError` on ok returns the same ok
- `getOrThrow` on error throws the error value
- `fromTryCatch(fn)` calls fn, returns ok(result) or error(caught)
- Composable: result operations chain via pipe
- Immutable — operations return new results
