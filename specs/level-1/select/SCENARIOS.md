# SCENARIOS: select
# ⚠️ HOLDOUT

## S1: First match wins
- cases: [when: x>10 then "big", when: x>5 then "medium", when: x>0 then "small"]
- input: 7
- Expected: "medium" (not "small", first match wins)

## S2: No match, with default
- cases: [when: x>100 then "huge"], default: () => "unknown"
- input: 5
- Expected: "unknown"

## S3: No match, no default
- cases: [when: x>100 then "huge"]
- input: 5
- Expected: undefined

## S4: Empty cases array
- cases: [], default: () => "fallback"
- input: anything
- Expected: "fallback"

## S5: Short-circuit — later predicates not evaluated
- cases: [when: () => true then "first", when: sideEffectFn then "second"]
- sideEffectFn should NOT be called

## S6: Type preservation
- cases return different subtypes of R
- TypeScript union type must be correctly inferred

## S7: Complex objects as input
- input: { status: "error", code: 404 }
- cases match on status and code combinations

## S8: Single case — degenerates to ifThen
- cases: [when: x>0 then "positive"]
- input: 5 → "positive", input: -1 → undefined

## S9: Predicate receives exact input reference
- Input object identity must be preserved through to `then` branch

## S10: Composable with pipe
- select(...)(input) output can feed into another select or ifThen
