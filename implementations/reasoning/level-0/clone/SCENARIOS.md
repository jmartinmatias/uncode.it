# Clone — Scenarios

Behavioral scenarios that any implementation of clone must satisfy.

---

## S1: Clone returns a value equal to the original
clone(x) produces a value that compares equal to x under the relevant equality relation.

## S2: Clone returns a different reference (not the same object)
For non-primitive values, clone(x) !== x; the result is a distinct object in memory.

## S3: Modifying the clone does not affect the original
Mutations applied to clone(x) leave the original x unchanged.

## S4: Modifying the original after cloning does not affect the clone
Mutations applied to x after clone(x) was called leave the clone unchanged.

## S5: Clone of a primitive value (number, string) returns the same value
For primitives where reference identity is not meaningful, clone returns the value itself.
