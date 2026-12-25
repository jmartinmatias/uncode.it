# SPEC: defer

## Purpose
Schedule a function for later execution. The "do this next" primitive: defers work to the next tick, a specific delay, or an idle period.

## Interface (pseudocode)
```
defer(fn, delayMs?) → { promise, cancel }

Where:
  fn: () → A
  delayMs: number (optional, default 0: next tick)
  promise: Promise<A> (resolves with fn's return value)
  cancel: () → void (prevents execution if not yet run)
```

## Behavior
- Schedules fn for execution after delayMs (default: 0 / next tick)
- Returns a promise that resolves with fn's return value
- Returns a cancel function that prevents execution if fn hasn't run yet
- If cancelled, promise rejects with a CancelledError
- If fn throws, promise rejects with that error
- delayMs = 0: next microtask/tick (not synchronous)
- fn is called exactly once (or never if cancelled)
- Multiple defers are independent: each gets its own timer

## Rules proved in Lean and checked in every language (24 Nov 2026)
The model: one piece of work, due delayMs after the call; cancel may be called at any times, given in time order. The model is close to the definition; its worth is that every language is checked against the same one.
- **Not cancelled: fn runs exactly once, exactly delayMs after the call, never earlier.**
- **The promise gives fn's own value, or fn's own error, unchanged.**
- **Cancelled in time: fn never runs, and the promise rejects at once**, at the cancel, not after the delay.
- **A delay of zero is still later**: a cancel in the same turn as the call prevents fn.
- **A cancel after fn ran changes nothing.** The result stays.
- **fn runs at most once, whatever is cancelled and when.**
- **fn did not run exactly when some cancel came in time.** "Cancelled" is reported only when fn did not run.
- **Cancelling again changes nothing.**

Outside the model, and fixed by each implementation:
- The delay counts from the call to defer, and fn runs whether or not anybody awaits the promise. (Python, outside a running event loop: there is nothing to start a timer on, so it starts at the first await.)
- The promise can be awaited any number of times and gives the same result.
- A delay that is not a number, or is below zero, counts as 0. A delay longer than one timer can hold is waited in full (TypeScript) or as long as a timer can (Go). An infinite delay never runs; it can only be cancelled.
- A cancel that nobody awaits is safe: it is not reported as an unhandled error.
- If fn returns a promise (an awaitable), it is waited for.
- Giving up on the await (Python: `asyncio.wait_for`, a cancelled task) does not cancel the work; only cancel does.
- Whatever error fn ends with settles the promise, also one that means "cancelled" or "exit" (Python).

Rust and lunna hold the model itself, with time handed in as a number. In Rust the work is an FnOnce, so the compiler guarantees it cannot run twice.
