# Or — Scenarios

Behavioral scenarios that any implementation of or must satisfy.

---

## S1: Both false → false
When both arguments are false, or returns false.

## S2: One true → true
When either argument is true, or returns true.

## S3: Short-circuit — if first arg is true, second is not evaluated
When the first argument is true, the second argument is never evaluated; any side effects in the second argument do not occur.

## S4: or(x, false) ≡ x for all x
Passing false as the second argument is identity — the result equals the first argument for all boolean values of x.

## S5: or(x, true) ≡ true for all x
Passing true as the second argument always produces true, regardless of the first argument.
