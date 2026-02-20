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
