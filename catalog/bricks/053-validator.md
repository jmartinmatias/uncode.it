# 053 · validator

Level 2 (Compounds) · family: Text and shape · introduced 2026-03-03

## What it is

Composable validators that return result<value, error>, enabling declarative validation pipelines.

## Interface

#### `validator(predicate, errorMsg) → fn`
Create validator from predicate.
```
validator(x => x > 0, "must be positive") → fn: (x) => result
```

#### `validate(value, validators...) → result`
Apply multiple validators, short-circuit on first error.
```
validate(5, [isPositive, isEven]) → Ok(5) or Err("not even")
```

#### `and(v1, v2) → validator`
Combine validators, both must pass.
```
and(minLength(3), maxLength(10)) → combined validator
```

#### `or(v1, v2) → validator`
Either validator must pass.
```
or(isEmail, isPhoneNumber) → accepts email or phone
```

#### `map(validator, fn) → validator`
Transform value if validation succeeds.
```
map(parseInt, toUpperCase) → parse then uppercase
```

#### `async(asyncValidator) → validator`
Support async validation (returns promise<result>).
```
async(checkEmailExists) → async validator
```

## Built from

Imports no other brick.

## Used by

[pipeline](058-pipeline.md) (level 3).

A change here reaches 3 bricks in all. Beyond the ones above, through them: [data-pipeline](067-data-pipeline.md) (level 4), [web-service](073-web-service.md) (level 5).

## Rules proved

21 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `validator_and_associative`: Combining with "and" can be bracketed either way.
- `validator_and_identity`: The validator that always passes changes nothing when "and"-ed on either side.
- `validator_and_first_failure_wins`: With "and", the first failure is the answer and the second validator is not used.
- `validator_and_passes_iff`: "and" passes exactly when the first passes and the second passes on what the first gave back.
- `validator_or_associative`: Combining with "or" can be bracketed either way.
- `validator_or_identity`: The validator that always fails changes nothing when "or"-ed on either side.
- `validator_or_first_pass_wins`: With "or", the first pass is the answer and the second validator is not used.
- `validator_or_keeps_every_message`: When both sides of an "or" fail, no message is lost: both lists come out, first side first.
- `validator_map_identity_and_failure`: Changing the value with "do nothing" changes nothing, and a failure passes through a change untouched.
- `validate_nothing_passes`: No validators at all: the value passes, unchanged.
- `validate_append`: Running two lists one after the other is the "and" of running each.
- `collect_append`: The messages of two lists of rules are the messages of the first, then of the second.
- `collect_only_failing_rules`: Every message that comes out belongs to a rule that failed.
- `collect_one_message_per_failing_rule`: One message per failing rule: none dropped, none repeated.
- `collect_empty_iff_all_pass`: There is nothing to report exactly when every rule passes.
- `validateAll_passes_iff`: Collect-all passes exactly when every rule passes, and then gives the value back as it was.
- `validateAll_failure_is_every_message`: When collect-all fails, what it gives is exactly the list of failing rules' messages, and it is not empty.
- `validateAll_nothing_passes`: No rules at all: the value passes.
- `validator_modes_agree`: The two ways of running rules never disagree on pass or fail.
- `validator_first_error_is_first_collected`: Stopping at the first failure gives exactly the first message that collect-all would give.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/validator` |
| Python | `implementations/python/level-2/validator` |
| Go | `implementations/go/level-2/validator` |
| Rust | `implementations/rust/level-2/src/validator.rs` |
| lunna | `implementations/lunna/level-2/validator.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/validator` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

4 rows in `BUGS.md`: 1 failed the spec as it stood, 2 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 78 to 81.

## Spec

`specs/level-2/validator/SPEC.md`, `specs/level-2/validator/SCENARIOS.md`
