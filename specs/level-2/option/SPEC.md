# option — Null-safe Optional Values

## Purpose
Eliminates null pointer exceptions by encoding "nothing" as a first-class value type.

## Semantics

### Structure
```
option<T> = Some(T) | None
```

A value is either `Some` (contains a value) or `None` (represents absence).

### Core Operations

#### `some(value) → option<value>`
Create an option containing a value.
```
some(42) → Some(42)
some(null) → Some(null)  // null is a valid value
some(undefined) → Some(undefined)
```

#### `none() → option`
Create an empty option (no value).
```
none() → None
```

#### `isSome(opt) → boolean`
Check if option contains a value.
```
isSome(Some(42)) → true
isSome(None) → false
```

#### `isNone(opt) → boolean`
Check if option is empty.
```
isNone(Some(42)) → false
isNone(None) → true
```

#### `unwrap(opt) → T`
Extract the value. Throws/errors if None.
```
unwrap(Some(42)) → 42
unwrap(None) → ERROR: "Called unwrap on None"
```

#### `unwrapOr(opt, defaultValue) → T`
Extract value or return default.
```
unwrapOr(Some(42), 0) → 42
unwrapOr(None, 0) → 0
```

#### `map(opt, fn) → option`
Apply function to inner value if present.
```
map(Some(5), x => x * 2) → Some(10)
map(None, x => x * 2) → None
```
**Law:** `map(opt, identity) === opt`

#### `flatMap(opt, fn) → option`
Apply function that returns option, flatten result.
```
flatMap(Some(5), x => Some(x * 2)) → Some(10)
flatMap(Some(5), x => None) → None
flatMap(None, x => Some(x)) → None
```
**Law:** `flatMap(opt, some) === opt`

#### `filter(opt, predicate) → option`
Keep value if predicate is true, else None.
```
filter(Some(5), x => x > 3) → Some(5)
filter(Some(2), x => x > 3) → None
filter(None, x => x > 3) → None
```

#### `fold(opt, whenNone, whenSome) → T`
Extract value using function for each case (case expression).
```
fold(Some(5), () => "empty", x => `value: ${x}`) → "value: 5"
fold(None, () => "empty", x => `value: ${x}`) → "empty"
```

#### `equals(opt1, opt2, eqFn?) → boolean`
Compare two options for equality.
```
equals(Some(5), Some(5)) → true
equals(Some(5), Some(6)) → false
equals(None, None) → true
equals(Some(5), None) → false
```

## Laws

1. **Functor Law (Composition):** `map(map(opt, f), g) === map(opt, compose(f, g))`
2. **Monad Law (Left Identity):** `flatMap(some(x), f) === f(x)`
3. **Monad Law (Right Identity):** `flatMap(opt, some) === opt`
4. **Monad Law (Associativity):** `flatMap(flatMap(opt, f), g) === flatMap(opt, x => flatMap(f(x), g))`
5. **Filter Law:** `filter(opt, always(true)) === opt`

## Holdout Scenarios

1. **Some with various types** — numbers, strings, objects, null, undefined, functions
2. **map chains** — composition of multiple maps
3. **flatMap chains** — bind operations
4. **filter edge cases** — always true, always false, complex predicates
5. **fold with side effects** — handlers with external state
6. **equals with deep nesting** — option<option<T>>
7. **Functor/Monad laws** — mathematical proof scenarios
8. **Type signature preservation** — None remains None, Some type transfers
9. **Immutability** — operations don't mutate input
10. **Chainable operations** — map → flatMap → filter combinations

## Implementation Notes

**TypeScript:** Use discriminated union `{ kind: 'some' | 'none', value?: T }`
**Python:** Use dataclass + @match decorator for pattern matching
**Rust:** Mirror stdlib `Option<T>`
**Go:** Use interface{} with type assertion safety

## Composition

option composes with:
- **result** — `Option<Result<T, E>>` for "maybe value with error"
- **list** — `List<Option<T>>` for collections of optionals
- **validator** — validators return `Option` for basic checks
- **transformer** — transformers preserve Option wrapper

## Example: Real-world use

```
// Parse user from JSON, provide default if missing
const parseUser = pipe(
  fetchJSON(url),           // result<json, error>
  flatMap(data =>
    option.map(
      data.user,
      validateUserSchema
    )
  ),
  unwrapOr(defaultUser)
)
```
