---
reviewed: 2026-11-23
---

# Timeout — Reasoning Pattern

## Pattern
Set a hard boundary on how long you'll spend on a line of reasoning before declaring it inconclusive and moving on.

## Structure
```
Given: [a reasoning task + a time/effort limit]
Apply: [pursue the task; if the limit is reached, stop]
Yield: [either a conclusion (if reached in time) or an explicit timeout signal]
```

## When to Use
- When analysis paralysis threatens to consume all available time
- When a decision has a deadline and "no decision" is worse than "imperfect decision"
- When exploring a rabbit hole: set a timer so you surface before going too deep
- When the cost of continued deliberation exceeds the value of a better answer

## How It Works
1. Define the time or effort budget for this reasoning task
2. Begin the analysis
3. If you reach a conclusion within the budget, return it
4. If the budget expires, stop immediately and signal "timeout — inconclusive"
5. A timeout is not a failure — it's information that the problem needs a different approach or more resources

## Example
Debugging a production issue. You set a 30-minute timeout. If you haven't found the root cause in 30 minutes, you stop debugging and instead deploy a rollback. The timeout forces a shift from "find the perfect fix" to "restore service now, investigate later." The 30-minute boundary converted an open-ended investigation into a bounded one.

## Failure Modes
- Setting timeouts too short: never giving complex problems adequate time
- Setting timeouts too long: the boundary exists but doesn't actually constrain
- Ignoring the timeout when you're "almost there" (the planning fallacy)
- Not having a plan for what happens WHEN the timeout fires

## Composes With
- **retry**: Timeout bounds a single attempt; retry provides multiple bounded attempts
- **fallback**: When timeout fires, fallback provides an alternative approach
- **defer**: Postpone the work to a time when a larger budget is available
- **pipe**: Timeout individual stages of a pipeline to prevent any single stage from hogging time

## Cancellation Contract
Timeout is a cancellation primitive: it generates a signal at a point in time that tells the operation to stop. The operation must honor this signal — a timeout that is ignored is not a timeout.

This creates a two-part contract:
1. **The timeout**: fires at the deadline, emits a cancellation signal
2. **The operation**: checks for the signal at natural pause points and stops when it arrives

Operations that cannot be interrupted (e.g., a single atomic step) cannot be meaningfully timed out — they either complete before the deadline or they don't. Timeout is most effective with operations that have natural checkpoints.

When composing with retry, say which you mean. A timeout inside each attempt, `retry(() => timeout(work))`, limits every attempt on its own: this is the form the spec names. A timeout around the whole retry limits the total across all attempts.

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (the timeout section) on a model; implementations are tested against them.
- **One outcome.** A bounded task ends in exactly one of: its conclusion, its own failure, or "timed out". Whichever comes first stands; a conclusion that arrives after the deadline does not replace the timeout.
- **The deadline is a deadline.** When the budget is spent you stop waiting, even if the work is still going. At the deadline you tell the work to stop, exactly when it had started and was not done. Work that never looks for the signal carries on in the background, and what it finds is dropped. Do not assume it has stopped.
- **A failure in time is the work's own failure.** If the work fails before the deadline, report that failure as it is, even when it looks like a timeout (a source that itself timed out). "Timed out" is decided by the clock, never by what the failure is called.
- **No budget means no start.** A budget of zero or less is an immediate timeout, and the work is not begun.
- **A longer budget never loses an answer** that a shorter one would have given.
- A tie, finishing at the very instant of the deadline, can go either way.

## Antidote
**defer** — When timeout forces premature conclusions, defer lets you postpone the decision to a time when you can give it the attention it deserves.
