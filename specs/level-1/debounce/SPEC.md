# SPEC: debounce

## Purpose
Delay execution until input settles. If called again before the delay expires, reset the timer. Only the last call within a burst fires. The "wait for calm" primitive.

## Interface (pseudocode)
```
debounce(fn, delayMs) → function(...args) → void

Where:
  fn: (...args) → void
  delayMs: number (milliseconds to wait after last call)
```

## Behavior
- First call: starts a timer for delayMs
- If called again before timer expires: cancel previous timer, start new one
- When timer expires: calls fn with the arguments from the LAST call
- Only one invocation of fn per "burst" of calls
- Returns void (debounced functions are fire-and-forget for side effects)
- Provides .cancel() method — cancels pending execution
- Provides .flush() method — executes immediately if pending, then cancels timer
- Leading option: debounce(fn, delayMs, { leading: true }) — fires on first call, then waits
- Default is trailing (fires after quiet period)
- Timer is per-instance (not global)
