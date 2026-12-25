# 046 · matcher

Level 2 (Compounds) · family: Text and shape · introduced 2026-03-03

## What it is

Readable case expressions for matching on values, types, and predicates without if/else chains.

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

19 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `matcher_value_pattern_fits_only_that_value`: A value pattern fits that value and no other.
- `matcher_value_pattern_is_a_test`: A value pattern is the test "is it this value?": naming a value adds nothing a test cannot say.
- `matcher_first_match_wins`: Law "ordered matching": the first case that fits decides, whatever comes after it.
- `matcher_nothing_fits`: When nothing fits, the default decides; with no default there is no answer (a match error).
- `matcher_with_default_always_answers`: With a default there is always an answer.
- `matcher_all_cases_covered_always_answers`: Exhaustive without a default: if every value fits some case, there is always an answer.
- `matcher_later_cases_change_nothing_decided`: Adding cases at the end never changes an answer already given: later cases only catch what earlier ones let through.
- `matcher_default_only_when_nothing_fits`: The default is used only when nothing fits: if some case fits, the default does not matter.
- `matcher_shadowed_case_never_decides`: A case that fits nothing an earlier case does not already catch never decides: it can be taken out and no answer changes.
- `matcher_stops_testing_at_the_first_fit`: Short-circuit: never more tests are looked at than there are cases.
- `matcher_shape_needs_the_same_length`: A list shape fits only a list of its own length.
- `matcher_shape_fits_iff_every_part_fits`: A list shape fits exactly when every part fits its own position, and the lengths agree.
- `matcher_shape_of_values_is_that_list`: A shape made of value patterns fits exactly that list: taking a value apart and naming each part is naming the value.
- `matcher_record_shape_fits_iff_every_named_part_fits`: A record shape fits exactly when every named field fits its pattern.
- `matcher_record_shape_ignores_other_fields`: A record shape does not look at fields it does not name: two records that agree on the named fields get the same answer.
- `matcher_shape_is_a_test`: A shape is a test like any other, so every matcher rule holds for it: here, the first case whose shape fits decides.
- `matcher_a_failed_test_ends_the_match`: A test that fails is not a "no": if the cases before it did not fit, the match ends with that test's error, whatever comes after it.
- `matcher_a_failure_after_the_fit_is_not_seen`: A test after the case that fits is never called, so its failure is never seen.
- `matcher_tests_that_never_fail_are_matchRun`: When no test ever fails this is the matcher of the rules above.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/matcher` |
| Python | `implementations/python/level-2/matcher` |
| Go | `implementations/go/level-2/matcher` |
| Rust | `implementations/rust/level-2/src/matcher.rs` |
| lunna | `implementations/lunna/level-2/matcher.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/matcher` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

8 rows in `BUGS.md`: 1 failed the spec as it stood, 5 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 149 to 154, 164 to 165.

## Spec

`specs/level-2/matcher/SPEC.md`, `specs/level-2/matcher/SCENARIOS.md`
