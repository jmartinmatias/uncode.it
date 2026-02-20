# SCENARIOS: tap
# ⚠️ HOLDOUT

## S1: Returns original value
- tap(x => console.log(x))(42) → 42

## S2: Fn return value is ignored
- tap(x => x * 100)(42) → 42 (not 4200)

## S3: Side effect executes
- let log = []; tap(x => log.push(x))(42); log → [42]

## S4: Works in pipe
- let log = []; pipe(x => x + 1, tap(x => log.push(x)), x => x * 2)(5) → 12; log → [6]

## S5: Fn throws — tap throws
- tap(x => { throw "boom" })(42) → throws "boom"

## S6: Called exactly once
- let count = 0; tap(x => count++)(42); count → 1

## S7: Works with objects (no mutation downstream)
- const obj = { a: 1 }; tap(x => x.b = 2)(obj) → { a: 1 } (returns original reference — but mutation by fn is fn's responsibility, tap doesn't clone)
- Note: tap returns the same reference. If fn mutates the object, the mutation is visible. tap's contract is "returns the value" not "protects from mutation."

## S8: Async tap
- let log = []; await tapAsync(async x => log.push(x))(42) → 42; log → [42]

## S9: Null/undefined pass through
- tap(x => {})(null) → null
- tap(x => {})(undefined) → undefined

## S10: Chained taps
- let a = [], b = []; pipe(tap(x => a.push(x)), tap(x => b.push(x)))(42); a → [42]; b → [42]
