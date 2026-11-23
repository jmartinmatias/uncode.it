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

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **It passes exactly when every condition passes**, and then the value comes back untouched. No conditions: everything passes.
- **Every failing condition is reported**: one message per failure, none left out, in the order of the conditions. A later condition is still looked at when an earlier one has failed.
- **A message is reported exactly when it belongs to a condition that fails.** Never more messages than conditions.
- **Two lists of conditions, one after the other, give the messages of the first, then of the second.** Passing two guards is passing one guard with all the conditions.
- **Each check is run exactly once.**
- **guard never throws. A check that throws has not passed**: its message is reported, with what went wrong added. A check written for good input (text is not empty) must not crash the guard on the bad input it exists to catch (no text at all).
- **Whatever a check returns is waited for** in the async variant before it is judged.
