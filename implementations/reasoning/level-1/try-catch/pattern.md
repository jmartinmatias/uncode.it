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

## Antidote
**guard** — When try-catch is being used to recover from foreseeable problems, guard prevents those problems from occurring in the first place.
