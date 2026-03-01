# matcher — Pattern Matching & Case Expressions

## Purpose
Readable case expressions for matching on values, types, and predicates without if/else chains.

## Core Operations

#### `match(value)`
Start pattern match.
```
match(result) → matcher builder
```

#### `case(pattern) → (handler) → matcher`
Match pattern and handle.
```
case(Some(x)) => handler(x)
case(Err(e)) => handler(e)
```

#### `default(handler) → result`
Default case (must be last).
```
default(() => fallback)
```

#### `Pattern types`
- Value matching: `case(5)`
- Type matching: `case(isString)`
- Predicate matching: `case(x => x > 0)`
- Destructuring: `case([a, b])`
- Exhaustiveness check (compiler-time in TS)

## Laws

- **Ordered matching:** First match wins
- **Exhaustiveness:** Compiler warns if not all cases covered
- **Immutability:** Matching doesn't mutate value

## Holdout Scenarios

1. Simple value match
2. Type matching
3. Predicate matching
4. Nested patterns
5. Default case
6. Multiple values
7. Exhaustiveness
8. No default (all cases covered)
9. Partial matches (with default)
