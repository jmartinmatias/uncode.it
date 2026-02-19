# SCENARIOS: not
# ⚠️ HOLDOUT

## S1: not true
- not(true) → false

## S2: not false
- not(false) → true

## S3: notFn basic
- isPositive = x → x > 0
- notFn(isPositive)(5) → false
- notFn(isPositive)(-3) → true

## S4: Double negation
- notFn(notFn(isPositive))(5) → true (same as isPositive)

## S5: notFn preserves input type
- isLong = s → s.length > 3
- notFn(isLong)("hi") → true
- notFn(isLong)("hello") → false

## S6: Composable with other primitives
- notFn can wrap any predicate used in if-then, select, guard, filterBy

## S7: Truthy/falsy handling (language-dependent)
- In loosely typed languages: not(0) → true, not(1) → false
- In strictly typed languages: only accepts boolean
- Implementation must be idiomatic to the target language
