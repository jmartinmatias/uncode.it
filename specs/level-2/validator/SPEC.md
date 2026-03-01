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
