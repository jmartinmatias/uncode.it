# SCENARIOS: auth-system
# ⚠️ HOLDOUT

## S1: Successful authentication
- const auth = authSystem({ providers: { jwt: { secret: "test" } } }); const r = await auth.authenticate({ username: "JL", password: "correct" }); r.isOk() → true; r.getOrElse(null).token is a string

## S2: Failed authentication
- const r = await auth.authenticate({ username: "JL", password: "wrong" }); r.isError() → true

## S3: Authorize allowed action
- const session = (await auth.authenticate(validCreds)).getOrElse(null); auth.authorize(session, "read:data").isOk() → true

## S4: Authorize denied action
- auth.authorize(session, "admin:delete").isError() → true (if role doesn't permit)

## S5: Session from token
- auth.session(session.token) → some(session)

## S6: Expired session
- // After session TTL expires: auth.session(expiredToken) → none()

## S7: Refresh session
- const newSession = await auth.refresh(session); newSession.isOk() → true; newSession.getOrElse(null).expiry > session.expiry
- (Note added 30 Nov 2026: in TypeScript a session can be refreshed only when its provider sets `refreshTtlMs`; without it there is no refresh token and `refresh` says so. `session(token)` gives the session or null there, not an Option.)

## S8: Revoke session
- auth.revoke(session.id); auth.session(session.token) → none()

## S9: Middleware integration
- const mw = auth.middleware(); // valid token → request proceeds with session attached // invalid token → short-circuits with 401

## S10: Rate limiting on failed attempts
- for (let i = 0; i < 10; i++) await auth.authenticate({ username: "x", password: "wrong" }); // subsequent attempts rate-limited or blocked

## S11: Multiple providers
- const auth = authSystem({ providers: { jwt: { secret: "s" }, apiKey: { keys: ["key123"] } } }); (await auth.authenticate({ apiKey: "key123" })).isOk() → true
