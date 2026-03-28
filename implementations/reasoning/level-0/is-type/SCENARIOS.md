# Is-Type — Scenarios

Behavioral scenarios that any implementation of is-type must satisfy.

---

## S1: is-type("number")(42) → true
A numeric value is correctly identified as type "number".

## S2: is-type("string")(42) → false
A value that does not match the specified type returns false.

## S3: is-type("null")(null) → true (null is its own type)
null is recognized as its own distinct type, not as "object".

## S4: is-type("object")(null) → false (null must NOT be treated as object)
The typeof null === "object" pitfall is explicitly corrected; null does not satisfy the "object" type check.

## S5: is-type("array")([])) → true (arrays are distinct from plain objects)
Arrays are recognized as a dedicated type separate from plain objects.

## S6: is-type returns a boolean — never throws on any input
is-type is total; it returns false (not an exception) for any input, no matter how unusual.
