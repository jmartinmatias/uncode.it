# SCENARIOS: defer
# ⚠️ HOLDOUT

## S1: Executes after delay
- const { promise } = defer(() => 42, 100); await promise → 42

## S2: Default delay (next tick)
- let order = []; defer(() => order.push("deferred")); order.push("sync"); await sleep(10); order → ["sync", "deferred"]

## S3: Cancel prevents execution
- let called = false; const { cancel } = defer(() => called = true, 100); cancel(); await sleep(150); called → false

## S4: Cancel rejects promise
- const { promise, cancel } = defer(() => 42, 100); cancel(); await promise → rejects with CancelledError

## S5: Fn throws — promise rejects
- const { promise } = defer(() => { throw "boom" }, 10); await promise → rejects "boom"

## S6: Returns fn's result
- const { promise } = defer(() => ({ status: "ok" }), 10); await promise → { status: "ok" }

## S7: Multiple defers are independent
- const a = defer(() => "a", 50); const b = defer(() => "b", 100); a.cancel(); await b.promise → "b"

## S8: Cancel after execution is no-op
- const { promise, cancel } = defer(() => 42, 10); await promise; cancel(); → no error

## S9: delayMs = 0 is still async
- let result = "before"; defer(() => result = "after", 0); result → "before"

## S10: Large delay
- const start = Date.now(); const { promise } = defer(() => Date.now() - start, 200); const elapsed = await promise; elapsed ≥ 190
