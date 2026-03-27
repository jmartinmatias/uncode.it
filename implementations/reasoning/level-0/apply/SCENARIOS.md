# Apply — Scenarios

Behavioral scenarios that any implementation of apply must satisfy.

---

## S1: apply(f)(x) ≡ f(x)
apply with a single-argument function is equivalent to calling f directly with x.

## S2: apply(identity)(42) ≡ 42
apply composes correctly with identity; the value passes through unchanged.

## S3: apply enables passing function application as a value
apply lifts the act of calling a function into a first-class value that can be stored, passed, or composed.

## S4: apply(f)(x) ≡ apply(f)(x) — pure, no side effects beyond what f produces
apply itself introduces no side effects; only the side effects of f, if any, are observable.

## S5: apply does not curry — apply(f)(a, b) ≡ f(a, b) for multi-arg f
apply passes all provided arguments through to f without partial application or currying.
