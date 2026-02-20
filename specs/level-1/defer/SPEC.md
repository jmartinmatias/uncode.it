# SPEC: defer

## Purpose
Schedule a function for later execution. The "do this next" primitive — defers work to the next tick, a specific delay, or an idle period.

## Interface (pseudocode)
```
defer(fn, delayMs?) → { promise, cancel }

Where:
  fn: () → A
  delayMs: number (optional, default 0 — next tick)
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
- Multiple defers are independent — each gets its own timer
