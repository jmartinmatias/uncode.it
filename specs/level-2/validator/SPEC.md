# validator — Composable Validation Chains

## Purpose
Composable validators that return result<value, error>, enabling declarative validation pipelines.

## Core Operations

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

## Laws

- **Composition:** validators compose associatively via `and`/`or`
- **Error chaining:** errors preserve through validation chains
- **Immutability:** validators don't mutate input

## Holdout Scenarios

1. Single validator pass/fail
2. Multiple validators and/or
3. Nested object validation
4. Array element validation
5. Custom error messages
6. Async validators
7. Early exit on first error
8. Collect all errors mode
9. Transform then validate
10. Conditional validators

## Rules proved in Lean, and what the code is held to (24 Nov 2026)
`proofs/lean/Uncode/Level2.lean`, section validator: 21 theorems about a model (20 rules and one helper step). A validator there is a function from a value to a result: the value, or a list of messages. The code in each language is tested against the rules it has the parts for; it is not itself proved.

**Stop at the first failure (`validate`, `and`, `or`, `map`):**
- `and` can be bracketed either way; the always-pass validator changes nothing on either side.
- With `and`, the first failure is the answer and the second validator is not used. It passes exactly when the first passes and the second passes on what the first gave back.
- `or` can be bracketed either way; the always-fail validator changes nothing on either side.
- With `or`, the first pass is the answer and the second validator is not used. **When both fail, no message is lost:** both lists come out, the first side's first.
- `map` with identity changes nothing; a failure passes through untouched.
- No validators: the value passes. Running two lists one after the other is the `and` of running each.

**Collect every message (`validateAll`, rules with a check and a message):**
- It passes exactly when every rule passes, and then gives the value back as it was.
- Its messages are exactly those of the failing rules, in the order of the rules: none invented, none dropped, one per failing rule.
- Joining two lists of rules joins their messages. No rules: the value passes.

**The two tied together:**
- **They never disagree on pass or fail.**
- **Stopping at the first failure gives exactly the first message that collect-all would give.**

### This spec described two different bricks, and three languages built three
The text above says `validate` "short-circuit[s] on first error". SCENARIOS.md S3 and S4 say "all errors collected" and "Does not short-circuit". The holdout list here names both ("Early exit on first error", "Collect all errors mode"). Read together: the brick has both modes. What each language has today:

| | stop at first failure | `or` | `map` | collect every message, as a list | message can depend on the value | async form |
|---|---|---|---|---|---|---|
| TypeScript | no | no | no | yes | yes | yes |
| Python | yes | yes | yes | no: `validate_all_errors` joins them into one text with "; " | no | yes |
| Go | yes | yes | no | yes | yes | no |
| Rust, lunna (new) | yes | yes | yes | yes | yes | no |

Making TypeScript, Python and Go offer the same parts is a redesign that would change existing tests. It has not been done; it waits for a real use or a decision.

### Fixed
- **Go `Or`** replaced the messages of both sides with the fixed text "neither validator passed". The law above ("errors preserve through validation chains") says to keep them. It now gives both lists.

### Choices made where this spec was silent
- **A check that returns a promise (TypeScript) or an awaitable (Python), given to the plain validator, is refused with a TypeError.** Before, un-run async work counted as "true", so such a validator passed every value without checking anything. Use the async form.
