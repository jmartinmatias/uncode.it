# SPEC: timeout

## Purpose
Bounded execution primitive. Wraps an async operation with a time limit. If the operation doesn't complete within the limit, it fails.

## Interface (pseudocode)
```
timeout(operation, ms, options?) → result (or throws TimeoutError)

Where:
  operation:   (stop) → result (async/concurrent); stop is how it is told to stop, below
  ms:          integer (milliseconds)
  options:
    onTimeout: () → void (cleanup callback)
    message:   string (custom error message)
```

## Behavior
- Starts operation and a timer simultaneously
- If operation completes before timer: returns result, cancels timer
- If timer fires first: tells the operation to stop, calls onTimeout if provided, fails with TimeoutError
- TimeoutError must be a distinct, identifiable error type
- Must not leak the timer if operation completes first
- Must not suppress the operation's own errors
- ms <= 0: fails immediately with TimeoutError. So does a limit that is not a number
- A limit longer than one timer can hold is kept (TypeScript: about 24.8 days; Python, Go: about 292 years, and such a limit counts as that). An infinite limit is no limit
- Composable with retry: retry(() => timeout(op, 1000)) should work naturally

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **One outcome.** Every call ends in exactly one of: the operation's result, the operation's own error, or TimeoutError. Whichever comes first wins; anything that arrives later changes nothing.
- **The limit is a limit.** The caller gets its TimeoutError at about `ms`, even when the operation is still running.
- **At the limit the work is told to stop** (25 Dec 2026; "Telling the work to stop", below). It is told exactly when it was started and the limit passed before it ended.
- Go: a panic in the operation is the operation's error, before the limit and after it. Its goroutine is its own, so nobody else could recover the panic.
- **The operation's own error is never renamed.** Whether the limit passed is decided by the clock, never by the kind of error. An operation that fails in time with its own timeout error (a socket timeout, say) fails with that error, and onTimeout is not called.
- **ms <= 0 does not start the operation.**
- **Whatever the operation hands back is waited for, under the same limit**: a plain function that returns a promise or coroutine is run to its end, not handed back.
- **A failing onTimeout still ends the call.** The call then fails with onTimeout's error. (Go: a panic in onTimeout propagates, as panics do.)
- A tie, the operation finishing at the very instant of the limit, may go either way.

## Telling the work to stop (25 Dec 2026)
The owner's decision. Until then this file said that the operation keeps running in the background. That was so for everything but Python's coroutine functions and Go's TimeoutWithContext.

| Language | How the work is told |
|---|---|
| Python | Async work is cancelled (`asyncio.CancelledError`), also when a plain function hands it back. A plain function asks `cancelled()`, which says True once the limit has passed; so does a function that async work gives to `asyncio.to_thread` |
| TypeScript | The operation is given an `AbortSignal`, aborted with the TimeoutError as its reason: `timeout((signal) => fetch(url, { signal }), 1000)` |
| Go | `TimeoutWithContext`: the context is done. `Timeout` gives its work nothing to look at |
| Rust | `timeout_cancellable` and `timeout_cancellable_with` give the work a `Cancel` to ask. `timeout` and `timeout_with` give it nothing to look at |

- **No language can stop a plain function that never looks.** It runs to its end, and what it gives is dropped.
- **The answer does not wait for the work, nor change with it.** The outcome is settled first; what the work does once it is told comes too late to be an answer. It is told before onTimeout runs, and also when onTimeout fails.
- **Work that ends in time is never told.** (Go: a context ends when TimeoutWithContext returns, as contexts do.)
- **A limit inside a limit.** Python: when the outer limit passes, the work of the inner one is told too, also through a loop of its own; so it is when a call of `timeout_async` is itself cancelled. In Go and TypeScript it is passed on by handing the context or the signal on. Rust's inner work asks the outer `Cancel`.
- Python's `race_with_timeout` tells those that lost, and at the limit all of them.

## Outside the model, and fixed by each implementation (25 Dec 2026)
- Python, Go, TypeScript: abandoned work never delays the limit of other work.
- Python's `race_with_timeout` follows the rules above: the first work to end wins, its own error comes out as it is, and with ms <= 0 nothing is started.

### Where Python runs a coroutine function (25 Dec 2026)
`timeout` and `race_with_timeout` run it on an event loop on a daemon thread, no longer on the caller's own thread. So the limit holds also when it blocks that loop (a `time.sleep` inside an `async def`) or waits for a thread it started with `asyncio.to_thread`. Such a function can ask `cancelled()` and end. What follows from it:
- At the limit the caller does not wait for the coroutine to clean up, nor does a race wait for those that lost. For a plain function it was always so. A coroutine that ends in time has its loop closed before `timeout` gives its answer, as before.
- Work that is tied to the caller's own thread (a `sqlite3` connection opened there, say), or whose cleaning up must be over before the call returns, takes `asyncio.run(timeout_async(operation, ms))`.
- The coroutine functions of one race share an event loop, since they may wait for each other. One that blocks it holds up the others, but neither the plain functions nor the limit.
- As before, a coroutine function sees the caller's context variables, and is refused with a RuntimeError where an event loop is running already: `timeout_async` is for that.

### Still different from the rules, not changed
- **Inside an event loop, Python cannot limit a coroutine function that blocks that loop.** `timeout_async`, and `with_timeout` on a coroutine function, wait on the very loop that is blocked, so no limit can pass there until the work ends. Hand the blocking part over as a plain function: that runs on a thread of its own.
- A Python program that ends waits for every thread started with `asyncio.to_thread`, whatever limit was on it. That is Python's rule, not this brick's.
