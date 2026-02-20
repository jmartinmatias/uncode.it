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
