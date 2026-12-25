---
reviewed: 2026-11-24
---

# Defer — Reasoning Pattern

## Pattern
Postpone a reasoning task to a later, more appropriate time rather than forcing an answer now.

## Structure
```
Given: [a question or decision + a reason to delay]
Apply: [schedule it for later rather than resolving now]
Yield: [a commitment to address it in the future, with the option to cancel]
```

## When to Use
- When you lack sufficient information to decide now but will have it later
- When the decision isn't urgent and current cognitive load is high
- When "sleeping on it" genuinely improves outcomes (complex emotional decisions)
- When a decision depends on an event that hasn't occurred yet

## How It Works
1. Recognize that now is not the right time to resolve this
2. Explicitly schedule when you will revisit (not vaguely "later" — a specific trigger or date)
3. Park the question without anxiety, knowing it has a scheduled return
4. When the deferred time arrives, engage fully
5. If circumstances change, cancel the deferred task — it's no longer needed

## Example
A startup founder is asked by an investor: "What's your exit strategy?" The honest answer right now is: "We're too early to know." Rather than fabricating an answer, defer: "We'll define our exit strategy after we've validated product-market fit, which we expect to assess at the Series A stage." This is a deliberate deferral with a clear trigger, not avoidance.

## Failure Modes
- Deferring everything: using "later" as a way to avoid all hard decisions
- Deferring without a trigger: "I'll think about it later" with no defined "when"
- Deferring what's actually urgent — misclassifying time-sensitive decisions as deferrable
- Accumulating so many deferred decisions that the backlog becomes its own crisis

## Composes With
- **timeout**: Defer with a deadline — if not addressed by then, escalate
- **pipe**: Defer a step within a pipeline, resuming the chain when ready
- **guard**: Before deferring, guard that deferral is appropriate (is this actually non-urgent?)
- **memo**: When you do resolve a deferred question, memo the answer for future reference

## Lazy Evaluation & Async Scheduling
Defer is a lazy evaluation primitive: it delays execution of a computation until the scheduled trigger fires, rather than running immediately.

- **The deferred value is a commitment, not a result.** It can be passed around, stored, and cancelled — but it has no value until the trigger fires.
- **Cancellation is first-class.** A deferred task that becomes irrelevant should be explicitly cancelled rather than left to fire and produce a useless result. Cancelled deferred tasks do not execute.
- **Ordering with other deferred tasks**: When multiple tasks are deferred to the same trigger, their execution order is not guaranteed unless explicitly sequenced. If ordering matters, chain them with explicit dependencies rather than sharing the same trigger.

In async systems, defer is the mechanism behind "run this after the current work completes" or "run this at the next opportunity." The trigger can be: a point in time, an event, the completion of another operation, or explicit cancellation prevention (the task runs unless cancelled by deadline).

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`defer_*`) on a model; implementations are tested against them.
- **Deferred work happens once, and not before its time.** Never early, never twice.
- **"Later" is never "now".** Even with no delay, whoever asked keeps the chance to call it off first.
- **Called off in time means it does not happen at all**, and whoever was waiting is told at once, not when the time would have come.
- **Calling it off after it happened changes nothing.** The result stands.
- **Say "cancelled" only when the work did not run.** A cancel must never hide a result or an error.
- **Whatever the work returns or fails with is passed on unchanged.**

## Antidote
**timeout** — When deferring becomes a pattern of avoidance, timeout forces a hard deadline that makes deferral finite.
