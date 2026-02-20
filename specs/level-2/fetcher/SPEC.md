# SPEC: fetcher

## Purpose
Resilient data retrieval. Wraps an async operation with retry, timeout, fallback, and error handling. The "reliable call" protein.

## Composed From (Level 0-1)
- `retry` (Level 1) — retry on failure
- `timeout` (Level 1) — time-bound the call
- `fallback` (Level 1) — try alternatives
- `try-catch` (Level 1) — capture errors
- `pipe` (Level 1) — chain steps

## Interface (pseudocode)
```
fetcher(fn, options?) → function(input) → Promise<Result<A, E>>

Options:
  retries: number (default 3)
  timeoutMs: number (default 5000)
  backoff: 'linear' | 'exponential' (default 'exponential')
  fallbackFn: function (optional — tried if all retries fail)
  onRetry: function (optional — called on each retry for logging)
```

## Behavior
- Calls fn(input) with a timeout
- If fn throws or times out: retries up to N times with backoff
- Between retries: calls onRetry(error, attemptNumber) if provided
- If all retries fail and fallbackFn exists: tries fallbackFn(input)
- Returns Result: ok(value) on success, error(lastError) on total failure
- Never throws — all errors are captured in the Result
- Composable: fetcher returns a function, pipeable
- Each attempt gets its own timeout (timeout resets per retry)
