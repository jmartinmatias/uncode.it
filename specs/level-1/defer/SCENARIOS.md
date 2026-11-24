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

## S11: fn runs exactly once, however often the promise is awaited
- const { promise, cancel } = defer(f, 5); await promise; await promise; cancel(); cancel() → f ran once, same value each time

## S12: Cancel settles at once
- const { promise, cancel } = defer(f, 300); cancel(); await promise → rejects with CancelledError in well under 300 ms

## S13: A delay of zero can still be cancelled
- const { cancel } = defer(f); cancel(); await sleep(10) → f never ran

## S14: A delay that is not a number, or below zero, counts as 0
- defer(f, NaN); defer(f, -50) → both run on a later turn, not at once

## S15: A very long or infinite delay
- defer(f, 30 days) → f has not run after 30 ms
- defer(f, Infinity) → f never runs; cancel rejects the promise

## S16: A cancel that nobody awaits is safe
- const { cancel } = defer(f, 100); cancel() → no unhandled rejection, the program goes on (this is S3 as written)

## S17: fn runs even if nobody awaits the promise; the delay counts from the call
- defer(() => order.push("deferred")); order.push("sync"); await sleep(10) → ["sync", "deferred"]
- d = defer(f, 60); await sleep(80); await d.promise → returns at once

## S18: A function that returns a promise is waited for
- await defer(async () => 7).promise → 7; a rejection comes out unchanged
