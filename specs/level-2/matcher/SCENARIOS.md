# SCENARIOS: matcher
# ⚠️ HOLDOUT

## S1: First match wins
- const m = matcher().when(x => x > 0, x => "positive").when(x => x < 0, x => "negative").otherwise(x => "zero").build(); m(5) → "positive"

## S2: Second match
- m(-3) → "negative" (using m from S1)

## S3: Otherwise
- m(0) → "zero" (using m from S1)

## S4: No match, no otherwise — throws
- const m = matcher().when(x => false, x => "nope").build(); m(1) → throws MatchError

## S5: Value matching (equality)
- const m = matcher().when("hello", () => "greeting").when("bye", () => "farewell").build(); m("hello") → "greeting"

## S6: Handler receives input
- const m = matcher().when(x => true, x => x * 2).build(); m(5) → 10

## S7: Short-circuits
- let count = 0; const m = matcher().when(x => { count++; return true }, x => "a").when(x => { count++; return true }, x => "b").build(); m(1); count → 1

## S8: Composable in pipe
- pipe(x => x + 1, matcher().when(x => x > 5, x => "big").otherwise(x => "small").build())(5) → "big"

## S9: Immutable builder
- const m1 = matcher().when(x => x > 0, () => "pos"); const m2 = m1.otherwise(() => "other"); m1.build()(0) → throws; m2.build()(0) → "other"

## S10: Complex patterns
- const m = matcher().when(x => Array.isArray(x), x => "array").when(x => typeof x === "string", x => "string").otherwise(x => "other").build(); m([1]) → "array"; m("hi") → "string"; m(42) → "other"
