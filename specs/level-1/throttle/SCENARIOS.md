# SCENARIOS: throttle
# ⚠️ HOLDOUT

## S1: First call fires immediately
- let result; const fn = throttle(x => result = x, 100); fn(42); result → 42

## S2: Second call within interval is ignored
- let count = 0; const fn = throttle(() => count++, 100); fn(); fn(); fn(); count → 1

## S3: Call after interval fires
- let count = 0; const fn = throttle(() => count++, 100); fn(); await sleep(150); fn(); count → 2

## S4: Trailing mode — fires at end with last args
- let calls = []; const fn = throttle(x => calls.push(x), 100, { trailing: true }); fn(1); fn(2); fn(3); await sleep(150); calls → [1, 3]

## S5: Cancel prevents trailing execution
- let count = 0; const fn = throttle(() => count++, 100, { trailing: true }); fn(); fn(); fn.cancel(); await sleep(150); count → 1

## S6: Rapid calls over multiple intervals
- let count = 0; const fn = throttle(() => count++, 100); fn(); await sleep(150); fn(); await sleep(150); fn(); count → 3

## S7: Arguments from the call are passed
- let args; const fn = throttle((...a) => args = a, 100); fn(1, "hello"); args → [1, "hello"]

## S8: Separate instances
- let a = 0, b = 0; const fn1 = throttle(() => a++, 100); const fn2 = throttle(() => b++, 100); fn1(); fn1(); fn2(); a → 1; b → 1

## S9: Zero interval — every call fires
- let count = 0; const fn = throttle(() => count++, 0); fn(); fn(); fn(); count → 3

## S10: Leading false, trailing true — skips first, fires last
- let calls = []; const fn = throttle(x => calls.push(x), 100, { leading: false, trailing: true }); fn(1); fn(2); fn(3); calls → []; await sleep(150); calls → [3]
