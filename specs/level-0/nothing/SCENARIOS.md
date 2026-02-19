# SCENARIOS: nothing
# ⚠️ HOLDOUT

## S1: isNothing true
- isNothing(nothing) → true

## S2: isNothing false — number
- isNothing(0) → false

## S3: isNothing false — empty string
- isNothing("") → false

## S4: isNothing false — false
- isNothing(false) → false

## S5: isNothing false — object
- isNothing({}) → false

## S6: withDefault — nothing case
- withDefault(nothing, 42) → 42

## S7: withDefault — value present
- withDefault(5, 42) → 5

## S8: withDefault — false is a value
- withDefault(false, true) → false (not true!)

## S9: Equality
- equals(nothing, nothing) → true

## S10: Pair with nothing
- pair(1, nothing) is valid
- second(pair(1, nothing)) → nothing
- isNothing(second(pair(1, nothing))) → true

## S11: Nothing is idempotent
- withDefault(withDefault(nothing, nothing), 42) → 42
