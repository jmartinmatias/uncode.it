# SPEC: timeout

## Purpose
Bounded execution primitive. Wraps an async operation with a time limit. If the operation doesn't complete within the limit, it fails.

## Interface (pseudocode)
```
timeout(operation, ms, options?) → result (or throws TimeoutError)

Where:
  operation:   () → result (async/concurrent)
  ms:          integer (milliseconds)
  options:
    onTimeout: () → void (cleanup callback)
    message:   string (custom error message)
```

## Behavior
- Starts operation and a timer simultaneously
- If operation completes before timer: returns result, cancels timer
- If timer fires first: fails with TimeoutError, calls onTimeout if provided
- TimeoutError must be a distinct, identifiable error type
- Must not leak the timer if operation completes first
- Must not suppress the operation's own errors
- ms <= 0: fails immediately with TimeoutError
- Composable with retry: retry(() => timeout(op, 1000)) should work naturally
