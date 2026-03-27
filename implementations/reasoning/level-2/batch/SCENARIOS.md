# Batch — Scenarios

Behavioral scenarios that any implementation of batch must satisfy.

---

## S1: Collects individual calls over a window into a single grouped call
Requests that arrive within the same time or size window are accumulated and dispatched together as one batch.

## S2: Batch executes after window closes (time or size threshold)
The grouped call is made once the window duration elapses or the size limit is reached, whichever comes first.

## S3: Each individual caller receives their specific result from the batch response
After the batch resolves, each original caller receives only their own result, not the full batch response.

## S4: Failed batch → all individual callers receive the failure
When the batch call itself fails, every caller waiting on that batch receives the error.

## S5: Batch size limit — if limit reached before window closes, batch executes immediately
Reaching the configured maximum batch size triggers immediate dispatch without waiting for the time window to expire.
