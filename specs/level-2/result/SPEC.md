# result — Error Handling Without Exceptions

## Purpose
Represent computation outcomes (success or failure) as first-class values, eliminating try/catch and enabling composable error handling.

## Semantics

### Structure
```
result<T, E> = Ok(T) | Err(E)
```

A computation either succeeds with `Ok(value)` or fails with `Err(error)`.

### Core Operations

#### `ok(value) → result<value, never>`
Wrap a success value.
```
ok(42) → Ok(42)
ok(fetchedData) → Ok(fetchedData)
```

#### `err(error) → result<never, error>`
Wrap an error value.
```
err("user not found") → Err("user not found")
err(new Error(...)) → Err(Error(...))
```

#### `isOk(res) → boolean`
Check if result is success.
```
isOk(Ok(42)) → true
isOk(Err("failed")) → false
```

#### `isErr(res) → boolean`
Check if result is error.
```
isErr(Ok(42)) → false
isErr(Err("failed")) → true
```

#### `unwrap(res) → T`
Extract success value or throw/error if Err.
```
unwrap(Ok(42)) → 42
unwrap(Err("failed")) → ERROR: "failed"
```

#### `unwrapOr(res, defaultValue) → T`
Extract success or return default.
```
unwrapOr(Ok(42), 0) → 42
unwrapOr(Err("failed"), 0) → 0
```

#### `unwrapErr(res) → E`
Extract error value, throw if Ok.
```
unwrapErr(Err("failed")) → "failed"
unwrapErr(Ok(42)) → ERROR: "Called unwrapErr on Ok"
```

#### `map(res, fn) → result`
Apply function to success value, pass through error.
```
map(Ok(5), x => x * 2) → Ok(10)
map(Err("failed"), x => x * 2) → Err("failed")
```
**Law:** `map(res, identity) === res`

#### `mapErr(res, fn) → result`
Apply function to error value, pass through success.
```
mapErr(Ok(5), e => `Error: ${e}`) → Ok(5)
mapErr(Err("failed"), e => `Error: ${e}`) → Err("Error: failed")
```

#### `flatMap(res, fn) → result`
Apply function that returns result, flatten result.
```
flatMap(Ok(5), x => Ok(x * 2)) → Ok(10)
flatMap(Ok(5), x => Err("too big")) → Err("too big")
flatMap(Err("failed"), x => Ok(x)) → Err("failed")
```
**Law:** `flatMap(res, ok) === res`

#### `flatMapErr(res, fn) → result`
Apply function to error that returns result, flatten.
```
flatMapErr(Err("not found"), e => Ok(defaultValue)) → Ok(defaultValue)
flatMapErr(Ok(5), e => Ok(0)) → Ok(5)
```

#### `andThen(res, fn) → result`
Alias for flatMap (sequential composition).

#### `orElse(res, fn) → result`
If Err, apply function returning result, else pass through Ok.
```
orElse(Err("not found"), e => fetchFromCache()) → Ok(cached) or Err
orElse(Ok(5), e => Ok(0)) → Ok(5)
```

#### `fold(res, whenErr, whenOk) → T`
Case expression: extract value using handler for each case.
```
fold(Ok(5), e => "error", x => `success: ${x}`) → "success: 5"
fold(Err("failed"), e => `error: ${e}`, x => `success: ${x}`) → "error: failed"
```

#### `tryCatch(fn) → result`
Wrap imperative function that throws, return result.
```
tryCatch(() => JSON.parse(data)) → Ok(parsed) or Err(exception)
```

#### `all(results) → result<array, error>`
Combine multiple results; succeed if all Ok, fail on first Err.
```
all([Ok(1), Ok(2), Ok(3)]) → Ok([1, 2, 3])
all([Ok(1), Err("b"), Ok(3)]) → Err("b")
```

#### `equals(res1, res2, eqFn?) → boolean`
Compare two results for equality.
```
equals(Ok(5), Ok(5)) → true
equals(Ok(5), Ok(6)) → false
equals(Err("a"), Err("a")) → true
equals(Ok(5), Err("a")) → false
```

## Laws

