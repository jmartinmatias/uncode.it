# Constant — Scenarios

Behavioral scenarios that any implementation of constant must satisfy.

---

## S1: constant(x)(y) ≡ x for any y
The returned function always produces x regardless of what argument it receives.

## S2: constant(x)(y) ≡ constant(x)(z) for any y, z
All invocations of the returned function yield the same value, independent of their argument.

## S3: constant is not identity — the argument to the returned function is ignored
Unlike identity, constant discards its inner argument entirely; the captured x is what is returned.

## S4: constant(null)(42) ≡ null
constant correctly captures null and returns it even when passed a non-null argument.

## S5: The returned function can be called any number of times, always returning x
Repeated calls do not mutate state; x is returned consistently on every invocation.
