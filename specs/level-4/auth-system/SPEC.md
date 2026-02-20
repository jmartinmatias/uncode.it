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
