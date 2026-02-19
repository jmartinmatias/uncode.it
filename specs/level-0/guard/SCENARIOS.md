# SCENARIOS: guard
# ⚠️ HOLDOUT

## S1: All conditions pass
- conditions: [x > 0, x < 100], input: 50
- Expected: { ok: true, value: 50 }

## S2: One condition fails
- conditions: [x > 0, x < 10], input: 50
- Expected: { ok: false, errors: ["Must be less than 10"] }

## S3: Multiple conditions fail
- conditions: [x > 0, x < 10, x is even], input: -3
- Expected: { ok: false, errors: [...all three messages...] }

## S4: Empty conditions (everything passes)
- conditions: [], input: anything
- Expected: { ok: true, value: input }

## S5: Does not short-circuit
- All conditions must be evaluated even after first failure
- errors array must contain ALL failed messages

## S6: Preserves input reference
- Input object must be identical (===) in result.value

## S7: String validation
- conditions: [length > 0, length < 255, matches regex]
- input: ""
- Expected: { ok: false, errors: ["Must not be empty"] }

## S8: Null/undefined input
- conditions: [is not null]
- input: null
- Expected: { ok: false, errors: ["Must not be null"] }

## S9: Composable — guard result feeds into ifThen
- guard(conditions)(input) → ifThen(r => r.ok, r => process(r.value), r => handleErrors(r.errors))

## S10: Type narrowing
- After ok: true check, TypeScript should know value exists and is T
