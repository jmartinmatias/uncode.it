# Noop — Scenarios

Behavioral scenarios that any implementation of noop must satisfy.

---

## S1: noop() returns undefined/void
Calling noop with no arguments returns undefined (or the language equivalent of no value).

## S2: noop can be called any number of times with any arguments — no error
noop is unconditionally safe to invoke; it never throws regardless of call count or argument shape.

## S3: noop has no side effects
Calling noop produces no observable changes to state, I/O, or the environment.

## S4: noop is a valid function — it can be passed as a callback
noop satisfies any interface expecting a callable; it can be used as a placeholder callback or event handler.

## S5: noop() ≡ noop(1, 2, 3) — arguments are ignored
All arguments passed to noop are silently discarded; the return value is the same regardless of what is passed.
