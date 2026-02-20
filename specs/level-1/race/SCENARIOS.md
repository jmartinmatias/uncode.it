# SCENARIOS: race
# ⚠️ HOLDOUT

## S1: Fastest wins
- await race(x => delay(100).then(() => "slow"), x => delay(10).then(() => "fast"))(1) → "fast"

## S2: All receive same input
- let inputs = []; await race(x => { inputs.push(x); return delay(10).then(() => "a") }, x => { inputs.push(x); return delay(20).then(() => "b") })(42); inputs → [42, 42]

## S3: First to reject — race rejects
- await race(x => delay(10).then(() => { throw "fail" }), x => delay(100).then(() => "ok"))(1) → rejects "fail"

## S4: Single function
- await race(async x => x * 2)(5) → 10

## S5: Empty race — TypeError
- race()(1) → rejects TypeError

## S6: Losers continue (not cancelled)
- let finished = []; await race(async x => { await delay(10); finished.push("fast"); return "fast" }, async x => { await delay(100); finished.push("slow"); return "slow" })(1); await delay(150); finished → ["fast", "slow"]

## S7: race.settled — ignores rejections, waits for first success
- await race.settled(x => delay(10).then(() => { throw "fail" }), x => delay(50).then(() => "ok"))(1) → "ok"

## S8: race.settled — all reject
- await race.settled(x => delay(10).then(() => { throw "A" }), x => delay(50).then(() => { throw "B" }))(1) → rejects (last error)

## S9: Composable in pipe
- await pipe(x => x + 1, race(async x => x * 2, async x => x * 3))(5) → either 12 or 18 (both valid, whichever resolves first — in practice sync-like functions resolve in order)

## S10: Concurrent execution (not sequential)
- const start = Date.now(); await race(x => delay(100).then(() => "a"), x => delay(100).then(() => "b"))(1); Date.now() - start < 150 (both ran concurrently)
