---
reviewed: 2026-11-24
---

# Circuit Breaker — Reasoning Pattern

## Pattern
Stop investing in a failing line of reasoning — recognize when a mental approach is broken and stop wasting resources on it.

## Structure
```
Given: A reasoning approach that has failed repeatedly
Apply: Track failures; after a threshold, stop trying and fail fast; periodically test if the approach works again
Yield: Protection from endlessly repeating a broken strategy, with automatic recovery when conditions change
```

## When to Use
- When you keep trying the same approach and it keeps failing
- When persisting with a broken strategy wastes time and energy
- When you need to recognize that external conditions have made an approach unviable
- When you want automatic recovery — not permanent abandonment

## How It Works
1. **Closed (normal):** Your reasoning approach is working. Keep using it. Track failures.
2. **Threshold crossed:** After N failures in a row, the circuit "opens." You stop trying this approach.
3. **Open (broken):** Immediately skip this approach — don't waste time. Use fallback reasoning instead.
4. **Half-open (testing):** After a cooldown period, try the approach once more. If it works, close the circuit. If it fails, stay open.
5. **Recovery:** When the circuit closes, resume normal reasoning through this path.

## Example
You're debugging a production issue and keep checking the application logs for clues.

- **Attempt 1-3:** Logs show nothing useful. (Failures accumulate)
- **Threshold crossed:** After 3 fruitless log dives, stop — the circuit opens. The problem isn't visible in app logs.
- **Fallback:** Switch to infrastructure metrics, network traces, or database slow queries.
- **Half-open test:** 30 minutes later, after deploying a logging change, check the logs once more. If they now show the issue, close the circuit — logs are useful again. If not, stay on the alternative approach.

Without this pattern, you'd spend hours re-reading the same unhelpful logs, hoping something changes.

## Failure Modes
- Threshold too low: giving up on a valid approach after one or two failures (sometimes persistence pays off)
- Threshold too high: wasting enormous effort before admitting the approach is broken
- Never testing recovery: permanently abandoning an approach that might work under new conditions
- Applying to inherently variable processes: some reasoning paths fail intermittently by nature — circuit breaker is for systemic failures, not noise

## Composes With
- **Retry** — Retry handles transient failures (try again immediately); circuit breaker handles systemic failures (stop trying for a while)
- **Fallback** — When the circuit opens, you need an alternative approach
- **Result** — Each attempt produces Ok or Err; Err counts toward the failure threshold
- **Timeout** — Failed attempts that hang should be timed out to count as failures

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`breaker_*`) about a model; implementations are tested against them.
- **After enough failures in a row, stop trying.** Refuse at once, without making the attempt.
- **One success in between wipes the count.** Scattered failures are not a pattern.
- **After waiting, try once.** One trial, not a flood.
- **If the trial fails, wait the full time again.** If enough trials succeed, carry on as normal.
- **While stopped, change nothing.** A refused attempt is not a new failure.
- **Judge an attempt by the state it started in.** An old attempt that finishes late says nothing about now.

## Antidote
Before opening the circuit, verify that the failures are actually in the approach and not in your application of it. A surgeon doesn't abandon scalpels because their first three cuts were in the wrong place — they correct their technique. Circuit breaker is for when the tool is broken, not when the operator needs practice.
