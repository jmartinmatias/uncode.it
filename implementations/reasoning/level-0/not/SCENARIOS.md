# Not — Scenarios

Behavioral scenarios that any implementation of not must satisfy.

---

## S1: not(true) → false
Negating true produces false.

## S2: not(false) → true
Negating false produces true.

## S3: Double negation — not(not(x)) ≡ x
Applying not twice returns the original value for all boolean x.

## S4: not is total — works on all boolean values, no exceptions
not must not throw or error on any valid boolean input.

## S5: De Morgan — not(and(a,b)) ≡ or(not(a), not(b))
not distributes over and according to De Morgan's law; implementations must be consistent with this equivalence.
