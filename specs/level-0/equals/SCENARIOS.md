# SCENARIOS: equals
# ⚠️ HOLDOUT

## S1: Same number
- equals(42, 42) → true

## S2: Different numbers
- equals(42, 43) → false

## S3: Same string
- equals("hello", "hello") → true

## S4: null equals null
- equals(null, null) → true

## S5: NaN equals NaN
- equals(NaN, NaN) → true (pragmatic, unlike IEEE 754)

## S6: Different types
- equals(42, "42") → false (no coercion)

## S7: equalsTo curried
- equalsTo(5)(5) → true
- equalsTo(5)(3) → false

## S8: deepEquals — flat objects
- deepEquals({a: 1, b: 2}, {a: 1, b: 2}) → true
- deepEquals({a: 1, b: 2}, {a: 1, b: 3}) → false

## S9: deepEquals — nested
- deepEquals({a: {b: {c: 1}}}, {a: {b: {c: 1}}}) → true
- deepEquals({a: {b: {c: 1}}}, {a: {b: {c: 2}}}) → false

## S10: deepEquals — arrays
- deepEquals([1, 2, 3], [1, 2, 3]) → true
- deepEquals([1, 2, 3], [1, 2]) → false

## S11: deepEquals — circular reference
- a = {}; a.self = a
- b = {}; b.self = b
- deepEquals(a, b) must not infinite loop

## S12: equalsTo composable
- filterBy(equalsTo(0))([0, 1, 0, 2]) → [0, 0]
