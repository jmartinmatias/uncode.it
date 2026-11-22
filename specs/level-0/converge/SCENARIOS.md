# SCENARIOS: converge
# ⚠️ HOLDOUT

## S1: Two views of one value
- converge((a, b) → a / b, sum, length)([2, 4, 6]) → 4

## S2: Side by side into a pair
- converge(pair, x → x + 1, x → x * 2)(5) → pair(6, 10)

## S3: The S form
- converge((x, y) → x + y, identity, x → x * 10)(3) → 33

## S4: Each branch runs once
- with counting f and g, one call of the converged function calls f once and g once

## S5: Lazy
- building converge(combine, f, g) calls nothing

## S6: Errors propagate
- if g throws, the converged function throws the same error
