# Compare — Scenarios

Behavioral scenarios that any implementation of compare must satisfy.

---

## S1: a < b → negative result
When a is less than b, compare returns a negative number.

## S2: a > b → positive result
When a is greater than b, compare returns a positive number.

## S3: a ≡ b → zero
When a and b are equal, compare returns exactly zero.

## S4: Consistent with equals — compare(a,b)===0 iff equals(a,b)===true
The zero result of compare must align with the equality relation defined by equals for the same type.

## S5: Transitive — if compare(a,b)<0 and compare(b,c)<0 then compare(a,c)<0
The ordering is transitive; implementations that violate transitivity cannot be used safely in sorting.
