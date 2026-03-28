# Equals — Scenarios

Behavioral scenarios that any implementation of equals must satisfy.

---

## S1: Same value → true
equals(x, x) returns true when both arguments are the same value.

## S2: Different values → false
equals(a, b) returns false when a and b are distinct values.

## S3: Reflexive — equals(x, x) ≡ true
Every value is equal to itself; this holds for all types including objects and arrays.

## S4: Symmetric — equals(a, b) ≡ equals(b, a)
The order of arguments does not affect the result.

## S5: NaN — equals(NaN, NaN) behavior must be documented
Either equals(NaN, NaN) always returns false (IEEE 754) or always returns true (identity), but the behavior must be consistent and explicitly documented.

## S6: Reference vs value — for objects, document whether structural or reference equality is used
Implementations must clearly state whether equals performs deep structural comparison or reference identity comparison for objects and arrays.
