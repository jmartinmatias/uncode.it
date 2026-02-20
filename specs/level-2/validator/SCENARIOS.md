# SCENARIOS: validator
# ⚠️ HOLDOUT

## S1: All pass
- const v = validator({ check: x => x > 0, message: "positive" }, { check: x => x < 100, message: "under 100" }); v(50).isOk() → true

## S2: One fails
- const v = validator({ check: x => x > 0, message: "must be positive" }); v(-1) → error(["must be positive"])

## S3: Multiple fail — all errors collected
- const v = validator({ check: x => x > 0, message: "positive" }, { check: x => x % 2 === 0, message: "even" }); v(-3) → error(["positive", "even"])

## S4: Does not short-circuit
- let count = 0; const v = validator({ check: x => { count++; return false }, message: "a" }, { check: x => { count++; return false }, message: "b" }); v(1); count → 2

## S5: Dynamic message
- const v = validator({ check: x => x.length > 3, message: x => `"${x}" too short` }); v("ab") → error(['"ab" too short'])

## S6: Empty validator — always ok
- validator()(anything).isOk() → true

## S7: Composing validators
- const v1 = validator({ check: x => x > 0, message: "positive" }); const v2 = validator({ check: x => x < 100, message: "under 100" }); v1.and(v2)(50).isOk() → true; v1.and(v2)(-1) → error(["positive"])

## S8: Object validation
- const v = validator({ check: x => x.name, message: "name required" }, { check: x => x.age > 0, message: "age positive" }); v({ name: "", age: -1 }) → error(["name required", "age positive"])

## S9: Ok returns original input
- const v = validator({ check: x => true, message: "ok" }); v(42).getOrElse(0) → 42

## S10: Async validator
- const v = validatorAsync({ check: async x => x > 0, message: "positive" }); await v(5) → ok(5)
