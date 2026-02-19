# SCENARIOS: timeout
# ⚠️ HOLDOUT

## S1: Operation completes in time
- operation: resolves in 50ms, timeout: 200ms
- Expected: result returned

## S2: Operation exceeds timeout
- operation: resolves in 500ms, timeout: 100ms
- Expected: rejects with TimeoutError

## S3: TimeoutError is identifiable
- catch(e => e instanceof TimeoutError) must be true

## S4: Custom error message
- message: "API took too long"
- Expected: error.message === "API took too long"

## S5: onTimeout callback fires
- onTimeout called when timeout triggers
- Not called when operation succeeds

## S6: Timer cleaned up on success
- After successful operation, no pending timer should remain

## S7: ms = 0, rejects immediately
- Expected: TimeoutError without running operation to completion

## S8: ms < 0, rejects immediately
- Expected: TimeoutError

## S9: Operation rejects with own error
- operation throws "custom error" in 50ms, timeout: 200ms
- Expected: rejects with "custom error" (not TimeoutError)

## S10: Composable with retry
- retry(() => timeout(fetchData, 1000))
- Should retry on timeout, succeed when fast enough
