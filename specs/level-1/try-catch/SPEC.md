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
