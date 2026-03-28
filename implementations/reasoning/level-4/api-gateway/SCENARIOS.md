# Api-Gateway — Scenarios

Behavioral scenarios that any implementation of api-gateway must satisfy.

---

## S1: Routes requests to correct backend service
Input/Given: A request for "/orders/123"; a route mapping "/orders/*" to the orders service.
Expected: The request is forwarded to the orders service.
Must NOT: Route to the wrong service; drop the request silently.

---

## S2: Unroutable request → 404 or error response
Input/Given: A request for a path with no matching route.
Expected: A 404 or not-found error response is returned to the caller.
Must NOT: Forward the request to a random backend; return 200 for an unroutable request.

---

## S3: Auth failure → 401/403 before reaching backend
Input/Given: A request with missing or invalid credentials to a protected route.
Expected: The gateway returns 401 (unauthenticated) or 403 (unauthorized); the backend service is never called.
Must NOT: Forward an unauthenticated request to the backend; return 200.

---

## S4: Rate limit exceeded → 429, request not forwarded
Input/Given: A client that has exceeded its configured rate limit.
Expected: The gateway returns 429 (Too Many Requests); the request is not forwarded to the backend.
Must NOT: Forward rate-limited requests; return a 200 or 500 instead of 429.

---

## S5: Backend failure → gateway returns 502/503, not a raw error
Input/Given: A routable, authenticated request; the backend service returns an error or is unreachable.
Expected: The gateway returns 502 (Bad Gateway) or 503 (Service Unavailable) to the caller.
Must NOT: Expose raw backend error messages or stack traces to the caller; propagate a 5xx from the backend as-is without translation.
