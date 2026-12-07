# 065 · auth-system

Level 4 (Systems) · family: Systems · introduced 2026-03-03

## What it is

Complete authentication and authorization system. Identity verification, token management, and permission checking. Composed entirely from Level 3 cells.

## Interface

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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2), [cache](055-cache.md) (level 3), [middleware](056-middleware.md) (level 3), [store](062-store.md) (level 3).

## Used by

[web-service](073-web-service.md) (level 5).

## Rules proved

11 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `aStep_keeps_closed`: A step never reopens a session: a closed one stays closed.
- `auth_revoked_never_acts`: Revoked is for good: once a session is revoked, whatever happens afterwards, it may never act again, and it cannot be refreshed into a new one.
- `auth_expired_never_acts`: A session past its end may not act.
- `auth_refresh_ends_the_old`: Refreshing ends the old session: the old one may never act again, and the new one has the same user and roles and a new end.
- `auth_refuses_by_default`: Refusal by default: a role the permission table does not list may do nothing.
- `auth_locked_out_cannot_log_in`: A locked-out user cannot log in, even with the right password, until the lock ends; nothing is opened and nothing changes.
- `auth_lockout_is_per_user`: `max` wrong passwords in a row lock that user out, and only that user.
- `auth_quiet_period_forgets`: After a quiet period as long as the lockout, earlier wrong passwords are forgotten: the next wrong one counts as the first.
- `auth_counts_while_tried`: While a name is still being tried (the last wrong password is more recent than the lockout is long), every wrong password is counted: nothing is forgotten early.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/auth-system` |
| Python | `implementations/python/level-4/auth-system` |
| Go | `implementations/go/level-4/auth-system` |
| Rust | `implementations/rust/level-4/src/auth_system.rs` |
| lunna | `implementations/lunna/level-4/auth_system.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/auth-system` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/auth_diff.py`, 800 cases.

## Faults found

23 rows in `BUGS.md`: 14 failed the spec as it stood, 7 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 265 to 275, 457, 465, 467, 499, 501, 508 to 512, 646 to 647.

## Spec

`specs/level-4/auth-system/SPEC.md`, `specs/level-4/auth-system/SCENARIOS.md`
