# And — Scenarios

Behavioral scenarios that any implementation of and must satisfy.

---

## S1: Both true → true
When both arguments are true, and returns true.

## S2: One false → false
When either argument is false, and returns false.

## S3: Both false → false
When both arguments are false, and returns false.

## S4: Short-circuit — if first arg is false, second is not evaluated
When the first argument is false, the second argument is never evaluated; any side effects in the second argument do not occur.

## S5: and(x, true) ≡ x for all x
Passing true as the second argument is identity — the result equals the first argument for all boolean values of x.