1. **Functor Law (Composition):** `map(map(res, f), g) === map(res, compose(f, g))`
2. **Monad Law (Left Identity):** `flatMap(ok(x), f) === f(x)`
3. **Monad Law (Right Identity):** `flatMap(res, ok) === res`
4. **Monad Law (Associativity):** `flatMap(flatMap(res, f), g) === flatMap(res, x => flatMap(f(x), g))`
5. **Error Propagation:** `map(Err(e), f) === Err(e)`
6. **Short-circuit:** Errors short-circuit chains (don't call subsequent functions)

## Holdout Scenarios

1. **Ok with various types** — primitives, objects, functions, null
2. **Err with various types** — strings, Error objects, custom error types
3. **map chains** — multiple successful transforms
4. **flatMap chains** — sequential error-aware operations
5. **mapErr chains** — error transformation pipeline
6. **orElse recovery** — fallback on error
7. **all with empty array** — combine zero results
8. **all with mixed success/error** — short-circuit on first error
9. **fold with side effects** — both handlers can have external effects
10. **Monad laws** — mathematical associativity proofs
11. **Type signature preservation** — error type preserved through chain
12. **Immutability** — operations don't mutate input
13. **Composability** — results compose with option, list, validator

## Implementation Notes

**TypeScript:** Discriminated union `{ kind: 'ok' | 'err', value?: T, error?: E }`
**Python:** Dataclass + @match for pattern matching
**Rust:** Mirror stdlib `Result<T, E>`
**Go:** Use interface{} with type assertion, or custom struct

## Composition

result composes with:
- **option** — `Result<Option<T>, E>` for "maybe with error"
- **list** — `List<Result<T, E>>` for collections with per-item errors
- **validator** — validators return Result for validation errors
- **fetcher** — HTTP results are `Result<response, httpError>`
- **transformer** — transformers can fail, return Result

## Example: Real-world use

```
// API call with error handling, no try/catch
const getUser = pipe(
  fetcher(`/api/users/${id}`),         // result<response, error>
  flatMap(validateUserSchema),         // result<user, validationError>
  mapErr(e => ({ code: 'USER_ERROR', details: e })),
  fold(
    err => logError(err),
    user => user
  )
)
```

## Laws proved in Lean and checked in every language (24 Nov 2026)
`proofs/lean/Uncode/Level2.lean`, section result: 22 theorems. Nothing in the model can throw, so "short-circuit" is a plain equation: on an error the answer does not depend on the function at all.
- **A result is a success or a failure, never both and never neither.**
- **map:** with identity it changes nothing; two maps are one map with both steps; an error passes through untouched and the function is not called.
- **flatMap:** the three monad laws (left identity, right identity, associativity); the first error ends a chain; map is flatMap that always succeeds.
- **mapErr and orElse mirror them on the error side:** identity, composition, right identity, associativity; a success passes through untouched. map and mapErr do not get in each other's way.
- **fold calls exactly the handler for the case it is in, and loses nothing:** fold(res, err, ok) is res.
- **unwrapOr** gives the value of a success and the default for an error.
- **all:** no results give a success with no values; all successes give every value in order; otherwise the first error, whatever comes after it; and it succeeds only if every result was a success.

Outside the model, and fixed by each implementation:
- **A result always equals itself**, also when it holds a value that is not equal to itself (NaN). Errors can be given their own comparison, like values.
- **unwrap does not lose the error.** An error that is already an exception is thrown as it is, type and trace unchanged. Any other error is carried inside what is thrown (TypeScript: `cause`; Python: `.error`; Go: `errors.Is` sees through the panic value).
- **tryCatch lets nothing escape**: in Go a panic is caught too.
- **A value that is not a result is refused** (Python: TypeError), not quietly treated as a failure.
- tryCatch on a function that returns a promise gives a success holding the promise: the work has not finished, and a later failure is not caught. Use tryCatchAsync.

### The scenarios use other names
SCENARIOS.md was written for a method style that no implementation has. Read it as: isError = isErr, mapError = mapErr, getOrElse = unwrapOr, getOrThrow = unwrap, match = fold, fromTryCatch = tryCatch. S12 (toOption) belongs with the option brick and is not built yet.

Rust: the standard library's Result is this brick. The Rust module gives the spec's names as thin functions over it and tests the proved laws against what the standard library does.

### Yes and no (Python, 25 Nov 2026)
In Python an `Ok` is truthy whatever it holds (`Ok(0)`, `Ok(None)`) and an `Err` is falsy, so `if result:` asks "did it work?". Before, both were truthy like any object, and `if machine.send(event):` read a refusal as a success. TypeScript and Go cannot do this: there a result is tested with `isOk` or its `IsOk` field.
