---
reviewed: 2026-11-23
---

# Retry — Reasoning Pattern

## Pattern
When an approach fails, try the same approach again — potentially with adjusted intensity — because some failures are transient.

## Structure
```
Given: [an approach that failed + a belief that the failure may be temporary]
Apply: [attempt the same approach again, possibly after waiting or adjusting effort]
Yield: [either success on a subsequent attempt, or confirmed failure after exhausting attempts]
```

## When to Use
- When failure might be due to timing, luck, or external conditions rather than a fundamental flaw
- When the cost of retrying is low relative to the cost of giving up
- When dealing with inherently unreliable processes (networking, persuasion, creative work)
- When "try again" is genuinely different from "do the same thing expecting different results"

## How It Works
1. Attempt the operation
2. If it succeeds, return the result immediately
3. If it fails, evaluate: is retrying reasonable? (not all failures are retryable)
4. Wait with increasing patience (fixed delay, linear increase, or exponential backoff)
5. Try again — up to a maximum number of attempts
6. If all attempts fail, accept failure with full context

## Example
Asking for a raise. Attempt 1: Your manager says "not this quarter, budgets are frozen." This is a transient condition, not a permanent no. You wait (backoff: one quarter). Attempt 2: Budgets are still tight, but you have new accomplishments to cite. Wait another quarter. Attempt 3: Budget unfreezes, your case is stronger, you get the raise. Persistence with patience and growing evidence.

## Failure Modes
- Retrying when the failure is fundamental, not transient (definition of insanity)
- No backoff: hammering away without giving conditions time to change
- Not updating your approach between retries — retry means "same strategy, new attempt," not "identical repetition"
- Unlimited retries: never accepting that some failures are permanent

## Composes With
- **fallback**: If retry exhausts all attempts, fallback switches to a different strategy
- **timeout**: Bound the total time spent retrying so you don't wait forever
- **tap**: Log each retry attempt for later analysis of failure patterns
- **guard**: Before retrying, check if conditions have changed enough to make success plausible

## Backoff Strategies
The wait between attempts is a behavioral choice, not an implementation detail — it determines how the pattern interacts with the external world:

- **Fixed delay**: Wait the same duration between every attempt. Simple. Predictable. Use when the failure cause resets on a known schedule.
- **Linear backoff**: Wait increases by a fixed amount each attempt (1s, 2s, 3s...). Use when the system needs progressively more time to recover.
- **Exponential backoff**: Wait doubles each attempt (1s, 2s, 4s, 8s...). Use when competing callers may cause contention — staggered retries reduce thundering herd.

All strategies should have a maximum wait cap to prevent unbounded delays.

## Cancellation & Context
Retry must be cancellable. A long retry loop is a commitment of time — external conditions may change (deadline passed, user cancelled, system shut down) that make further retries meaningless.

- Before each attempt, check whether the operation is still worth pursuing
- Accept a cancellation signal that terminates the loop immediately, returning failure with the reason "cancelled" rather than "exhausted"
- This is the behavioral contract that timeout composes with: timeout sends the cancellation signal; retry respects it

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (the retry section) on a model; implementations are tested against them.
- **At least one attempt, never more than the limit.** A limit below one still means one attempt.
- **The first success wins.** Stop there; nothing is tried after it.
- **What you report is the last attempt's outcome.** If every attempt failed, the failure to report is the last one, not the first or the most memorable.
- **Failure comes out for two reasons only**: the attempts ran out, or you judged that trying again is pointless. Saying "do not retry" stops at once, with no further wait.
- **One wait between two attempts, none after the last.** Four attempts mean three waits.
- **The waits**: the first wait is the base delay under every strategy. Fixed: the same each time. Linear: base, 2 × base, 3 × base. Exponential: base, 2 × base, 4 × base, doubling each time.
- The proofs treat each attempt's outcome as given. They say nothing about whether a later attempt is more likely to succeed: that is the judgement the pattern asks of you.

## Antidote
**fallback** — When retrying the same approach is clearly futile, fallback forces you to try a fundamentally different strategy.
