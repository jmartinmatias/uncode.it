# SCENARIOS: flip
# ⚠️ HOLDOUT

## S1: Basic flip
- subtract = (a, b) → a - b
- flip(subtract)(10, 3) → -7 (was 7)

## S2: Double flip = identity
- flip(flip(subtract))(10, 3) → 7 (restored)

## S3: String operation
- prepend = (prefix, str) → prefix + str
- flip(prepend)("world", "hello ") → "hello world"

## S4: With curry
- flip(curry(subtract))(3)(10) → 7 (10-3, args flipped)

## S5: Flip comparison
- flip(compare)(1, 2) → 1 (was -1, now reversed)

## S6: Composable
- Works within compose/pipe chains
