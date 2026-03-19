# SCENARIOS: factory
# HOLDOUT

## S1: Build single primitive successfully
- const f = factory({ languages: ["typescript"], levels: [0], primitives: { 0: ["identity"] }, lockThreshold: 0.5 }); const r = await f.build("typescript", 0, "identity"); r.ok === true; r.lang === "typescript"; r.level === 0; r.primitive === "identity"; r.attempts >= 1

## S2: State transitions through build lifecycle
- let states = []; f.on("build:start", () => states.push("start")); f.on("build:lock", () => states.push("lock")); await f.build("typescript", 0, "identity"); states includes "start" and "lock"

## S3: Retry on low score
- Builder returns code that scores 0.3 on first attempt, 0.9 on second. lockThreshold: 0.8, maxRetries: 3. Result: ok === true, attempts === 2. Events include build:retry with attempt 2.

## S4: Fail after exhausting retries
- Builder always returns code scoring 0.2. maxRetries: 2. const r = await f.build("ts", 0, "prim"); r.ok === false; r.attempts === 2; r.error contains "threshold"

## S5: Skip already-locked primitives
- Build a primitive successfully (locked). Call build() again for the same primitive. Second call returns immediately with ok: true and same code/score. No build:start event emitted for second call.

## S6: buildLevel -- all primitives in parallel
- factory with primitives: { 0: ["a", "b", "c"] }; const results = await f.buildLevel("typescript", 0); results.length === 3; each result has the correct primitive name

## S7: buildAll -- levels in order
- factory with levels: [0, 1], primitives: { 0: ["a"], 1: ["b"] }; let order = []; f.on("build:start", e => order.push(e.level)); await f.buildAll(); order[0] === 0; order[1] === 1

## S8: level:complete event
- factory with primitives: { 0: ["a", "b"] }; let completed = false; f.on("level:complete", () => { completed = true }); await f.buildLevel("typescript", 0); completed === true

## S9: factory:complete event
- let done = false; f.on("factory:complete", () => { done = true }); await f.buildAll(); done === true

## S10: status() returns current state snapshot
- const f = factory({ languages: ["ts"], levels: [0], primitives: { 0: ["x"] } }); const s = f.status(); s["ts:L0:x"].state === "pending"; await f.build("ts", 0, "x"); f.status()["ts:L0:x"].state === "locked"

## S11: Builder agent throws error
- Builder agent that throws new Error("crash"). maxRetries: 1. const r = await f.build("ts", 0, "prim"); r.ok === false; r.error contains "crash"

## S12: Multiple languages
- factory with languages: ["typescript", "python"], primitives: { 0: ["identity"] }; await f.buildAll(); f.status() has keys "typescript:L0:identity" and "python:L0:identity"

## S13: Unsubscribe from events
- const unsub = f.on("build:start", handler); unsub(); build a primitive; handler NOT called

## S14: Empty level -- no primitives defined
- factory with primitives: { 0: [] }; const results = await f.buildLevel("typescript", 0); results.length === 0

## S15: Evaluator agent failure falls back gracefully
- Evaluator agent returns { ok: false, error: "eval failed" }. Score defaults to 0. Build retries or fails based on maxRetries.
