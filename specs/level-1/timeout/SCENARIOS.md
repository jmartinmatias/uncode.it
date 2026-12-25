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

## S11: The limit is a limit
- operation: takes 1000ms, timeout: 100ms
- Expected: TimeoutError, and the call returns well before 1000ms (within 500ms)

## S12: The operation's own timeout error is not renamed
- operation fails at once with its own timeout-like error (the platform's, not this brick's), timeout: 500ms
- Expected: that same error comes out; onTimeout is not called

## S13: A failing onTimeout still ends the call
- operation never finishes, timeout: 50ms, onTimeout throws "cleanup failed"
- Expected: the call fails with "cleanup failed" (not applicable in Go, where a panic propagates)

## S14: At the limit the work is told to stop
- operation: would take 5000ms, and looks whether it is told to stop, timeout: 50ms
- Expected: TimeoutError, and the operation ends long before 5000ms; also when onTimeout fails

## S15: Work that ends in time is never told
- operation: ends (with a result, or with its own error) before the limit
- Expected: it was not told to stop, then or later

## S16: A limit inside a limit
- timeout(() => timeout(operation, 5000), 50), the operation as in S14
- Expected: TimeoutError at 50ms, and the operation is told

## S17: Work that blocks is limited too
- operation: async work that blocks its thread for 1500ms (Python: `time.sleep` inside an `async def`), timeout: 50ms, called from plain code
- Expected: TimeoutError, long before 1500ms (not from inside an event loop: see SPEC.md)
