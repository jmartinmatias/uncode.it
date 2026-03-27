# Router — Scenarios

Behavioral scenarios that any implementation of router must satisfy.

---

## S1: Request matching a route → routed to that handler
Input/Given: A route registered for "/users" with handler H; a request for "/users".
Expected: H is selected (and invoked or returned, per implementation contract).
Must NOT: Select a different handler; return not-found when a match exists.

---

## S2: No route matches → 404/not-found handler or error
Input/Given: No route registered for "/nonexistent"; a request for "/nonexistent".
Expected: The not-found handler is invoked, or a not-found error is returned.
Must NOT: Silently return Ok with no handler; panic or throw an uncaught exception.

---

## S3: Routes matched in registration order — first match wins
Input/Given: Routes registered as ["/users/:id", "/users/me"] in that order; a request for "/users/me".
Expected: "/users/:id" matches first (since it was registered first); "me" is treated as the :id parameter.
Must NOT: Skip the first match and try all routes; match by specificity rather than registration order unless documented otherwise.

---

## S4: Route parameters (e.g. /user/:id) are extracted and available to handler
Input/Given: A route "/user/:id" and a request for "/user/42".
Expected: The handler receives id="42" as a named parameter.
Must NOT: Discard the parameter; pass the raw path string without extraction.

---

## S5: Router does not execute handler — it returns the handler (or executes it, document which)
Input/Given: A registered route and a matching request.
Expected: Behavior is one of: (a) router returns the matched handler without executing it, or (b) router executes the handler and returns its result. Either is valid, but the implementation must document which behavior it provides and be consistent.
Must NOT: Exhibit inconsistent behavior (sometimes returning, sometimes executing).
