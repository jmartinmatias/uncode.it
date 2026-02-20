# SCENARIOS: api-client
# ⚠️ HOLDOUT

## S1: Basic GET
- const c = apiClient("https://api.example.com"); const r = await c.get("/users/1"); r.isOk() → true; r.getOrElse(null).id → 1

## S2: POST with body
- const r = await c.post("/users", { name: "JL" }); r.isOk() → true

## S3: Auth header applied
- const c = apiClient("https://api.example.com", { auth: { type: "bearer", credentials: "token123" } }); // request includes Authorization: Bearer token123

## S4: 404 returns error result (no throw)
- const r = await c.get("/nonexistent"); r.isError() → true; r.match({ error: e => e.status }) → 404

## S5: 500 triggers retry
- let attempts = 0; // server returns 500 twice then 200; const r = await c.get("/flaky"); r.isOk() → true; attempts → 3

## S6: Circuit breaker opens
- const c = apiClient("https://down.example.com", { circuitBreaker: { failureThreshold: 2, resetTimeMs: 1000 } }); await c.get("/"); await c.get("/"); const r = await c.get("/"); // instant failure, no HTTP call

## S7: Query params
- await c.get("/search", { q: "hello world", page: 2 }); // calls /search?q=hello%20world&page=2

## S8: Middleware
- const c2 = c.use({ request: req => ({ ...req, headers: { ...req.headers, "X-Custom": "value" } }) }); // X-Custom header present in requests

## S9: Clone with overrides
- const c2 = c.clone({ headers: { "X-New": "yes" } }); // c2 has merged headers, c unchanged

## S10: Base URL joining
- const c = apiClient("https://api.example.com/v1/"); await c.get("/users"); // calls https://api.example.com/v1/users

## S11: Timeout
- const c = apiClient("https://slow.example.com", { timeout: 100 }); const r = await c.get("/"); r.isError() → true

## S12: No retry on 4xx
- let attempts = 0; // server returns 400; await c.get("/bad-request"); attempts → 1 (no retry)
