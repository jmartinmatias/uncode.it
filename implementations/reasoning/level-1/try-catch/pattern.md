---
reviewed: 2026-11-23
---

# Try-Catch — Reasoning Pattern

## Pattern
Attempt a line of reasoning, and if it fails, transform the failure into a recoverable outcome rather than letting it propagate.

## Structure
```
Given: [a reasoning approach that might fail + a recovery strategy]
Apply: [attempt the approach; if it fails, apply the recovery strategy to the failure]
Yield: [either the successful result or the recovered alternative]
```

## When to Use
- When an approach might not work but you can do something useful with the failure
- When you want to contain the blast radius of a bad assumption
- When converting errors into information rather than dead ends
- When graceful degradation is better than catastrophic failure

## How It Works
1. Define the primary reasoning approach
2. Define a handler that takes the failure (and the original input) and produces an alternative result
3. Attempt the primary approach
4. If it succeeds, return the result directly
5. If it fails, invoke the handler with both the error and the original input — the handler has full context for recovery

## Example
Estimating a project timeline. Primary approach: break into tasks and sum estimated hours. This fails because some tasks are too novel to estimate. Recovery handler: for tasks you can't estimate, use the "three-point estimation" method (optimistic, likely, pessimistic) and take the weighted average. The failure ("I can't estimate this") is transformed into a useful output ("Here's a range") rather than a stopped process.

## Failure Modes
- Catching too broadly: hiding real problems by converting all failures to bland defaults
- Recovery handlers that are worse than the original failure
- Using try-catch to suppress problems instead of addressing them
- The handler itself failing — that error propagates unhandled, so handlers must be robust

## Composes With
- **pipe**: Wrap individual pipeline steps so one failure doesn't break the chain
- **fallback**: Fallback tries different approaches; try-catch transforms the failure of one approach
- **guard**: Guard prevents bad input; try-catch handles bad results
- **tap**: Log the error in the handler before recovering, preserving the audit trail

## Error Model Variations
"Failure" means different things depending on the execution model. The behavioral contract is the same — capture failure and transform it — but what counts as "failure" varies:

- **Exception model** (throw/catch): Failure is signaled by interrupting normal control flow. The handler intercepts the interruption. Common in Python, TypeScript, Java.
- **Error-return model** (value-based errors): Failure is a value returned alongside the result — `(result, error)`. No interruption. The handler checks the error value. Common in Go.
- **Panic model**: Failure is a catastrophic signal that unwinds the call stack. Catching it requires special syntax. Use sparingly — panics indicate programmer error, not expected failure.

All three are valid implementations of try-catch semantics. The reasoning pattern is agnostic to which model is used — what matters is that failure is captured, the original input is available to the handler, and an alternative result is produced.

When working across systems that use different error models, try-catch is the translation layer: convert an exception into a `result`, or convert an error-return into a raised exception, depending on which model the surrounding code expects.

## Async Execution
Try-catch applies equally to async operations. The only difference is that the failure may arrive later — after an awaited operation resolves. The handler is invoked with the same contract: the error and the original input. The result is an async value that resolves to either the primary outcome or the recovered alternative.

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`tryCatch_*`) on a model; implementations are tested against them.
- **A result passes through untouched**, and the recovery step is not run. An empty, zero or "no" result is still a result.
- **On failure, what comes out is exactly what the recovery step gives**, for that error and the original input. It runs once.
- **A recovery step that fails is not hidden**: its failure is what comes out, not the original one.
- **A recovery step that only passes the error on changes nothing**; one that always recovers means the whole never fails.
- Work that hands back a promise of a result has not finished: if it fails later, a plain try-catch never sees it. Wait for the work before judging it.

## Antidote
**guard** — When try-catch is being used to recover from foreseeable problems, guard prevents those problems from occurring in the first place.
