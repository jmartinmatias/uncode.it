# Fetcher — Scenarios

Behavioral scenarios that any implementation of fetcher must satisfy.

---

## S1: fetch(url/key) returns the resource or an error
A successful fetch resolves with the requested resource; a failed fetch resolves with an Err value.

## S2: fetch is async — returns a promise/future
fetch is non-blocking; the caller receives a promise or future that settles when the resource is available or the request fails.

## S3: Network failure → Err with reason, not a thrown exception
Failures are returned as values (Err), not raised as exceptions; callers handle them through the result type.

## S4: fetch is idempotent — same url always returns equivalent resource (may vary by time, but not by call count)
Fetching the same resource multiple times does not change the resource's state; side-effect-free reads are the expectation.

## S5: Timeout — if resource doesn't arrive within limit, Err("timeout")
When the response does not arrive within the configured time limit, the fetch settles as Err with a timeout reason.
