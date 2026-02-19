# SCENARIOS: constant
# ⚠️ HOLDOUT

## S1: Returns value, no argument
- constant(42)() → 42

## S2: Ignores argument
- constant(42)("anything") → 42
- constant(42)(999) → 42

## S3: String value
- constant("fixed")() → "fixed"

## S4: Null value
- constant(null)("input") → null

## S5: Object — same reference
- obj = {a: 1}
- fn = constant(obj)
- fn() === obj (same reference, not copy)

## S6: Function as value
- f = x → x + 1
- constant(f)() → f

## S7: Called multiple times, same result
- fn = constant(42)
- fn() → 42, fn() → 42, fn() → 42

## S8: Composable
- compose(constant(42), identity)() → 42
