# SCENARIOS: try-catch
# ⚠️ HOLDOUT

## S1: Successful execution passes through
- tryCatch(x => x * 2, (e, x) => 0)(5) → 10

## S2: Error triggers handler
- tryCatch(x => { throw new Error("boom") }, (e, x) => -1)(5) → -1

## S3: Handler receives original input
- tryCatch(x => { throw new Error("fail") }, (e, x) => x + 100)(5) → 105

## S4: Handler receives the error
- tryCatch(x => { throw new Error("specific") }, (e, x) => e.message)("input") → "specific"

## S5: Handler that also throws propagates
- tryCatch(x => { throw "A" }, (e, x) => { throw "B" })(1) → throws "B"

## S6: Composable in pipe
- pipe(x => x + 1, tryCatch(x => JSON.parse(x), (e, x) => null))(5) → null (because "6" parses but let's test with invalid)
- pipe(tryCatch(JSON.parse, (e, x) => ({})))("{invalid}") → {}

## S7: Async variant — success
- tryCatchAsync(async x => x * 2, async (e, x) => 0)(5) → Promise<10>

## S8: Async variant — failure triggers handler
- tryCatchAsync(async x => { throw "fail" }, async (e, x) => 42)(1) → Promise<42>

## S9: Does not swallow — no handler means error propagates
- tryCatch(x => { throw "oops" })(1) → throws "oops" (if handler not provided)

## S10: Non-Error throws (strings, objects)
- tryCatch(x => { throw "string error" }, (e, x) => e)(1) → "string error"
- tryCatch(x => { throw { code: 404 } }, (e, x) => e.code)(1) → 404

## S11: Null/undefined return from fn is NOT an error
- tryCatch(x => null, (e, x) => "caught")(1) → null
- tryCatch(x => undefined, (e, x) => "caught")(1) → undefined

## S12: The handler runs exactly once on failure and never on success
- count the handler's calls over one failing and one succeeding call
- Expected: 1, then still 1

## S13: A handler that passes the error on changes nothing
- handler rethrows/returns the same error
- Expected: the original error comes out

## S14: A plain function that returns a promise is waited for (async variant)
- fn: a plain function returning a promise/coroutine that fails; handler: a plain function returning a promise/coroutine with "handled"
- Expected: "handled" (not an un-run promise, and not an unhandled failure)
