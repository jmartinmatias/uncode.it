# SPEC: try-catch

## Purpose
Structured error capture and recovery. Wraps a function so that failures are caught and transformed rather than propagated. Unlike retry (which repeats), try-catch transforms the failure into a recoverable value or alternative path.

## Interface (pseudocode)
```
tryCatch(fn, handler) → function(input) → result | handlerResult

Where:
  fn: A → B (may throw)
  handler: (error, input: A) → C
  result: tryCatch(fn, handler)(input: A) → B | C
```

## Behavior
- Executes `fn` with the input
- If `fn` succeeds, returns the result directly
- If `fn` throws/errors, calls `handler(error, originalInput)` and returns its result
- Handler receives both the error AND the original input (enables recovery with context)
- The handler itself may throw — that error propagates unhandled
- Async variant: `tryCatchAsync` — handles promise-returning functions
- Must not swallow errors silently — handler is always explicit
- Composable: tryCatch(fn, handler) returns a plain function, pipeable

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **A result passes through unchanged**, and the handler is not run. An empty, zero or false result is still a result.
- **On failure the caller gets exactly what the handler gives** for that error and the original input. The handler runs once.
- **A handler that fails is not hidden**: its failure is what comes out, not the original one.
- **A handler that passes the error on changes nothing**; a handler that always recovers means the call never fails.
- **Whatever the function or the handler returns is waited for** in the async variant: a plain function that returns a promise or coroutine is run to its end, so its failure reaches the handler.
- The plain (not async) variant does not wait: a function that hands back a promise has "succeeded" as far as it can tell, and its later failure never reaches the handler. Use the async variant for such functions.
