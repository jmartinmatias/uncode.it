# Web-Service — Scenarios

Behavioral scenarios that any implementation of web-service must satisfy.

---

## S1: Valid request → correct response with appropriate status code
Input/Given: A well-formed request with valid data to a registered endpoint.
Expected: The service returns a 2xx response with the correct response body.
Must NOT: Return an error for a valid request; return 200 with an error body.

---

## S2: Invalid request body → 400 with validation error
Input/Given: A request with a malformed or schema-invalid body.
Expected: The service returns 400 (Bad Request) with a response body describing the validation error.
Must NOT: Return 500 for a client error; process an invalid request body; return 200.

---

## S3: Unauthorized request → 401 before processing
Input/Given: A request to a protected endpoint with no or invalid authentication credentials.
Expected: The service returns 401 (Unauthorized); the request handler is not executed.
Must NOT: Execute the request handler before checking auth; return 200 for an unauthorized request.

---

## S4: Internal error → 500 with error message; no stack trace exposed to client
Input/Given: A request that triggers an unhandled internal error.
Expected: The service returns 500 with a generic error message; no stack trace or internal details are included in the response.
Must NOT: Expose stack traces, file paths, or internal implementation details in the 500 response; crash the service.

---

## S5: Service handles concurrent requests — one slow request does not block others
Input/Given: Two simultaneous requests — one that takes 5 seconds to process, one that takes 100ms.
Expected: The fast request completes in approximately 100ms regardless of the slow request.
Must NOT: Serialize all requests; block the fast request behind the slow one.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level5.lean` (`ws_*`) on a model; implementations are tested against them.
- **Bring things up in order, and if one fails, take back down what came up, last first.**
- **When you shut down, shut down everything, even past a part that refuses.**
- **Doing it twice is the same as doing it once.**
- **Say "not running" when it is not running, and never "well" while a part is unwell.**
