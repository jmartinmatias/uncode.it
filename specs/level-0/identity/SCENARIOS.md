# SCENARIOS: identity
# ⚠️ HOLDOUT

## S1: Number
- identity(42) → 42

## S2: String
- identity("hello") → "hello"

## S3: Boolean
- identity(true) → true

## S4: Null/nil
- identity(null) → null

## S5: Object/struct
- obj = {a: 1, b: 2}
- identity(obj) → same reference (not a copy)

## S6: Array/list
- identity([1, 2, 3]) → same reference

## S7: Function
- f = x → x + 1
- identity(f) → f (same function)

## S8: Nested
- identity(identity) → identity

## S9: Composition left-identity
- compose(identity, f)(x) ≡ f(x) for any f, any x

## S10: Composition right-identity
- compose(f, identity)(x) ≡ f(x) for any f, any x
