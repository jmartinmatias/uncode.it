# SCENARIOS: scheduler
# ⚠️ HOLDOUT

## S1: Basic sequential execution
- const s = scheduler(); let order = []; s.schedule(async () => order.push(1)); s.schedule(async () => order.push(2)); await s.drain(); order → [1, 2]

## S2: Priority ordering
- const s = scheduler(); let order = []; s.schedule(async () => { await delay(10); order.push("low") }, { priority: 1 }); s.schedule(async () => order.push("high"), { priority: 10 }); s.schedule(async () => order.push("mid"), { priority: 5 }); await s.drain(); order → ["high", "mid", "low"] (first task starts immediately, rest sorted)

## S3: Delayed task
- const s = scheduler(); const start = Date.now(); let t; s.schedule(async () => t = Date.now() - start, { delayMs: 100 }); await s.drain(); t ≥ 90

## S4: Concurrency limit
- let running = 0, max = 0; const s = scheduler({ concurrency: 2 }); for (let i = 0; i < 5; i++) s.schedule(async () => { running++; max = Math.max(max, running); await delay(50); running-- }); await s.drain(); max → 2

## S5: Rate limiting
- const s = scheduler({ rateLimit: { max: 2, intervalMs: 100 } }); const start = Date.now(); let times = []; for (let i = 0; i < 4; i++) s.schedule(async () => times.push(Date.now() - start)); await s.drain(); times[2] ≥ 90 (third task delayed by rate limit)

## S6: Pause and resume
- const s = scheduler(); let done = []; s.schedule(async () => done.push(1)); s.pause(); s.schedule(async () => done.push(2)); await delay(50); done → [1]; s.resume(); await s.drain(); done → [1, 2]

## S7: Clear drops queued
- const s = scheduler({ concurrency: 1 }); s.schedule(async () => delay(100)); const p = s.schedule(async () => "queued"); s.clear(); await p → rejects

## S8: Task timeout
- const s = scheduler(); const r = s.schedule(async () => delay(5000), { timeoutMs: 50 }); await r → rejects with timeout

## S9: schedule returns task result
- const s = scheduler(); const result = await s.schedule(async () => 42); result → 42

## S10: size and pending
- const s = scheduler({ concurrency: 1 }); s.schedule(async () => delay(100)); s.schedule(async () => delay(100)); s.size() → 2; s.pending() → 1

## S11: Empty drain resolves immediately
- const s = scheduler(); await s.drain() → resolves (no hang)
