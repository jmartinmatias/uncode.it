# SCENARIOS: fallback
# ⚠️ HOLDOUT

## S1: First succeeds — others don't run
- fallback(x => x * 2, x => x * 3)(5) → 10

## S2: First fails, second succeeds
- fallback(x => { throw "nope" }, x => x * 3)(5) → 15

## S3: First two fail, third succeeds
- fallback(x => { throw "A" }, x => { throw "B" }, x => "C")(1) → "C"

## S4: All fail — throws last error
- fallback(x => { throw "A" }, x => { throw "B" })(1) → throws "B"

## S5: Each receives same original input
- let calls = []; fallback(x => { calls.push(x); throw "A" }, x => { calls.push(x); return x })(42)
- calls → [42, 42]

## S6: Side effects — only runs until success
- let count = 0; fallback(x => { count++; throw "A" }, x => { count++; return x }, x => { count++; return x })(1)
- count → 2

## S7: Single function — equivalent to direct call
- fallback(x => x + 1)(5) → 6

## S8: Single function that throws — propagates
- fallback(x => { throw "only" })(1) → throws "only"

## S9: Empty fallback — TypeError
- fallback()(1) → throws TypeError

## S10: Async variant
- fallbackAsync(async x => { throw "A" }, async x => x * 2)(5) → Promise<12>
- Note: 5 * 2 = 10, not 12. Let me correct: → Promise<10>

## S11: Composable in pipe
- pipe(x => x + 1, fallback(JSON.parse, x => ({})))("not json") → {}

## S12: Different return types across fallbacks
- fallback(x => { throw "A" }, x => 42, x => "hello")(1) → 42
