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
  port: number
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
