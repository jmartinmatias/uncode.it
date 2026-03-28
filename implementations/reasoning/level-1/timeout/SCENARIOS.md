# Timeout — Scenarios

Behavioral scenarios that any implementation of timeout must satisfy.

---

## S1: Completes within limit — no timeout
Given: operation completes in 50ms; timeout = 1000ms
Expected: operation result returned; no timeout signal
Must NOT: return timeout signal when operation completes before deadline

## S2: Exceeds limit — timeout signal
Given: operation takes 2000ms; timeout = 500ms
Expected: timeout signal returned/thrown at ~500ms; operation abandoned
Must NOT: wait for operation to complete before signaling timeout

## S3: Timeout is hard, not soft
Given: operation at 499ms; timeout = 500ms
Expected: timeout fires at 500ms even if operation is "almost done"
Must NOT: extend deadline because operation is near completion

## S4: Cancellation propagates to operation
Given: timeout fires; operation is checking for cancellation
Expected: operation receives cancellation signal and terminates cleanly
Must NOT: timeout fire without notifying the operation

## S5: Compose with retry — total budget
Given: retry(maxAttempts=5) wrapped in timeout(2000ms); each attempt takes 600ms
Expected: timeout fires after 2000ms regardless of attempt count (3 attempts complete, 4th is cut off)
Must NOT: timeout reset per attempt — it applies to the total

## S6: Zero timeout
Given: timeout = 0ms
Expected: immediate timeout signal; operation never starts (or immediately cancelled)
Must NOT: allow any operation time with a 0ms timeout
