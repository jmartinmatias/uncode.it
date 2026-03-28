# Middleware — Scenarios

Behavioral scenarios that any implementation of middleware must satisfy.

---

## S1: Middleware calls next() to pass request downstream
Input/Given: A middleware that calls next(); a downstream handler that returns a response.
Expected: The downstream handler is called; its response is returned to the caller.
Must NOT: Silently discard the downstream response; call next() more than once.

---

## S2: Middleware that does not call next() short-circuits the chain
Input/Given: A middleware that returns a response without calling next().
Expected: The chain stops at that middleware; downstream handlers are never called; the middleware's own response is returned.
Must NOT: Invoke any handler registered after the short-circuiting middleware.

---

## S3: Middleware can modify request before next() and response after
Input/Given: A middleware that mutates a property on the request before calling next() and transforms the response after.
Expected: The downstream handler sees the modified request; the caller receives the transformed response.
Must NOT: Apply the response transformation before next() returns; apply the request mutation after next() is called.

---

## S4: Multiple middleware execute in registration order
Input/Given: Three middleware registered as [A, B, C].
Expected: A executes first, then B, then C before the handler; on the way back, C resolves first, then B, then A.
Must NOT: Execute in reverse order; skip any registered middleware.

---

## S5: Error thrown in middleware propagates to error handler, not silently swallowed
Input/Given: A middleware that throws an error; an error handler registered in the chain.
Expected: The error handler receives the error; an appropriate error response is returned.
Must NOT: Swallow the error silently; crash the process; return a success response when an error was thrown.
