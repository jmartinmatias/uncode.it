# Api-Client — Scenarios

Behavioral scenarios that any implementation of api-client must satisfy.

---

## S1: Successful request returns response body
Input/Given: A valid endpoint that responds with 2xx and a body.
Expected: Ok(body) returned; body matches the response payload.
Must NOT: Return an error; discard the response body.

---

## S2: HTTP error (4xx/5xx) → Err with status code and body
Input/Given: An endpoint that responds with a 4xx or 5xx status code.
Expected: Err containing the status code and the response body.
Must NOT: Throw an exception; return Ok; swallow the error status silently.

---

## S3: Network failure → Err("network"), not a thrown exception
Input/Given: A request where the network is unavailable or the connection is refused.
Expected: Err("network") or equivalent network-error variant returned.
Must NOT: Throw an uncaught exception; return Ok; hang indefinitely.

---

## S4: Request includes correct headers and method
Input/Given: A request configured with specific headers (e.g., Authorization, Content-Type) and a specific HTTP method (GET, POST, etc.).
Expected: The outgoing request carries exactly those headers and that method.
Must NOT: Override caller-provided headers; default to a different method than specified.

---

## S5: Base URL + path are combined correctly — no double slashes or missing separators
Input/Given: A base URL of "https://api.example.com/v1" and a path of "/users".
Expected: The resolved URL is "https://api.example.com/v1/users".
Must NOT: Produce "https://api.example.com/v1//users" or "https://api.example.com/v1users".
