# SCENARIOS: pipe
# ⚠️ HOLDOUT

## S1: Two functions
- pipe(x => x + 1, x => x * 2)(5) → 12

## S2: Three functions
- pipe(x => x.toString(), s => s.length, n => n > 2)(1234) → true

## S3: Single function
- pipe(x => x * 2)(5) → 10

## S4: Empty pipe (identity)
- pipe()(5) → 5

## S5: Type flows through chain
- pipe(n => n.toString(), s => s.length): (number) => number
- TypeScript must infer correctly

## S6: Functions with different types at each stage
- pipe(n => ({ value: n }), obj => obj.value > 0, b => b ? "yes" : "no")(5) → "yes"

## S7: Does not execute eagerly
- const fn = pipe(sideEffect1, sideEffect2)
- Neither side effect should run until fn is called

## S8: Left-to-right (not right-to-left)
- pipe(x => x + "A", x => x + "B")("") → "AB" (not "BA")

## S9: Async pipe
- pipeAsync(async x => x + 1, async x => x * 2)(5) → Promise<12>

## S10: Mixed sync/async in pipeAsync
- pipeAsync(x => x + 1, async x => x * 2)(5) → Promise<12>

## S11: Error propagation in pipe
- If fn[1] throws, fn[2] should not execute, error propagates

## S12: Large chain (8 functions)
- pipe(f1, f2, f3, f4, f5, f6, f7, f8) should work correctly

## S13: Pipes join end to end
- pipe(pipe(f, g), pipe(h))(x) and pipe(f, g, h)(x)
- Expected: the same value

## S14: A plain function that returns a promise is waited for (async variant)
- pipeAsync(x => promise of x + 1, x => x * 2)(1)
- Expected: 4
