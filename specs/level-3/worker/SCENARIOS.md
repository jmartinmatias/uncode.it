# SCENARIOS: worker
# ⚠️ HOLDOUT

## S1: Submit and process
- const w = worker(async task => task * 2); w.start(); (await w.submit(5)).getOrElse(0) → 10

## S2: Concurrency limit
- let running = 0, max = 0; const w = worker(async task => { running++; max = Math.max(max, running); await delay(50); running--; return task }, { concurrency: 2 }); w.start(); await Promise.all([w.submit(1), w.submit(2), w.submit(3)]); max → 2

## S3: Stop graceful
- const w = worker(async task => { await delay(100); return task }); w.start(); const p = w.submit(1); await w.stop(); (await p).isOk() → true; w.status() → "stopped"

## S4: Kill aborts
- const w = worker(async task => { await delay(5000); return task }); w.start(); w.submit(1); w.kill(); w.status() → "stopped"

## S5: Task retry
- let attempts = 0; const w = worker(async task => { attempts++; if (attempts < 3) throw "fail"; return task }, { retries: 3 }); w.start(); (await w.submit(1)).isOk() → true; attempts → 3

## S6: Task timeout
- const w = worker(async task => { await delay(5000); return task }, { timeout: 50 }); w.start(); (await w.submit(1)).isError() → true

## S7: Status lifecycle
- const w = worker(async t => t); w.status() → "idle"; w.start(); w.status() → "running"; await w.stop(); w.status() → "stopped"

## S8: Metrics
- const w = worker(async t => t); w.start(); await w.submit(1); await w.submit(2); const m = w.metrics(); m.completed → 2; m.failed → 0

## S9: Events
- let events = []; const w = worker(async t => t); w.on("task:complete", () => events.push("done")); w.start(); await w.submit(1); events → ["done"]

## S10: Submit before start — queued
- const w = worker(async t => t * 2); const p = w.submit(5); w.start(); (await p).getOrElse(0) → 10
