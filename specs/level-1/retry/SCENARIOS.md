# SCENARIOS: retry
# ⚠️ HOLDOUT

## S1: Succeeds first try
- operation succeeds immediately
- Expected: result returned, no retries

## S2: Fails then succeeds
- operation fails twice, succeeds third
- Expected: result from third attempt

## S3: All attempts fail
- operation fails 3 times, maxAttempts: 3
- Expected: throws last error

## S4: Exponential backoff timing
- maxAttempts: 4, delayMs: 100, backoff: exponential
- The three waits should be ~100, ~200, ~400 (within tolerance); there is no wait after the last attempt

## S5: Linear backoff
- delayMs: 100, backoff: linear
- Delays: ~100, ~200, ~300

## S6: Fixed backoff
- delayMs: 100, backoff: fixed
- All delays: ~100

## S7: shouldRetry stops early
- shouldRetry: (err) => err.code !== 404
- operation throws { code: 404 }
- Expected: throws immediately, no retry

## S8: onRetry called with correct args
- onRetry receives (error, attemptNumber)
- attemptNumber starts at 1

## S9: Default options work
- retry(operation) with no options
- Should retry 3 times with exponential backoff from 1000ms

## S10: maxAttempts: 1
- No retries at all, just the one attempt

## S11: Operation returns value (not just void)
- retry(() => fetch("url").then(r => r.json()))
- Returned value must be the parsed JSON

## S12: Handles both throw and Promise.reject
- throw new Error("x") and Promise.reject("x") both trigger retry

## S13: At least one attempt is always made
- maxAttempts: 0 (and, where the language has one, a value that is not a number)
- Expected: the operation runs; its result or its own error comes out, never an error of the brick's

## S14: Waits and callbacks are one fewer than attempts
- operation always fails, maxAttempts: 4
- Expected: 4 attempts, onRetry called 3 times with attempts 1, 2, 3

## S15: A plain function that returns a promise is waited for
- operation is a plain function returning a promise/coroutine that fails twice, then succeeds
- Expected: the final value, after 3 attempts (not the un-run promise)

## S16: A negative delay never hides the error
- delayMs: -5, operation always fails with "boom", maxAttempts: 2
- Expected: 2 attempts, the error is "boom"
