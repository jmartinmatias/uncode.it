# SCENARIOS: or
# ⚠️ HOLDOUT

## S1: Both true
- or(true, true) → true

## S2: First true
- or(true, false) → true

## S3: Second true
- or(false, true) → true

## S4: Both false
- or(false, false) → false

## S5: Short-circuit
- or(true, sideEffectFn) — sideEffectFn must NOT be called

## S6: orFn basic
- orFn(x => x > 10, x => x < 0)(15) → true
- orFn(x => x > 10, x => x < 0)(5) → false

## S7: orAll — one true
- orAll(x => x > 100, x => x < 0, x => x === 5)(5) → true

## S8: orAll — none true
- orAll(x => x > 100, x => x < 0)(5) → false

## S9: orAll — empty
- orAll()(anything) → false

## S10: orAll — short-circuits
- orAll(x => true, sideEffectFn)(5) — sideEffectFn must NOT be called

## S11: DeMorgan's law
- notFn(andFn(p1, p2))(x) ≡ orFn(notFn(p1), notFn(p2))(x)
