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

## Rules proved in Lean and checked in every language (24 Nov 2026)
The model is a small machine that holds a timer and at most one waiting call. Time is a number that only goes up; a call that arrives exactly when the timer runs out starts a new burst.
- **One call fires once, exactly delayMs later, with its own arguments.**
- **A second call inside the waiting time replaces the first.** Only the second fires, delayMs after it.
- **A burst of any length fires exactly once**, with the last call's arguments, delayMs after the last call.
- **Calls far enough apart all fire**, each delayMs after its own call.
- **Cancel fires nothing.**
- **Flush fires the waiting call at once, and only once.** The timer does not fire it again. With nothing waiting, flush does nothing.
- **It never fires more often than it was called**, whatever the order of calls, cancels and flushes.
- **It never invents an argument**: whatever it fires with was handed to it in some call.
- **Leading, one call: it fires at once, and not a second time when the timer runs out.**
- **Leading, a burst: the first call fires at once, the last later one when the burst ends** (S7). The calls in between do not fire.
- **Leading: flush and cancel end the burst**, so the next call fires at once again.

Outside the model, and fixed by each implementation:
- A delay that is not a number, or is below zero, counts as 0. An infinite delay never fires by the clock, only by flush. A delay longer than one timer can hold is still waited in full (TypeScript) or counts as infinite (Python).
- A timer that was replaced, cancelled or flushed after it had already started to fire must not fire the newer call early (Python, Go: real threads).
- fn is called with nothing locked, so it may call the debounced function, cancel or flush from inside itself.
- If fn throws on a timer, nobody is there to catch it: handle errors inside fn.

Rust and lunna hold the machine itself, with time handed in as a number: lunna has no clock, and the Rust one is the piece a caller with a real clock drives.
