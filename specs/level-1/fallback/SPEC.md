# SPEC: fallback

## Purpose
Try the primary function; if it fails, try alternatives in order. Unlike retry (which repeats the same function), fallback tries different functions. The first one that succeeds wins.

## Interface (pseudocode)
```
fallback(fn1, fn2, ..., fnN) → function(input) → result

Where:
  fn1..fnN: A → B (any may throw)
  result: the return value of the first fn that doesn't throw
```

## Behavior
- Executes fn1 with input
- If fn1 succeeds, returns result immediately — fn2..fnN never execute
- If fn1 throws, tries fn2 with the SAME original input
- Continues until one succeeds or all fail
- If all fail, throws the LAST error (not the first — the last attempt is most relevant)
- Async variant: `fallbackAsync` — handles promise-returning functions
- Empty fallback (no functions): throws TypeError
- Single function fallback: equivalent to calling that function directly
- Composable: returns a plain function, pipeable

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **The first success wins.** The result is that of the first function that succeeds, and no function after it is run.
- **At least one function is run, never more than there are, each at most once, in order.**
- **What comes out is the outcome of the last function run.** When all fail, that is the last error, not the first.
- **It succeeds exactly when at least one of its functions does.**
- **A result that is empty, zero or false is still a result.** Only a failure moves on to the next function.
- **Whatever a function returns is waited for** in the async variant: a plain function that returns a promise or coroutine is run to its end, and its failure moves on to the next function.
- A fallback of two functions is a try-catch whose handler ignores the error; retry is a fallback onto the same work again.
- The plain (not async) variant does not wait: a function that hands back a promise has "succeeded" as far as it can tell. Use the async variant for such functions.
