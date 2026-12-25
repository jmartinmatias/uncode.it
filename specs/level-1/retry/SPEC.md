# SPEC: retry

## Purpose
Fault-tolerant execution primitive. Wraps an operation and retries on failure with configurable strategy.

## Interface (pseudocode)
```
retry(operation, options?) → result (or throws last error)

Where:
  operation:     () → result  (may fail/throw)
  options:
    maxAttempts:  integer (default 3)
    delayMs:      integer (default 1000)
    backoff:      "fixed" | "exponential" | "linear" (default "exponential")
    shouldRetry:  (error, attempt) → boolean (default: always true)
    onRetry:      (error, attempt) → void (optional callback)
```

## Behavior
- Executes operation
- If succeeds: returns result immediately
- If fails: waits delay, retries
- Backoff strategies:
  - fixed: same delay every time
  - exponential: delay × 2^(attempt − 1), so the waits are delay, 2 × delay, 4 × delay
  - linear: delay × attempt
- Stops retrying when: maxAttempts reached OR shouldRetry returns false
- Throws/returns the LAST error if all attempts exhausted
- onRetry callback fires before each retry (for logging)
- Must handle both thrown exceptions and async rejections

## Rules proved in Lean and checked in every language (23 Nov 2026)
"Attempt" counts from 1. The wait after attempt k uses k in the formulas above.
- **The first success wins.** The result is that of the first attempt that succeeds, and no attempt is made after it.
- **At least one attempt, never more than maxAttempts.** A maxAttempts below 1 still makes one attempt. (Go, where 0 means "not set", uses the default 3. TypeScript uses the default for a value that is not a number.)
- **The error that comes out is the last attempt's**, whether the attempts ran out or shouldRetry said stop.
- **shouldRetry false stops at once**: no wait, no further attempt.
- **One wait between two attempts, none after the last.** An attempt count of n means n − 1 waits and n − 1 onRetry calls, numbered 1 to n − 1.
- **A negative delay means no delay.** It never replaces the operation's error with one of its own.
- **A delay longer than one timer can hold is still a delay**: waited in full (TypeScript), or at least 100 years of it (Python, Go). After an infinite one no further attempt comes.
- **Whatever the operation returns is waited for** when it can be: a plain function that returns a promise or coroutine is run to its end, not handed back.
- **TypeScript makes at most 50 attempts**, whatever `maxAttempts` says, so that a wrong number cannot retry without end. Python, Go, Rust and lunna have no such cap.
- **A wait longer than one timer can hold is waited in full** (TypeScript, about 24.8 days).
- Python also takes the strategy as the enum's member. A limit that is not a finite number counts as the default there too.
- Whether shouldRetry is asked after the last allowed attempt is left open: Python and Rust ask, TypeScript and Go do not. The answer changes nothing.
- Default base delay 1000 ms. In Go, an Options value with DelayMs 0 means no delay; a call with no Options uses 1000.

Corrected on 23 Nov 2026: the exponential formula read "delay × 2^attempt" while scenario S4 expected 100, 200, 400, and S4 listed three waits for three attempts. TypeScript followed the formula (200, 400), Python and Go the scenario (100, 200). All now wait delay × 2^(attempt − 1).

Corrected on 25 Dec 2026: this file did not name TypeScript's cap of 50 attempts. Fixed the same day: a negative delay in Go waited 1000 ms, a wait above 24.8 days in TypeScript was 1 ms, and a strategy given by its name in Python was always exponential. All were found by running the Lean definition beside the code (`scripts/retry_diff.py`).
