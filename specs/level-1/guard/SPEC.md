# SPEC: guard

## Purpose
Precondition validation primitive. Validates input against a set of conditions before allowing execution. The gatekeeper pattern.

## Interface (pseudocode)
```
guard(conditions) → function(input) → result

Where:
  conditions:  list of { check: input → boolean, message: string }
  result:      { ok: true, value: input } or { ok: false, errors: list of string }
```

## Behavior
- Evaluates ALL conditions (does not short-circuit — collects all errors)
- If all pass: returns success with the original input value
- If any fail: returns failure with list of error messages from failed conditions
- Must be pure: no side effects, no mutation, no exceptions thrown
- Result type enables pattern matching: if ok then proceed else handle errors
- Async variant: `guardAsync` for async checks
