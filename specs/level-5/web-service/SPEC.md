# SPEC: web-service

## Purpose
A complete web application, composed of six level 4 bricks.

## Composed From (Level 4)
Python and TypeScript import these six; the Go version imports the auth-system and has small versions of its own of the others.
- `api-gateway`: HTTP interface, routing, middleware
- `auth-system`: authentication and authorization
- `data-pipeline`: background data processing
- `event-bus`: internal communication
- `task-engine`: workflow orchestration
- `notification-system`: user notifications

## Interface (pseudocode)
```
webService(config) → WebService

Config:
  name: string
  port: number           (Go, whose gateway listens itself; Python and TypeScript took it until 25 Dec 2026 and listened on nothing)
  routes: RouteConfig[]
  auth: AuthConfig
  pipelines: PipelineConfig[]
  workflows: WorkflowConfig[]
  notifications: NotificationConfig

service.start()     → Promise<void>
service.stop()      → Promise<void>
service.status()    → ServiceStatus
service.health()    → HealthReport  (per-organ health)
```

## Behavior
- Orchestrates all organs into a cohesive application
- Start sequence: event-bus → auth → gateway → pipelines → workers
- Stop sequence: reverse of start (graceful drain at each level)
- Health aggregates all organ health: if any organ unhealthy, service reports degraded
- Configuration-driven: the service IS the config. No imperative code.
- Every HTTP request: gateway → auth middleware → route handler → response
- Background work: data pipelines and task engine run independently
- Events flow through event-bus connecting all organs

## Rules proved (29 Nov 2026)
Proved in Lean (`ws_*` in `proofs/lean/Uncode/Level5.lean`) on a model of the lifecycle: a service is
a row of parts, the built-in ones (gateway, pipelines, workers) and then those the config adds.
Start starts them in order; if one fails, the parts it had started are stopped, last first, and
the service is not running. Stop stops every started part, last first, even when one fails to stop.
Start while running and stop while stopped do nothing. Health is stopped while the service is not
running, healthy while it runs and every part is well, degraded while some part is not. Routing,
auth and requests are outside this model (the gateway's and the auth system's rules cover them).
The code is tested against these rules.
- **A start that succeeds started every part, in order, once.**
- **A start that fails at a part stopped the parts before it, last first: nothing is left running.**
- **Stop reaches every started part, last first, whatever fails.**
- **Start while running and stop while stopped change nothing.**
- **Health is stopped exactly while the service is not running, and never healthy while a part is unwell.**

### The code against the definition itself (29 Nov 2026)
`scripts/web_service_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/WebServiceDiff.lean`), beside the web service in Python, TypeScript and Go, with
one to four parts given by the test after the built-in ones, failing to start or to stop on chosen
calls, going unwell and well again, and random starts, stops and health checks. Every answer and
every call made on the parts, in order, must agree. In the test suite: 800 cases (649 failed starts
and stops), all three agree, and on two more seeds. The old code had no way to add parts; its faults
were shown by tests that fail on it. Ten planted faults were caught on 300 cases: in Python no
rollback (77 disagreed), rollback in start order (38), stop giving up at a failure (27), stop in
start order (80), health ignoring the parts (19), start while running starting again (118); in
TypeScript a failure to stop let through (the run failed) and a failed start left `starting` (78);
in Go no rollback (77) and health never degraded (19).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **All three: a part that failed to start left the service wrong** (running, or `starting` for good).
- **Python and TypeScript: a part that failed to stop left the gateway serving.**
- **Go: `Start` while running started a second server.**
- **Python and Go: health did not follow the parts; Python and TypeScript: a stopped service was not `stopped`.**
- **All three: the service could not be given parts of its own** (`organs`).

### Logins and tokens in Go (25 Dec 2026)
- **The Go service uses the auth-system brick** for logins, tokens, sessions and permissions, so the auth-system's rules are its rules: a random secret when none is given, a lockout after five wrong passwords, passwords kept only as salted hashes, expired sessions dropped, a token issued elsewhere must say when it expires, and `Revoke` stops a token.
- Until this date it had a login and a token check of its own, which none of the auth-system's fixes had reached. With no `Secret` given, tokens were signed with the fixed text `default-secret`, so anyone who had read the code could make a token with any role.
- A login refused by the lockout is answered 429. A route reads at most 10 MB of body (`MaxBodyBytes`), and a client has 60 s to send its whole request, as in the api-gateway.

### Access is checked before the cache (25 Dec 2026)
- **A route that needs a login checks the session on every request, before the gateway's cache.** Until this date Python made the check in the handler, which a cached answer does not reach: a revoked or expired session went on reading its cached pages for up to the cache's 30 s. TypeScript checks at the gateway, before the cache; Go has no cache here.
- In Python the gateway's `route` takes a `before` check, asked on every request for that route.
- **`x-user-id` is set by the Python service, never taken from the request.**
