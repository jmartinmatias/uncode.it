# Auth-System — Scenarios

Behavioral scenarios that any implementation of auth-system must satisfy.

---

## S1: Valid credentials → authenticated session token issued
Input/Given: Correct username and password (or equivalent credentials).
Expected: Ok(token) returned; the token is usable for subsequent authenticated requests.
Must NOT: Return Err for valid credentials; return a token that is immediately invalid.

---

## S2: Invalid credentials → auth failure, no token
Input/Given: Incorrect password or unknown username.
Expected: Err("auth_failed") or equivalent; no token issued.
Must NOT: Issue a token for invalid credentials; reveal whether the username exists (timing or message).

---

## S3: Expired token → re-authentication required
Input/Given: A token that was valid but has passed its expiry time.
Expected: Auth check returns Err("token_expired") or equivalent; access is denied.
Must NOT: Accept an expired token; silently renew the token without re-authentication.

---

## S4: Revoked token → auth failure even if not expired
Input/Given: A token that has been explicitly revoked but has not yet reached its expiry time.
Expected: Auth check returns Err("token_revoked") or equivalent; access is denied.
Must NOT: Accept a revoked token because it has not expired; require expiry for denial.

---

## S5: Auth checks are performed before any protected resource is accessed
Input/Given: A request to a protected resource with no token or an invalid token.
Expected: The resource handler is never invoked; auth check short-circuits the request.
Must NOT: Execute any part of the resource handler before completing auth verification.
