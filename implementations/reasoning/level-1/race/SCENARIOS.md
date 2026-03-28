# Race — Scenarios

Behavioral scenarios that any implementation of race must satisfy.

---

## S1: First to finish wins
Given: 3 operations completing at 100ms, 200ms, 300ms respectively
Expected: result from first operation (100ms) returned; total time ~100ms
Must NOT: wait for all operations before returning

## S2: Losers are cancelled
Given: 3 operations; first completes; other two are cancellable
Expected: other two receive cancellation signal after first completes
Must NOT: allow losers to continue running after winner decided

## S3: First-finish variant — failure can win
Given: first-finish race; first operation fails with error E
Expected: E is returned immediately (failure is a valid race result)
Must NOT: discard failure and wait for a successful operation in first-finish mode

## S4: First-success variant — failures skipped
Given: first-success race; first two operations fail; third succeeds
Expected: result from third operation returned; time = time of third completion
Must NOT: return first failure in first-success mode

## S5: All fail — race fails
Given: first-success race; all operations fail
Expected: race fails with the error from the last (or most recent) failure
Must NOT: hang indefinitely or return undefined when all fail

## S6: Single operation race
Given: race([singleOperation])
Expected: result of singleOperation returned (degenerate case works)
Must NOT: throw or behave unexpectedly with exactly one operation

## S7: Operations are independent
Given: two operations sharing no state; both start simultaneously
Expected: neither operation's progress affects the other's execution
Must NOT: race serialize operations or share execution context
