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

## S11: Two firings are never closer than the interval
- any mix of calls, cancels and waits, in any mode → every gap between two firings ≥ intervalMs

## S12: The trailing firing starts the next interval
- trailing, 100: fn(1); fn(2); await sleep(150); fn(3) → [1, 2] now (3 does not fire at once); later [1, 2, 3]

## S13: Never fires more often than it was called
- any mix → firings ≤ calls, and every firing carries the arguments of some call

## S14: An interval that is not a number, or below zero, counts as 0
- throttle(f, NaN): fn(); fn() → 2 firings

## S15: A very long or infinite interval
- throttle(f, 30 days): fn() fires; fn() 30 ms later does not
- throttle(f, Infinity): one call fires, ever
- the first call fires even if the interval is longer than the machine has been running

## S16: A function that throws still closes the gate
- fn throws; t() throws to the caller; t() again inside the interval → fn is not called

## S17: Cancel does not reopen the gate
- fn(1); fn.cancel(); fn(2) inside the interval → [1]
- with both options off nothing fires

## S18: A cancelled timer that had already started to fire does nothing
- trailing: fn(1); fn(2); the timer starts to fire as fn.cancel() and fn(3) arrive → only 3 fires, at its own time

## S19: fn may call the throttled function or cancel from inside itself
- no hang

## S20: The arguments are the ones at the time of the call
- trailing: xs = [1]; t(0); t(...xs); xs[0] = 2 → fn received 0, then 1
