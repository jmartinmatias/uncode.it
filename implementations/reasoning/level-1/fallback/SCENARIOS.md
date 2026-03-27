# Fallback — Scenarios

Behavioral scenarios that any implementation of fallback must satisfy.

---

## S1: If primary succeeds, return primary result — fallback not invoked
When primary completes without failure, its result is returned and fallback is never called.

## S2: If primary fails, invoke fallback with the same input
On primary failure, fallback is called with the original input, not with the error.

## S3: Fallback result is returned when primary fails
The output of a successful fallback becomes the result of the overall fallback operation.

## S4: If both fail, the fallback's failure propagates
When fallback also fails, that failure (not the primary's) is what surfaces to the caller.

## S5: Primary and fallback are tried in order — fallback is not tried first
primary is always attempted before fallback; the fallback is only a recovery path.
