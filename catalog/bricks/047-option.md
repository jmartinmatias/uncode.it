# 047 · option

Level 2 (Compounds) · family: Values · introduced 2026-03-03

## What it is

Eliminates null pointer exceptions by encoding "nothing" as a first-class value type.

## Interface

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

## Built from

Imports no other brick.

## Used by

[cache](055-cache.md) (level 3).

A change here reaches 12 bricks in all. Beyond the ones above, through them: [api-gateway](064-api-gateway.md) (level 4), [auth-system](065-auth-system.md) (level 4), [data-pipeline](067-data-pipeline.md) (level 4), [notification-system](069-notification-system.md) (level 4), [agent](071-agent.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

23 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `option_some_or_none_not_both`: An option holds a value or is empty, never both and never neither.
- `option_map_identity`: Mapping with "do nothing" changes nothing.
- `option_map_composes`: Two maps in a row are one map with both steps.
- `option_map_none`: Nothing stays nothing through map, whatever the function is: the function is not used.
- `option_flatMap_left_identity`: Monad law, left identity: starting from a value is just calling the function.
- `option_flatMap_right_identity`: Monad law, right identity: chaining "wrap it" changes nothing.
- `option_flatMap_associative`: Monad law, associativity: how a chain is bracketed does not matter.
- `option_flatMap_none_short_circuits`: Nothing ends a chain: no later function is used.
- `option_map_is_flatMap`: map is flatMap that always gives a value.
- `option_filter_always_true`: Filter law: a test that always passes changes nothing.
- `option_filter_always_false`: A test that never passes leaves nothing.
- `option_filter_keeps_only_what_passes`: Filter never invents or changes a value: what comes out was in there and passes the test.
- `option_filter_twice_is_once`: Filtering twice with the same test is filtering once.
- `option_two_filters_are_one`: Two filters in a row are one filter with both tests.
- `option_fold_picks_the_case`: fold calls exactly the handler for the case it is in.
- `option_fold_rebuilds`: Folding an option back into an option gives the same option: fold loses nothing.
- `option_unwrapOr`: unwrapOr gives the value if there is one and the default if not.
- `option_collapsing_null_breaks_left_identity`: The spec's scenario S9 contradicts its own law 2.
- `option_nullable_round_trip`: A nullable value survives the trip into an option and back.
- `option_round_trip_loses_only_wrapped_null`: The other way round loses exactly one thing: an option holding null comes back as nothing.
- `option_equals_cases`: Nothing equals nothing, and a value never equals nothing, whatever the comparison.
- `option_equals_reflexive`: If every value equals itself, every option equals itself.
- `option_equals_symmetric`: If the comparison does not care about order, neither does comparing options.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/option` |
| Python | `implementations/python/level-2/option` |
| Go | `implementations/go/level-2/option` |
| Rust | `implementations/rust/level-2/src/option.rs` |
| lunna | `implementations/lunna/level-2/option.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/option` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

7 rows in `BUGS.md`: 2 failed the spec as it stood, 3 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 74 to 77, 198, 208, 673.

## Spec

`specs/level-2/option/SPEC.md`, `specs/level-2/option/SCENARIOS.md`
