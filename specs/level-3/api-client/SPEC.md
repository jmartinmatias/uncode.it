# SPEC: api-client

## Purpose
A complete HTTP client with resilience, serialization, and auth. The "talk to external services" cell.

## Composed From (Level 2)
- `fetcher` — retry, timeout, fallback
- `result` — typed success/error responses
- `circuit-breaker` — fail fast on broken services
- `transformer` — request/response transformation

## Interface (pseudocode)
```
apiClient(baseUrl, options?) → Client

Options:
  headers: Record<string, string>
  auth: { type: 'bearer' | 'basic' | 'api-key', credentials }
  timeout: number
  retries: number
  circuitBreaker: { failureThreshold, resetTimeMs }

client.get(path, params?)     → Promise<Result<T, E>>
client.post(path, body?)      → Promise<Result<T, E>>
client.put(path, body?)       → Promise<Result<T, E>>
client.delete(path)           → Promise<Result<T, E>>
client.request(method, path, options) → Promise<Result<T, E>>

client.use(middleware)         → Client  (add request/response interceptor)
client.clone(overrides)       → Client  (new client with merged options)
```

## Behavior
- All methods return Result — never throws
- Auto-serializes request body to JSON
- Auto-deserializes response body from JSON
- Applies auth headers automatically
- Circuit breaker wraps all calls — opens after repeated failures
- Retry with exponential backoff on transient errors (5xx, network)
- No retry on client errors (4xx) — those are real errors
- Middleware chain: request interceptors run before call, response interceptors after
- Immutable: .use() and .clone() return new clients
- Base URL + path are joined cleanly (handles trailing/leading slashes)
- Query params are URL-encoded from object

## Rules proved (29 Nov 2026)
Proved in Lean (`api_*` in `proofs/lean/Uncode/Level3.lean`) on a model: a call is tried up to
`retries + 1` times; each try gets a success, a client error (4xx) or a transient failure (5xx,
network, timeout); the breaker counts transient failures in a row, across calls and tries. Bodies,
headers, auth, middleware and the delays between tries are outside the model. The code is tested
against these rules.
- **A client error is not tried again,** and sets the breaker's count back to 0.
- **A call never reaches the service more than `retries + 1` times.**
- **With the breaker open, a call is refused at once:** nothing reaches the service. The breaker is
  asked before every try, so it can open in the middle of a call.
- **Transient failures are tried again until a success,** when tries are left and the breaker does not open.
- **When every try fails, the result is the last failure, and the breaker counted every try.**
- **A base URL and a path are joined with exactly one slash,** however many either side had, and the path is kept.

### The code against the definition itself (29 Nov 2026)
`scripts/api_client_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/ApiClientDiff.lean`), beside the client in Python, TypeScript and Go, each
talking to a fake service that answers from a list (200, 404, 503, a network error, a timeout),
with up to four calls, three retries and a breaker threshold up to 3. Each call's result, the tries
that reached the service and the URL it saw must agree. In the test suite: 600 cases, all three
agree. Run on the code as it was before this round, TypeScript disagreed in 272 cases and Go in 87
(Python had no way to plug in a fake service until now). Five faults planted in the Python client
were caught: client errors tried again (164 of 600 disagreed), one try too many (150), the breaker
asked only before the first try (102), timeouts not counted by the breaker (46), one slash kept (86).

### Fixed (29 Nov 2026, reproduced before the fix)
- **Python: the breaker was asked only before the first try.**
- **Python: error answers skipped the response middleware.**
- **TypeScript and Go: a timeout was not tried again;** in TypeScript the breaker never saw one.
- **TypeScript: a base with two trailing slashes kept one too many.**

### Choices made where this spec was silent (29 Nov 2026)
- **For the breaker a client error is a success:** the service answered.
- **Failures in a row count however far apart** (Python's breaker had a 10 s window).
- **After the last try the last answer is the result,** with its status and body.
- **Query values:** a space is `%20`, everything but letters, digits and `-._~` is escaped, booleans are `true` and `false`. Go writes keys sorted, as its maps have no order; Python and TypeScript keep the order given.
- **An empty path gives the base and one slash.**
- **Python's default HTTP call runs in a thread,** so it does not block the event loop.
- **Go: `WithBackoff(0)` means no wait.**
- Added 29 Nov 2026, not counted as a fault: Python's `transport` option, as TypeScript's `fetch` and Go's `http.Client`.
- Not changed: option names differ (`retries` here; TypeScript `retryOptions.maxAttempts`, Python `max_attempts`, which count every try, Go `WithRetries`), and so do defaults (TypeScript 1 try, Python 3, Go 1).

### Redirects (25 Dec 2026)
- **A redirect to another place does not take the caller's headers along.** Another place is another scheme, host or port; the same host from http to https on the usual ports is the same place. Only `Accept`, `Accept-Language`, `Content-Type` and `User-Agent` go on: any other header may carry a credential.
- Until this date Python sent every header on, the `Authorization` token among them, to whatever host the answer named; TypeScript and Go sent on an API key in a header of its own (their libraries take off only `Authorization` and `Cookie`).
- In a browser, where a page is not told where a redirect goes, a request with such a header is not followed and fails.
- **Only http and https URLs are fetched,** in Python too, where a `file:` URL read a file of the machine.

### The time limit covers the whole answer (25 Dec 2026)
- **`timeout` is over one whole try: connecting, the headers and the body.** Until this date it ended with the headers in TypeScript, and in Python it was the socket's own, which starts again with every byte; a service that sent its body slowly held the call for as long as it liked. Go kept the rule already.
- A try that runs out of time counts as a timeout: tried again, and seen by the breaker. In TypeScript the request is ended (`signal`); in Python its thread ends at the next byte or the socket's limit.
