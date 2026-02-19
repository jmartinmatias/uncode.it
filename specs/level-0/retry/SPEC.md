# SPEC: retry

## Purpose
Fault-tolerant execution primitive. Wraps an operation and retries on failure with configurable strategy.

## Interface (pseudocode)
```
retry(operation, options?) → result (or throws last error)

Where:
  operation:     () → result  (may fail/throw)
  options:
    maxAttempts:  integer (default 3)
    delayMs:      integer (default 1000)
    backoff:      "fixed" | "exponential" | "linear" (default "exponential")
    shouldRetry:  (error, attempt) → boolean (default: always true)
    onRetry:      (error, attempt) → void (optional callback)
```

## Behavior
- Executes operation
- If succeeds: returns result immediately
- If fails: waits delay, retries
- Backoff strategies:
  - fixed: same delay every time
  - exponential: delay × 2^attempt
  - linear: delay × attempt
- Stops retrying when: maxAttempts reached OR shouldRetry returns false
- Throws/returns the LAST error if all attempts exhausted
- onRetry callback fires before each retry (for logging)
- Must handle both thrown exceptions and async rejections
