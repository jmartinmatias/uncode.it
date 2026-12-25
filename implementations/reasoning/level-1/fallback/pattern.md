---
reviewed: 2026-11-23
---

# Fallback — Reasoning Pattern

## Pattern
Try your preferred approach first; if it fails, try alternatives in order until one succeeds.

## Structure
```
Given: [an input + an ordered list of approaches]
Apply: [try approach 1; if it fails, try approach 2; continue until one succeeds]
Yield: [the result of the first approach that succeeds]
```

## When to Use
- When your primary strategy might not work and you need backup plans
- When you have multiple information sources of varying reliability
- When designing resilient processes that degrade gracefully rather than failing completely
- When "Plan B" (and C, and D) thinking is needed

## How It Works
1. Order your approaches from most preferred to least preferred
2. Try the first approach with the original input
3. If it succeeds, return the result — remaining approaches are never tried
4. If it fails, try the next approach with the same original input (not the failed result)
5. If all fail, acknowledge total failure with the context of the last attempt

## Example
Resolving a disagreement: Approach 1: Direct conversation with the other party. Fails (they refuse to meet). Approach 2: Mediation through a mutual colleague. Fails (no one available). Approach 3: Written communication with explicit proposals. Succeeds — they respond constructively. The fallback chain ensured you didn't give up after the first failure or skip straight to the least personal approach.

## Failure Modes
- Fallback ordering based on ease rather than quality — the best approach should always be first
- Not giving each approach a genuine chance before falling back
- Infinite fallback chains that delay acknowledging the problem is unsolvable
- Using fallback to avoid fixing why the primary approach keeps failing

## Composes With
- **retry**: Retry repeats the same approach; fallback tries different approaches
- **try-catch**: Each approach in a fallback chain is wrapped in error handling
- **constant**: The ultimate fallback is often a constant default value
- **guard**: Validate the fallback result — a degraded answer might not meet all requirements

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (the fallback section) on a model; implementations are tested against them.
- **The first approach that works wins.** Stop there; the remaining alternatives are not tried.
- **Each alternative is tried at most once, in the order given**, on the same original problem. An earlier attempt must not change the problem the next one sees.
- **If every alternative fails, report the last failure**, not the first: it is the most recent evidence.
- **The whole succeeds exactly when at least one alternative does.**
- **A result that is empty, zero or "no" is still a result.** Only a failure moves on to the next alternative. Do not treat a disappointing answer as a failed attempt.
- A fallback of two is a try-catch whose handler ignores the error. Retry is a fallback onto the same approach again.

## Antidote
**retry** — When fallback keeps switching strategies too quickly, retry forces you to give the primary approach another honest attempt before giving up on it.
