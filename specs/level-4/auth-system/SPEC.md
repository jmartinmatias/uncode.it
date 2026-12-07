# SPEC: auth-system

## Purpose
Complete authentication and authorization system. Identity verification, token management, and permission checking. Composed entirely from Level 3 cells.

## Composed From (Level 3)
- `store` — session/token state
- `middleware` — auth interceptor chain
- `cache` — token/session caching
- `api-client` — external identity provider calls
- `state-machine` — auth flow states (unauthenticated → authenticating → authenticated → expired)

## Interface (pseudocode)
```
authSystem(config) → AuthSystem

Config:
  providers: { [name]: ProviderConfig }  (e.g., jwt, oauth, api-key)
  sessionTTL: number
  permissions: { [role]: string[] }      (role → allowed actions)

auth.authenticate(credentials)   → Promise<Result<Session, AuthError>>
auth.authorize(session, action)  → Result<void, ForbiddenError>
auth.refresh(session)            → Promise<Result<Session, AuthError>>
auth.revoke(sessionId)           → void
auth.middleware()                → Middleware  (plug into request chain)
auth.session(token)              → Option<Session>
```

## Behavior
- authenticate validates credentials against configured provider
- Returns session with token, expiry, user info, roles
- authorize checks if session's roles permit the requested action
- refresh extends session without re-authentication
- revoke invalidates a session immediately
- middleware() returns a middleware that extracts token, validates, and attaches session
- Sessions cached for performance, evicted on expiry or revoke
- Failed auth attempts tracked (rate limiting possible via circuit-breaker)
- Supports multiple providers simultaneously (JWT + API key, etc.)
- Stateless tokens (JWT) validated locally; stateful sessions checked against store

## Rules proved (29 Nov 2026)
Proved in Lean (`auth_*` in `proofs/lean/Uncode/Level4.lean`) on a model: users log in at a time
with a right or a wrong password; sessions are numbered as they open, each with the user's roles and
an end; sessions can be revoked or refreshed. Token signatures, API keys and the middleware are
outside the model: a token there is its session's number. The code is tested against these rules.
- **Revoked is for good:** once a session is revoked, whatever happens afterwards, it may never act again, and cannot be refreshed into a new one.
- **A session past its end may not act.**
- **Refreshing ends the old session:** the old one may never act again; the new one has the same user and roles and a new end.
- **Refusal by default:** a role the permission table does not list may do nothing.
- **A locked-out user cannot log in, even with the right password,** until the lock ends.
- **`refresh` reads the session the system stored, never the object handed in** (6 Dec 2026): the user, roles, expiry and, in TypeScript, the refresh token are the stored ones. Until then Python and TypeScript believed the caller's object, so a holder of any session could refresh into one with any roles.
- **Passwords being checked count against the lockout with the failures already seen** (6 Dec 2026, Go and TypeScript), so guesses sent at once are not all tried; only a password login clears a user's count.
- **A token issued elsewhere with the same secret** is one session however often it is shown, ends when the token does, must say when it expires, and stays revoked once revoked (6 Dec 2026, Go and TypeScript).
- **Expired sessions are dropped** every 256 sessions opened (6 Dec 2026); until then a session went only when that same session was asked for again.
- **The lockout is per user:** `max` wrong passwords in a row lock that user out, and only that user.
- **A quiet period as long as the lockout forgets a name's wrong passwords** (decided 30 Nov 2026;
  `auth_quiet_period_forgets`, `auth_counts_while_tried`): the next wrong one counts as the first.
  While a name is still being tried, every wrong password is counted. Until then a count was kept
  for ever for every name ever tried, a real one or not, so the table grew without end and anyone
  could make it grow. Every 1024 wrong passwords the code drops the names that no longer count.

### The code against the definition itself (29 Nov 2026)
`scripts/auth_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/AuthDiff.lean`), beside the auth system in Python, TypeScript and Go, on one
clock: logins with right and wrong passwords, revokes, refreshes, and questions "may session k read
/ write now?" about sessions that are open, revoked, refreshed or past their end, with and without a
permission table. Every answer must agree. In the test suite: 800 cases, all three agree. The code
as it was before this round could not be run this way (no clock in Python or Go); its faults were
reproduced one by one. Five faults planted in the Python auth system were caught: `authorize`
believing the object (47 of 800 disagreed), refresh leaving the old session open (21), a lockout for
everyone (67), the count kept after a lockout (52), an empty table allowing all (35).

### Fixed (29 Nov 2026, reproduced before the fix)
- **Python and TypeScript: a revoked session could still act.**
- **Go and TypeScript: revoking did not stop the token** (Go gave a fresh session from it).
- **TypeScript: a revoked session could be refreshed, and an old one refreshed again and again.**
- **TypeScript: with no permission table every action was allowed.**
- **All three: `authorize` believed the roles written on the session object.**
- **TypeScript: five wrong passwords from anyone locked every user out. Go: wrong passwords were not counted.**

### Choices made where this spec was silent (29 Nov 2026)
- **A token this system issued names its session (`sid`, `session_id`)** and is good only while that session is open; a JWT without one, issued elsewhere with the same secret, is kept as a session of its own until its own end.
- **Failed logins are counted per user;** the count starts again after a lockout; API-key failures are not counted.
- **A login with an unknown name takes as long as a wrong password** (Python, Go).
- **Clocks:** `now` in Python (seconds) and TypeScript (ms), `WithClock` in Go (added).
- Existing tests changed: two in TypeScript (rows 268, 269).
- **With no secret given, a random one is made at start** (Python, Go; TypeScript requires one), so tokens are good only for that process. Until 29 Nov 2026 it was the fixed text `default-secret-change-me` (row 274).
- **Go keeps passwords only as salted PBKDF2-HMAC-SHA256 hashes** (row 275), as Python did.

### A session id cannot be guessed (7 Dec 2026)
- **A session id is at least 128 bits from the operating system's secure random source**, and no two sessions get the same one. The id is all that stands between a stranger and a session, so a source that can be predicted will not do. With no randomness to be had, no session is made: the system stops with an error.
- What each language uses: Python `secrets.token_hex(16)`, TypeScript `crypto.randomBytes(16)`, Go `crypto/rand` read in full.
- Until this date the spec did not say it. Python used `uuid4` (122 random bits, random in CPython today but not promised to come from the secure source). Go did not look at a failed read of the source, and the id was then sixteen zero bytes, the same for every session (rows 646, 647). TypeScript kept the rule already.
- Tested in each language: 2000 ids, each of 16 bytes or more, none twice; Python also checks that each was asked of `secrets`; Go also checks that no id is made when the source fails. Not proved: no proof can show that bytes are unpredictable.

### The holdout scenarios against the code (29 Nov 2026)
Run against TypeScript: authenticate, authorize, revoke and expiry behave as S1-S6 and S8 say.
- S7 (refresh) works only when the JWT provider sets `refreshTtlMs`; without it a session has no
  refresh token and `refresh` says so.
- `session(token)` gives the session or null in TypeScript, where this file says an Option.
Not changed.
