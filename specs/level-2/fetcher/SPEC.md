# fetcher: Resilient Async Data Fetching

## Purpose
HTTP/data fetching with built-in retry, timeout, error handling: no try/catch needed.

## Core Operations

#### `fetcher(url, options?) → promise<result<response, error>>`
Fetch with resilience built-in.
```
fetcher('/api/users/1') → promise<result<data, fetchError>>
```

#### Options
- `retry: { attempts: 3, backoff: 'exponential' }`
- `timeout: 5000` (ms). **In Python this is seconds:** `timeout=5.0`; `total_timeout`, `base_delay` and `max_delay` too
- `headers: { ... }`
- `body: data`

#### `retry(fn, options) → promise<result>`
Auto-retry on failure.
```
retry(fetchUser, { attempts: 3, backoff: 'exponential' })
```

#### `timeout(promise, ms) → promise<result>`
Add timeout to async operation.
```
timeout(fetch(...), 5000)
```

#### `mapResponse(result, fn) → result`
Transform response if success.
```
mapResponse(fetcher(url), validateSchema) → result<validated, error>
```

#### `fallback(result1, result2) → promise<result>`
Try first, fallback to second if error.
```
fallback(fetchAPI1, fetchAPI2)
```

## Laws

- **Timeout precedence:** timeout applies to entire retry chain
- **Backoff crescendo:** exponential grows, linear constant
- **Error type preservation:** network vs validation vs timeout

## Holdout Scenarios

1. Successful fetch
2. Network error with retry
3. Timeout
4. 4xx/5xx responses
5. Retry exhaustion
6. Fallback to secondary
7. Response validation
8. Large payload
9. Redirects
10. Auth headers

## Rules proved in Lean, and what the code is held to (24 Nov 2026)
`proofs/lean/Uncode/Level2.lean`, section fetcher: 12 theorems about a model. This is the first section proved from the level below: a fetch is the level 1 retry over its attempts, and the theorems use the level 1 retry and timeout theorems. What a real network does is outside the model. The code in each language is tested against the rules; it is not itself proved.
- **At least one attempt is made, and never more than the limit.**
- **What comes out is what the last attempt gave**: a value, or that attempt's own error.
- **If the first attempt succeeds, that is the answer and no other attempt is made.**
- **Every attempt before the last one failed with an error that was worth retrying.**
- **Without retry, a fetch is its single attempt.**
- **The fallback is not used when the fetch succeeds.** When every attempt has failed, it is given the last error and decides the answer.
- **The whole chain takes at least as long as any attempt in it**, so one slow attempt is enough to pass a limit over the chain.
- **One limit over the whole chain:** a chain that finishes inside it gives what it would have given without it; a chain that runs past it times out.
- **A limit per attempt:** an attempt that is too slow counts as a failed attempt, and the next gets a fresh limit.

### This spec asked for two different limits
The law above says "timeout applies to entire retry chain". SCENARIOS.md S10 says "Timeout resets per attempt". Lean proves they are different bricks: on a run whose first attempt is too slow and whose second is quick and good, a limit per attempt succeeds (`fetcher_per_attempt_slow_then_good_succeeds`) and a limit over the whole chain times out (`fetcher_whole_limit_slow_then_good_times_out`). TypeScript had only the whole-chain limit, Python only the per-attempt one, Go both. **Both are useful, so every language now has both, by adding the missing one:**

| | limit per attempt | limit over the whole chain | fallback |
|---|---|---|---|
| TypeScript | `attemptTimeout` (new) | `timeout` | `fallbackFn` option and `fallback()` (new) |
| Python | `timeout` | `total_timeout` (new) | `fallback()` |
| Go | `TimeoutMs` | `WithTimeout` | `FallbackFn`, `Fallback()` |
| Rust, lunna (new) | `per_attempt` | `fetch_whole_limit` | `fetch_with_fallback` |

### Fixed
- **Python: the limit never fired.** The request blocked the event loop, so the code that was to stop the wait could not run: a limit of 0.1 s on work that took 0.5 s gave a success after 0.5 s. For the same reason `fetch_all` ran its fetches one after the other whatever `concurrency` said. The request now runs on a thread.
- **TypeScript: an error the request layer raised itself was reported as this fetcher's limit** if it happened to be a `TimeoutError` ("Error type preservation: network vs validation vs timeout").

Found on 25 Dec 2026, while running the Lean definition beside the code (`scripts/fetcher_diff.py`):
- **TypeScript: with `attemptTimeout`, the request's own `TimeoutError` was called "Attempt timed out".** It now comes out as it is.
- **Python: `retry` with 0 attempts made none** and went to the fallback. At least one is made.
- **Python: abandoned requests filled the pool of threads**, so a quick fetch behind them timed out without being sent. Each request now has a thread of its own.
- **Python: a connection that broke after it was made was an unknown error.** It is a network error.

### Choices made where this spec was silent
- **TypeScript: after the whole-chain limit has passed, no further attempt is started.** Before, the caller was told "timed out" and the chain went on sending requests in the background.
- **Go: an answer in the 400s still goes to the fallback.** It is not retried, as before; but before, it also skipped the fallback.

### Still different between languages, not changed
- **Which failures are retried:** TypeScript retries every failure unless `shouldRetry` says no; Python retries network errors and answers in the 500s; Go retries everything except answers in the 400s.
- **Python reports "retry exhausted"** after the last attempt and keeps that attempt's own error inside it; the others give the last error itself.
- **Go's fetch sends only GET requests.**
- **Go's `WithTimeout` does not stop the chain:** attempts are still sent after the caller has been told "timeout". TypeScript and Python start no more.
- **The fallback of Python and Go, and TypeScript's `fallback()`, is not given the error**; TypeScript's `fallbackFn` is.
- **Nothing stops a request that is already in flight** when a limit passes. Its result is dropped.
- The scenarios use another style (`fetcher(fn, { retries, timeoutMs, fallbackFn })` over any async function). Read them for the behaviour.

### Redirects (25 Dec 2026)
- **A redirect to another place does not take the caller's headers along.** Another place is another scheme, host or port; the same host from http to https on the usual ports is the same place. Only `Accept`, `Accept-Language`, `Content-Type` and `User-Agent` go on: any other header may carry a credential.
- Until this date Python sent every header on, the `Authorization` token among them, to whatever host the answer named; TypeScript and Go sent on an API key in a header of its own (their libraries take off only `Authorization` and `Cookie`).
- In a browser, where a page is not told where a redirect goes, a request with such a header is not followed and fails.
- **Only http and https URLs are fetched,** in Python too, where a `file:` URL read a file of the machine; `follow_redirects=False`, which was read by nothing, is now kept.
