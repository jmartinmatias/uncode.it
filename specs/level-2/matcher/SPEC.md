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


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`matcher_*` in `proofs/lean/Uncode/Level2.lean`): a matcher is the level 1 `select` with one thing added, a pattern that names a value. The theorems are taken from the select theorems. The code is tested against them, not proved. Two things in this file are outside the model: patterns that take a value apart ("destructuring"), and the compiler's check that no case is missing.

- **Law "ordered matching":** the first case that fits decides, whatever comes after it.
- **A value pattern fits that value and no other.** It is the test "is it this value?": naming a value adds nothing a test cannot say.
- **When nothing fits, the default decides.** With no default there is no answer: a match error.
- **With a default there is always an answer.** Without one there is always an answer exactly when every value fits some case.
- **Adding cases at the end never changes an answer already given.** The default is used only when nothing fits.
- **A case that fits nothing an earlier case does not already catch never decides.** It can be taken out and no answer changes: the dead case behind a catch-all, or a value named twice.
- **Tests are looked at one by one and stop at the first fit.**

### The scenarios describe a different shape
This file gives `match(value)`, then `case(pattern)(handler)`, then `default(handler)`: a match on one value. SCENARIOS.md gives `matcher().when(pattern, handler).otherwise(handler).build()`: a reusable function, with a builder that is never changed. TypeScript built the scenarios' shape, Python this file's, Go both.

### Fixed (each was reproduced before the fix)
- **Python: a built-in function used as a test never matched.** `case(callable, ...)` or `case(any, ...)` was taken for a type pattern, failed inside, and the failure was swallowed.
- **Python: `True` matched the type `int` and the value `1`**, and `1` matched `True`. At level 0 a boolean is a boolean and not a number; matching now agrees.
- **Python and Go: a NaN value pattern did not fit NaN.** A value now always fits itself, as in TypeScript.
- **Go: a value pattern of a kind Go cannot compare with `==` (a slice, a map) ended the program.** Such values are now compared by their contents.
- **Go: `When` and `Otherwise` changed the builder they were called on**, so two matchers built from one shared start affected each other (scenario S9). Each now gives a new builder.

### Still different between languages, not changed
- **A test that fails with an error lets the error out, in every language.** Until 24 Nov 2026 Python counted it as "does not fit" and moved on without a word, which could hide a bug in a test. Changed at the owner's word; one existing Python test asserted the old behaviour and was changed. The cost: a test such as `x > 0` now raises when it meets a value it cannot compare, where it used to be skipped. Guard such tests, or put a type case first.
- **Nothing fits and there is no default:** TypeScript throws `MatchError`; Go returns `ErrNoMatch`; Python's `execute()` returns `None` unless asked with `exhaustive=True`.
- **Destructuring is built in no language.** Python has regular expressions, ranges and several values at once; Go has ready-made tests (`IsString`, `GT`); TypeScript has values and tests only.
- **Exhaustiveness "at compile time" is not built.** The TypeScript builder does not make the compiler warn about a missing case.

Rust builds the matcher on its level 1 `select`, as the proofs do; lunna holds the model.
