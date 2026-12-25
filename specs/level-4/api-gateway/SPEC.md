# SPEC: api-gateway

## Purpose
External-facing HTTP service layer. Routes requests, applies auth, rate limits, and forwards to internal handlers. The "front door" organ.

## Composed From (Level 3)
- `router` — request routing with path params
- `middleware` — auth, logging, CORS, rate limiting chain
- `cache` — response caching
- `monitor` — request metrics and health
- `state-machine` — gateway lifecycle (starting → running → draining → stopped)

## Interface (pseudocode)
```
apiGateway(config) → Gateway

Config:
  port: number           (Go, which listens itself; in Python and TypeScript the host program does. They took it until 25 Dec 2026 and never read it)
  routes: RouteConfig[]
  middleware: MiddlewareConfig[]
  rateLimit: { windowMs, max }
  cors: CorsConfig
  auth: AuthConfig

gateway.start()              → Promise<void>
gateway.stop()               → Promise<void>  (graceful drain)
gateway.route(method, path, handler) → void
gateway.use(middleware)       → void
gateway.status()             → { uptime, requests, errors, activeConnections }
gateway.on(event, fn)        → unsubscribe

Events: 'request', 'response', 'error', 'start', 'stop'
```

## Behavior
- Routes incoming HTTP requests to handlers based on method + path
- Middleware chain runs on every request: logging → CORS → auth → rate limit → handler
- Rate limiting: per-client, sliding window, returns 429 when exceeded
- Response caching: GET requests cached by URL + headers, configurable TTL
- Auth: pluggable via auth-system integration
- Health endpoint: /health returns gateway status automatically
- Graceful shutdown: stop accepting new requests, drain active connections
- Error handling: uncaught handler errors return 500 with safe error message
- Request/response logging with timing for every request
- CORS: configurable allowed origins, methods, headers

## Rules proved (29 Nov 2026)
Proved in Lean (`gateway_*` in `proofs/lean/Uncode/Level4.lean`) on a model: a request comes at a
time from a client, with a user or none, for a GET or not, on a path; the gateway answers in this
order: not running, 503; `/health`; no user, 401; the client's sliding window full, 429; a fresh
cached answer for the same method, path and user; no route, 404; the handler: a failure is a 500
with a fixed message, a GET success is cached. Logging, CORS and draining are outside the model.
The code is tested against these rules.
- **A gateway that is not running refuses every request,** and nothing changes.
- **Auth comes first:** a request with no user is refused before anything else is looked at, gets no cached answer, and costs the client nothing in the window.
- **The window holds:** a request is let through only while fewer than `max` of the same client's were let through in the window.
- **A cached answer goes only to a GET for the same path from the same user.**
- **A failing handler's answer is not cached.**

### The code against the definition itself (29 Nov 2026)
`scripts/gateway_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/GatewayDiff.lean`), beside the gateway in Python, TypeScript and Go, on one clock,
with an auth middleware that refuses requests with no user: up to sixteen requests from three
clients and two users, on `/health`, two routes, a route whose handler fails and a missing one,
with a stop now and then. Every answer must agree, down to whose page a cached answer is. In the
test suite: 800 cases (366 cached answers), all three agree. The old code could not be run this way
(no clock); its faults were reproduced one by one. Five faults planted in the Python gateway were
caught: a cache key without the credentials (166 of 800 disagreed), the rate limit before auth
(580), a window one too long (20), any answer cached (44), a stopped gateway serving (242).

### Fixed (29 Nov 2026, reproduced before the fix)
- **All three: the cache key had no credentials,** so one user's cached page went to another.
- **Python: a request with no credentials got a cached page,** past the auth middleware.
- **Python: a stopped gateway still answered.**
- **Python: the CORS header listed every allowed origin.**
- **Go: a panicking handler left an empty 200 in the cache; the rate limit counted each connection as a new client.**

### Choices made where this spec was silent (29 Nov 2026)
- **The order:** not running → `/health` → CORS preflight → middleware (auth) → rate limit → cache → route → handler.
- **The cache key:** method, full URL, and every request header (names without regard to case), so that whatever header carries a credential, two callers never share an answer. The host can narrow it to named headers (`cache_vary_headers`, `cacheVaryHeaders`, `WithCacheVaryHeaders`; `Authorization` and `Cookie` always count). **Only 2xx GET answers are cached, and never one that sets a cookie.** (6 Dec 2026: until then only `Authorization` and `Cookie` counted, so a caller named by an `X-API-Key` header was served the first caller's answer and its cookie.)
- **The order (6 Dec 2026, `gateway_refused_logins_are_limited`):** not running; `/health`; the client's window; the middleware, where credentials are checked; the cache; the route. A request the middleware refuses has counted in its client's window, so credentials cannot be tried at any rate. From 29 Nov to 6 Dec the window came after the middleware.
- **Go's server limits (6 Dec 2026):** a request body of at most 10 MB (`WithMaxBodyBytes`), 60 s to send the whole request and 2 min for the answer (`WithTimeouts`); the path is put in one form (no empty segments) before the middleware sees it.
- **A request counts in the window while now is before its time plus the window.**
- **The client:** Go uses the remote host (no port); Python and TypeScript use `client_id` / `clientId`, which the host program sets from the connection or the user it has authenticated. The request's own `x-client-id` header is not read (decided 30 Nov 2026: a caller could choose its bucket and so had no limit); callers the host does not name share one bucket, `anonymous`. Behind a proxy, the host reads the proxy's header itself and passes the value as the client.
- **Clocks:** `now` in Python and TypeScript, `WithClock` in Go; Go's `ServeHTTP` is public; TypeScript marks cached answers `X-Cache: HIT` (added).
- Existing tests changed: one in Python (row 279).

### What a middleware answers (25 Dec 2026)
- **In Python a middleware may answer with a dict that holds a whole number `status`, a `body` and, if it wants, `headers`, and nothing else:** that is the answer, as a `Response` is. Until this date it went out as a 200 with the dict as its body, so a refusal by the auth-system's middleware read as a success. A handler's own dict is still a body, whatever its fields are called.
