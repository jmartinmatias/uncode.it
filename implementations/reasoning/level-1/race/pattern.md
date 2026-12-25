---
reviewed: 2026-11-23
---

# Race — Reasoning Pattern

## Pattern
Pursue multiple approaches simultaneously and commit to whichever produces a usable result first.

## Structure
```
Given: [an input + multiple approaches that can run concurrently]
Apply: [start all approaches at once]
Yield: [the result of whichever approach finishes first]
```

## When to Use
- When speed matters more than optimality
- When you don't know which approach will work and experimentation is cheap
- When multiple team members can independently tackle the same problem
- When hedging: start two strategies and go with the first to show promise

## How It Works
1. Launch all approaches simultaneously with the same input
2. As soon as one produces a result, accept it
3. The other approaches may still be running — their results are discarded
4. If the first to finish is a failure, the race fails (unless using the "first success" variant)
5. Resources invested in losing approaches are the cost of speed

## Example
Your API is slow. You assign three developers different optimization strategies: caching, query optimization, and architecture redesign. Whichever produces a measurable improvement first gets adopted. Developer B finishes query optimization in two days with a 40% speedup. Race over. The caching and redesign work is abandoned — it wasn't wasted (it was insurance), but it's no longer needed.

## Failure Modes
- Racing when the cost of parallel exploration is too high (three developers for a one-person problem)
- The first result isn't always the best — speed bias over quality
- Not cancelling losers: continuing to invest in losing approaches after the race is decided
- Racing approaches that interfere with each other (they must be independent)

## Composes With
- **timeout**: Race between the actual approach and a timeout, creating bounded execution
- **fallback**: Race picks the fastest; fallback picks the first that succeeds
- **split**: Split fans out for analysis; race fans out for speed
- **retry**: Race multiple parallel retries of the same approach

## Loser Cancellation
When the winner is decided, losing approaches must be cancelled — not just ignored. An approach that continues running after the race is decided wastes resources and may cause side effects that interfere with the winner's outcome.

Cancellation is a first-class concern in race:
- Losers must be notified that the race is over
- Losers must accept the cancellation signal and stop cleanly
- Any partial results from losers are discarded — they are not averaged or merged with the winner

This requirement means race is only appropriate for operations that support cancellation. Approaches that cannot be stopped mid-execution are not safe to race.

## First-Finish vs. First-Success
Two common variants:
- **First-finish**: Accept the result of whichever approach completes first, regardless of whether it succeeded or failed. Use when you want to bound time — a fast failure is still useful.
- **First-success**: Ignore failures; accept the result of whichever approach first succeeds. If all fail, the race fails. Use when failures are uninformative and you just need any working result.

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (the race section) on a model; implementations are tested against them.
- **The first to finish wins, whether it finished well or badly.** A plain race does not wait for a good answer: a quick failure is the outcome.
- **The winner is one of the approaches, with its own outcome**, and nothing else finished before it.
- **A race ends only when something finishes.** If no approach ever finishes, the race never ends. Give a race a deadline when it must end.
- **The losers are not stopped.** They carry on, and what they produce is ignored. Do not assume the other lines of work have ended.
- **Waiting for the first success** (the "settled" form): the first good answer wins, whatever the others do. It fails only when every approach has finished and failed, and then with the last failure to arrive. With no success and one approach that never finishes, it never ends.
- When several finish at the same instant, any of them may win.
**reduce** — When racing prizes speed over quality, reduce forces you to carefully consider all results rather than taking the first one.
