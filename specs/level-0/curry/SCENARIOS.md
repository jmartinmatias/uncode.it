# SCENARIOS: curry
# ⚠️ HOLDOUT

## S1: Basic — three args one at a time
- const add3 = curry((a, b, c) => a + b + c); add3(1)(2)(3) → 6

## S2: Partial groups
- const add3 = curry((a, b, c) => a + b + c); add3(1, 2)(3) → 6

## S3: All at once (same as original)
- const add3 = curry((a, b, c) => a + b + c); add3(1, 2, 3) → 6

## S4: Two-arg function
- const add = curry((a, b) => a + b); add(1)(2) → 3

## S5: Unary — returns as-is
- const double = curry(x => x * 2); double(5) → 10

## S6: Nullary — executes immediately
- curry(() => 42) → 42

## S7: Intermediate steps are reusable
- const add = curry((a, b) => a + b); const add10 = add(10); add10(5) → 15; add10(20) → 30

## S8: Works with map (point-free)
- const multiply = curry((a, b) => a * b); [1, 2, 3].map(multiply(2)) → [2, 4, 6]

## S9: Preserves remaining arity
- const add3 = curry((a, b, c) => a + b + c); add3(1).length → 2; add3(1, 2).length → 1

## S10: Extra arguments ignored
- const add = curry((a, b) => a + b); add(1, 2, 999) → 3

## S11: Does not mutate original
- const fn = (a, b) => a + b; curry(fn); fn(1, 2) → 3

## S12: Nested curry
- const fn = curry((a, b, c, d) => a + b + c + d); fn(1)(2)(3)(4) → 10; fn(1, 2)(3, 4) → 10; fn(1)(2, 3)(4) → 10
