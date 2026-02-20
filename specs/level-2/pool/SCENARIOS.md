# SCENARIOS: pool
# ⚠️ HOLDOUT

## S1: Limits concurrency
- let running = 0, max = 0; const p = pool(2); await p.map(async x => { running++; max = Math.max(max, running); await delay(50); running--; return x }, [1, 2, 3, 4, 5]); max → 2

## S2: All results returned
- const p = pool(2); const results = await p.map(async x => x * 2, [1, 2, 3]); results → [2, 4, 6]

## S3: Order preserved
- const p = pool(2); const results = await p.map(async x => { await delay(x === 1 ? 100 : 10); return x }, [1, 2, 3]); results → [1, 2, 3]

## S4: run returns specific task result
- const p = pool(2); const result = await p.run(async () => 42); result → 42

## S5: Task error doesn't affect others
- const p = pool(2); const results = await Promise.allSettled([p.run(async () => { throw "fail" }), p.run(async () => "ok")]); results[0].status → "rejected"; results[1].value → "ok"

## S6: size and pending
- const p = pool(1); const p1 = p.run(async () => { await delay(100); return 1 }); const p2 = p.run(async () => 2); p.size() → 1; p.pending() → 1; await p.drain()

## S7: drain waits for all
- const p = pool(1); let done = []; p.run(async () => { await delay(50); done.push(1) }); p.run(async () => { await delay(50); done.push(2) }); await p.drain(); done → [1, 2]

## S8: clear drops queued
- const p = pool(1); p.run(async () => delay(100)); const p2 = p.run(async () => "queued"); p.clear(); await p2 → rejects CancelledError

## S9: Reusable after drain
- const p = pool(2); await p.map(async x => x, [1, 2]); const results = await p.map(async x => x * 2, [3, 4]); results → [6, 8]

## S10: Pool of 1 = sequential
- let order = []; const p = pool(1); await p.map(async x => { order.push(x); await delay(10); return x }, [3, 1, 2]); order → [3, 1, 2]
