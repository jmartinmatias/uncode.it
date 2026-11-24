# SCENARIOS: debounce
# ⚠️ HOLDOUT

## S1: Single call fires after delay
- let result; const fn = debounce(x => result = x, 100); fn(42); await sleep(150); result → 42

## S2: Rapid calls — only last fires
- let calls = []; const fn = debounce(x => calls.push(x), 100); fn(1); fn(2); fn(3); await sleep(150); calls → [3]

## S3: Timer resets on each call
- let result; const fn = debounce(x => result = x, 100); fn(1); await sleep(50); fn(2); await sleep(50); fn(3); await sleep(150); result → 3

## S4: Cancel prevents execution
- let called = false; const fn = debounce(() => called = true, 100); fn(); fn.cancel(); await sleep(150); called → false

## S5: Flush executes immediately
- let result; const fn = debounce(x => result = x, 100); fn(42); fn.flush(); result → 42

## S6: Flush with nothing pending — no-op
- let count = 0; const fn = debounce(() => count++, 100); fn.flush(); count → 0

## S7: Leading mode — fires first call immediately
- let calls = []; const fn = debounce(x => calls.push(x), 100, { leading: true }); fn(1); calls → [1]; fn(2); fn(3); await sleep(150); calls → [1, 3]

## S8: No execution before delay
- let called = false; const fn = debounce(() => called = true, 100); fn(); await sleep(50); called → false

## S9: Separate instances don't interfere
- let a = 0, b = 0; const fn1 = debounce(() => a++, 100); const fn2 = debounce(() => b++, 100); fn1(); await sleep(150); a → 1; b → 0

## S10: Arguments from last call are used
- let args; const fn = debounce((...a) => args = a, 100); fn(1, "a"); fn(2, "b"); await sleep(150); args → [2, "b"]

## S11: Leading — a single call fires once
- const fn = debounce(x => calls.push(x), 100, { leading: true }); fn(1); await sleep(150); calls → [1]

## S12: Flush fires the waiting call once
- fn(1); fn(2); fn.flush(); fn.flush(); await sleep(150); calls → [2]
- leading: fn(1); fn.flush(); calls → [1] (the call that already fired is not fired again)

## S13: Leading — flush ends the burst
- leading: fn(1); fn.flush(); fn(2); calls → [1, 2]

## S14: Never fires more often than it was called
- any mix of calls, cancels, flushes and waits → firings ≤ calls, and every firing carries the arguments of some call

## S15: A timer that was replaced cannot fire the newer call early
- fn(1); the timer starts to fire just as fn(2) arrives → nothing fires now; 2 fires delayMs after fn(2)

## S16: A delay that is not a number, or below zero, counts as 0
- debounce(f, NaN)(1); debounce(f, -50)(2) → both fire on the next turn, not at once

## S17: A very long or infinite delay
- debounce(f, 30 days)(1) → nothing fires in the first seconds
- debounce(f, Infinity)(1) → fires only on flush

## S18: fn may call cancel, flush or the debounced function from inside itself
- leading, fn = x => { calls.push(x); d.cancel(); d.flush(); if (x < 2) d(x + 1) }; d(1); await sleep → [1, 2], no hang

## S19: Leading — a function that throws leaves nothing waiting
- leading, fn throws; d() throws to the caller; d.flush() → fn is not called again

## S20: The arguments are the ones at the time of the call
- xs = [1]; d(...xs); xs[0] = 2; await sleep → fn received 1
