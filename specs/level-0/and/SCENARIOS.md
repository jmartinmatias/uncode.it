# SCENARIOS: and
# ⚠️ HOLDOUT

## S1: Both true
- and(true, true) → true

## S2: First false
- and(false, true) → false

## S3: Second false
- and(true, false) → false

## S4: Both false
- and(false, false) → false

## S5: Short-circuit
- and(false, sideEffectFn) — sideEffectFn must NOT be called

## S6: andFn basic
- andFn(x => x > 0, x => x < 10)(5) → true
- andFn(x => x > 0, x => x < 10)(15) → false

## S7: andAll — all true
- andAll(x => x > 0, x => x < 100, x => x % 2 === 0)(42) → true

## S8: andAll — one false
- andAll(x => x > 0, x => x < 10, x => x % 2 === 0)(42) → false (>10)

## S9: andAll — empty
- andAll()(anything) → true (vacuous truth)

## S10: andAll — short-circuits
- andAll(x => false, sideEffectFn)(5) — sideEffectFn must NOT be called

## S11: Composable
- andFn used as predicate in if-then, select, guard
