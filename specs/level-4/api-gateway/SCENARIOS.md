# SCENARIOS: api-gateway
# ⚠️ HOLDOUT

## S1: Route GET request
- const gw = apiGateway({ port: 3000 }); gw.route("GET", "/hello", () => ({ message: "world" })); await gw.start(); GET /hello → 200 { message: "world" }

## S2: Path params
- gw.route("GET", "/users/:id", (req) => ({ id: req.params.id })); GET /users/42 → 200 { id: "42" }

## S3: POST with body
- gw.route("POST", "/users", (req) => ({ created: req.body.name })); POST /users { name: "JL" } → 200 { created: "JL" }

## S4: 404 for unknown routes
- GET /nonexistent → 404

## S5: Middleware — auth rejection
- gw.use(authMiddleware); GET /protected without token → 401

## S6: Rate limiting
- rateLimit: { windowMs: 1000, max: 3 }; send 4 requests in 1s → 4th returns 429

## S7: Response caching
- gw.route("GET", "/cached", () => ({ time: Date.now() })); first and second GET /cached return same response

## S8: Health endpoint
- GET /health → 200 { status: "ok", uptime: ..., requests: ... }

## S9: Graceful shutdown
- await gw.stop(); new requests rejected; in-flight requests complete

## S10: Error handling
- gw.route("GET", "/error", () => { throw "boom" }); GET /error → 500 { error: "Internal Server Error" } (safe, no stack trace)

## S11: CORS headers
- cors: { origins: ["https://example.com"] }; OPTIONS request returns appropriate headers

## S12: Request logging
- let logs = []; gw.on("response", r => logs.push(r)); GET /hello; logs[0] includes { method: "GET", path: "/hello", status: 200, duration: ... }
