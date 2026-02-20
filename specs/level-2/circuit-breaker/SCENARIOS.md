# SCENARIOS: circuit-breaker
# ⚠️ HOLDOUT

## S1: Success in closed state
- const cb = circuitBreaker(async x => x * 2); (await cb(5)).getOrElse(0) → 10; cb.state() → "closed"

## S2: Failures increment
- const cb = circuitBreaker(async x => { throw "fail" }, { failureThreshold: 3 }); await cb(1); await cb(1); cb.state() → "closed" (only 2 failures)

## S3: Threshold reached → open
- const cb = circuitBreaker(async x => { throw "fail" }, { failureThreshold: 3 }); await cb(1); await cb(1); await cb(1); cb.state() → "open"

## S4: Open state — calls fail immediately
- const cb = circuitBreaker(async x => { throw "fail" }, { failureThreshold: 1 }); await cb(1); let called = false; const cb2 = circuitBreaker(async x => { called = true; throw "fail" }, { failureThreshold: 1 }); await cb2(1); await cb2(1); called after second call → false (fn not invoked)

## S5: Open → half-open after resetTime
- const cb = circuitBreaker(async x => { throw "fail" }, { failureThreshold: 1, resetTimeMs: 100 }); await cb(1); cb.state() → "open"; await delay(150); cb.state() → "half-open"

## S6: Half-open success → closed
- let attempt = 0; const cb = circuitBreaker(async x => { attempt++; if (attempt <= 1) throw "fail"; return x }, { failureThreshold: 1, resetTimeMs: 50 }); await cb(1); await delay(100); (await cb(42)).getOrElse(0) → 42; cb.state() → "closed"

## S7: Half-open failure → open again
- const cb = circuitBreaker(async x => { throw "fail" }, { failureThreshold: 1, resetTimeMs: 50 }); await cb(1); await delay(100); await cb(1); cb.state() → "open"

## S8: Success resets failure counter
- let attempt = 0; const cb = circuitBreaker(async x => { attempt++; if (attempt % 3 === 0) throw "fail"; return x }, { failureThreshold: 2 }); await cb(1); await cb(1); await cb(1); await cb(1); await cb(1); cb.state() → "closed" (successes reset counter)

## S9: Manual reset
- const cb = circuitBreaker(async x => { throw "fail" }, { failureThreshold: 1 }); await cb(1); cb.state() → "open"; cb.reset(); cb.state() → "closed"

## S10: onStateChange callback
- let changes = []; const cb = circuitBreaker(async x => { throw "fail" }, { failureThreshold: 1, onStateChange: (from, to) => changes.push(`${from}→${to}`) }); await cb(1); changes → ["closed→open"]

## S11: Never throws
- const cb = circuitBreaker(async x => { throw "boom" }, { failureThreshold: 1 }); const r = await cb(1); r.isError() → true (no exception)
