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

### Tests that can fail (rules added 25 Nov 2026)
The rules above treat a test as saying yes or no. A test is the caller's function and can fail with an error. Three more rules:
- **A test that fails is not a "no":** if the cases before it did not fit, the match ends with that test's error, whatever comes after.
- **A test after the case that fits is never called,** so its failure is never seen.
- **When no test ever fails this is the matcher of the rules above.**

The fault this covers was found by reading: in Python a failing test counted as "does not fit" and the matcher moved on without a word.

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
- **Each language has extras the others lack:** Python has regular expressions, ranges and several values at once; Go has ready-made tests (`IsString`, `GT`).
- **Exhaustiveness "at compile time" is not built.** The TypeScript builder does not make the compiler warn about a missing case.

Rust builds the matcher on its level 1 `select`, as the proofs do; lunna holds the model.


## Shapes: destructuring, added 24 Nov 2026
The owner asked for the "Destructuring: `case([a, b])`" of this file to be built. It is built as a **shape**: a pattern that names a pattern for each part of a value.

```
shape({ kind: "circle", r: isNumber })   fits any record whose kind is "circle" and whose r is a number
shape([isString, 5])                      fits a list of exactly two items: a string, then 5
```

- A **list shape** fits a list of the same length whose items fit one by one.
- A **record shape** fits a record whose named fields fit. Fields it does not name are not looked at; a field it names and the record lacks does not fit.
- A part is a test, a plain value (compared as a value pattern is) or another shape, so shapes nest.
- A shape is a test like any other: it goes wherever a pattern goes and every rule above holds for it.

**What is not built:** handing the parts to the handler under names of their own (`case([a, b]) => use a and b`). The handler gets the whole value. The three languages share no way to bind names like that, so it would have been three different things.

Rules proved in Lean about a model (`matcher_shape_*`, `matcher_record_shape_*`):
- **A list shape fits exactly when every part fits its own position and the lengths agree.**
- **A shape made of plain values fits exactly that list:** naming each part of a value is naming the value.
- **A record shape fits exactly when every named field fits**, and two records that agree on the named fields get the same answer.
- **A shape is a test:** the first case whose shape fits decides.

In code: `shape(...)` in TypeScript and Python, `Shape(...)` in Go, `list_shape(...)` in Rust (lists only, since a Rust record is a type the compiler already takes apart), and list shapes in the lunna model.
