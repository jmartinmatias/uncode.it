# Circuit-Breaker — Scenarios

Behavioral scenarios that any implementation of circuit-breaker must satisfy.

---

## S1: Closed state — requests pass through normally
While the breaker is closed, all requests are forwarded to the protected operation without restriction.

## S2: Failure threshold reached → opens (requests blocked immediately without calling operation)
When cumulative failures reach the configured threshold, the breaker opens and subsequent requests are rejected without attempting the operation.

## S3: Open state — after reset timeout, transitions to half-open
After the configured reset timeout elapses in the open state, the breaker moves to half-open to probe recovery.

## S4: Half-open — next request is a probe; success → closed; failure → open again
In half-open state, one request is allowed through; success closes the breaker, failure re-opens it.

## S5: open/half-open state returns failure immediately without executing the operation
In both open and half-open (when blocked), requests receive an immediate failure response; the underlying operation is not called.
