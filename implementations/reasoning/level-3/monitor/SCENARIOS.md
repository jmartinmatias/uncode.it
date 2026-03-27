# Monitor — Scenarios

Behavioral scenarios that any implementation of monitor must satisfy.

---

## S1: Records metric on each event
Input/Given: An operation wrapped by monitor; the operation completes (success or failure).
Expected: Exactly one metric entry is recorded for that operation invocation.
Must NOT: Skip recording; record duplicate entries for a single invocation.

---

## S2: Metrics are retrievable after recording
Input/Given: One or more recorded metrics.
Expected: All recorded metrics are retrievable via the monitor's query interface, with correct values.
Must NOT: Discard metrics after recording; return metrics from a different operation.

---

## S3: Monitor does not alter the monitored operation's result
Input/Given: An operation that returns value V; the operation is wrapped by monitor.
Expected: The caller receives exactly V.
Must NOT: Modify, wrap, or replace the return value; convert Ok to Err or vice versa.

---

## S4: Failed operations are recorded as failures (not silently as successes)
Input/Given: An operation that returns Err or throws an exception.
Expected: The recorded metric marks the operation as failed; the failure reason is included where possible.
Must NOT: Record a failed operation as a success; suppress the error before recording.

---

## S5: Monitor is non-blocking — recording does not delay the operation
Input/Given: An operation with a known baseline latency; monitor is attached.
Expected: The operation's observed latency increases by at most an implementation-defined negligible amount.
Must NOT: Block the operation while writing metrics; make the operation synchronously wait for metric persistence.
