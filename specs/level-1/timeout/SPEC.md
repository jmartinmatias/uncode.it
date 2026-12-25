# SPEC: timeout

## Purpose
Bounded execution primitive. Wraps an async operation with a time limit. If the operation doesn't complete within the limit, it fails.

## Interface (pseudocode)
```
timeout(operation, ms, options?) → result (or throws TimeoutError)

Where:
  operation:   () → result (async/concurrent)
  ms:          integer (milliseconds)
  options:
    onTimeout: () → void (cleanup callback)
    message:   string (custom error message)
```

## Behavior
- Starts operation and a timer simultaneously
- If operation completes before timer: returns result, cancels timer
- If timer fires first: fails with TimeoutError, calls onTimeout if provided
- TimeoutError must be a distinct, identifiable error type
- Must not leak the timer if operation completes first
- Must not suppress the operation's own errors
- ms <= 0: fails immediately with TimeoutError. So does a limit that is not a number
- A limit longer than one timer can hold is kept (TypeScript: about 24.8 days; Python, Go: about 292 years, and such a limit counts as that). An infinite limit is no limit
- Composable with retry: retry(() => timeout(op, 1000)) should work naturally

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **One outcome.** Every call ends in exactly one of: the operation's result, the operation's own error, or TimeoutError. Whichever comes first wins; anything that arrives later changes nothing.
- **The limit is a limit.** The caller gets its TimeoutError at about `ms`, even when the operation is still running. The operation is not stopped: it keeps running in the background unless the caller cancels it (Go: TimeoutWithContext).
- Go: a panic in the operation is the operation's error, before the limit and after it. Its goroutine is its own, so nobody else could recover the panic.
- **The operation's own error is never renamed.** Whether the limit passed is decided by the clock, never by the kind of error. An operation that fails in time with its own timeout error (a socket timeout, say) fails with that error, and onTimeout is not called.
- **ms <= 0 does not start the operation.**
- **Whatever the operation hands back is waited for, under the same limit**: a plain function that returns a promise or coroutine is run to its end, not handed back.
- **A failing onTimeout still ends the call.** The call then fails with onTimeout's error. (Go: a panic in onTimeout propagates, as panics do.)
- A tie, the operation finishing at the very instant of the limit, may go either way.

## Outside the model, and fixed by each implementation (25 Dec 2026)
- Python, Go, TypeScript: abandoned work never delays the limit of other work.
- Python's `race_with_timeout` follows the rules above: the first work to end wins, its own error comes out as it is, and with ms <= 0 nothing is started.

### Still different from the rules, not changed
- **Python cancels a coroutine at the limit**; a plain function runs on in its thread, as the rules say. `implementations/reasoning/level-1/timeout/SCENARIOS.md` S4 asks for the cancelling, this file for the running on. Waits on the owner.
- **Python cannot limit a coroutine that blocks its event loop** (a `time.sleep` inside an `async def`): the caller waits until it ends.
- **Go, TimeoutWithContext:** on a machine that stalls at the wrong moment, work that watches its context can hand back the context's error in place of TimeoutError. Seen 1 to 5 times in 20,000 calls of 1 ms made at once.
