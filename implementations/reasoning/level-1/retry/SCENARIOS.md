# Retry — Scenarios

Behavioral scenarios that any implementation of retry must satisfy.

---

## S1: Immediate success — no retry
Given: operation succeeds on first attempt
Expected: result returned immediately, attempt count = 1
Must NOT: retry when first attempt succeeds

## S2: Success after transient failures
Given: operation fails twice, succeeds on 3rd attempt; maxAttempts = 5
Expected: result from 3rd attempt returned, attempt count = 3
Must NOT: stop before reaching a success within maxAttempts

## S3: Exhaustion — all attempts fail
Given: operation always fails; maxAttempts = 3
Expected: error from final attempt is returned/thrown; attempt count = 3
Must NOT: continue beyond maxAttempts or silently swallow final error

## S4: Exponential backoff timing
Given: delayMs = 100, backoff = exponential, 3 failed attempts before success
Expected: waits ~100ms before attempt 2, ~200ms before attempt 3, ~400ms before attempt 4
Must NOT: use fixed delay when exponential is configured

## S5: Non-retryable error — stop immediately
Given: shouldRetry fn returns false for a specific error type; operation throws that error on attempt 1
Expected: error propagated immediately, attempt count = 1
Must NOT: retry when shouldRetry returns false

## S6: Cancellation during backoff
Given: operation in backoff between attempts; cancellation signal fires
Expected: retry loop terminates; cancellation error returned; no further attempts
Must NOT: ignore cancellation signal or complete the pending backoff

## S7: onRetry callback invoked
Given: operation fails twice, onRetry callback provided
Expected: onRetry called exactly twice with (error, attemptNumber)
Must NOT: call onRetry on the final (exhaustion) attempt or on success
