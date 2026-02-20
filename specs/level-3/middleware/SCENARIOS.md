# SCENARIOS: middleware
# ⚠️ HOLDOUT

## S1: Pass through
- const m = middleware.compose(async (input, next) => next(input), async (input) => input * 2); (await m.run(5)).getOrElse(0) → 10

## S2: Modify input before next
- const m = middleware.compose(async (input, next) => next(input + 1), async (input) => input * 2); (await m.run(5)).getOrElse(0) → 12

## S3: Modify output after next
- const m = middleware.compose(async (input, next) => { const out = await next(input); return out + 100 }, async (input) => input * 2); (await m.run(5)).getOrElse(0) → 110

## S4: Short-circuit (don't call next)
- const m = middleware.compose(async (input, next) => "blocked", async (input) => "should not reach"); (await m.run(5)).getOrElse("") → "blocked"

## S5: Three layers — onion order
- let order = []; const m = middleware.compose(async (i, next) => { order.push("a-before"); const r = await next(i); order.push("a-after"); return r }, async (i, next) => { order.push("b-before"); const r = await next(i); order.push("b-after"); return r }, async (i) => { order.push("handler"); return i }); await m.run(1); order → ["a-before", "b-before", "handler", "b-after", "a-after"]

## S6: Error stops chain
- const m = middleware.compose(async (i, next) => { throw "fail" }, async (i) => i); (await m.run(1)).isError() → true

## S7: use() appends
- const m = middleware(async (i, next) => next(i + 1)).use(async (i) => i * 2); (await m.run(5)).getOrElse(0) → 12

## S8: Auth middleware pattern
- const auth = async (input, next) => input.token === "valid" ? next(input) : "unauthorized"; const handler = async (input) => `hello ${input.user}`; const m = middleware.compose(auth, handler); (await m.run({ token: "valid", user: "JL" })).getOrElse("") → "hello JL"; (await m.run({ token: "bad", user: "X" })).getOrElse("") → "unauthorized"

## S9: Logging middleware pattern
- let logs = []; const logger = async (input, next) => { logs.push(`in: ${input}`); const r = await next(input); logs.push(`out: ${r}`); return r }; const m = middleware.compose(logger, async i => i * 2); await m.run(5); logs → ["in: 5", "out: 10"]

## S10: Composable — chains are middleware
- const chain1 = middleware.compose(async (i, n) => n(i + 1)); const chain2 = middleware.compose(async (i, n) => n(i * 2)); const combined = middleware.compose(chain1, chain2, async i => i); (await combined.run(5)).getOrElse(0) → 12
