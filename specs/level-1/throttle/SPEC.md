# SPEC: throttle

## Purpose
Limit execution frequency. Guarantees fn runs at most once per interval, no matter how often called. The "rate limiter" primitive.

## Interface (pseudocode)
```
throttle(fn, intervalMs) → function(...args) → void

Where:
  fn: (...args) → void
  intervalMs: number (minimum time between executions)
```

## Behavior
- First call: executes fn immediately
- Subsequent calls within intervalMs: ignored (default) or queued for trailing edge
- After intervalMs passes: next call is allowed
- Leading (default): fires on the first call of each interval
- Trailing option: throttle(fn, intervalMs, { trailing: true }) — also fires at end of interval with last args
- Both leading and trailing can be true (fire at start AND end of each interval)
- Provides .cancel() method — cancels any pending trailing execution
- Returns void
- Timer is per-instance

## Rules proved in Lean and checked in every language (24 Nov 2026)
The model is the debounce machine with one difference: a call inside the interval does not move its end. Time is a number that only goes up.
- **Two firings are never closer than intervalMs.** In every mode, whatever is called or cancelled, in any order. This is the point of the brick.
- **The first call fires at once** (leading, the default).
- **A call inside the interval is ignored** (without trailing).
- **A call after the interval fires at once**, like a first call.
- **An interval of zero: every call fires.**
- **With trailing: of the calls inside the interval, the last one fires, when the interval ends.**
- **The trailing firing starts the next interval.** A call just after it waits; it does not fire at once.
- **Cancel drops the waiting call.** Nothing fires when the interval ends.
- **Cancel does not reopen the gate.** A call still inside the interval stays ignored.
- **Leading off, trailing on: the first call does not fire at once**; the last of the interval fires at its end.
- **It never fires more often than it was called, and never invents an argument.**

Outside the model, and fixed by each implementation:
- An interval that is not a number, or is below zero, counts as 0. An infinite interval lets one call through, ever. An interval longer than one timer can hold still holds (TypeScript).
- "Never fired yet" is its own state, not time zero: the first call fires however long the interval is.
- A timer can run a little early or late. Early: it waits out the rest. Late: the waiting call goes first, and the call that found it waits in the interval that firing opens. That call is in line before the function runs, so an error does not lose it, and a call or a cancel made by the function comes after it.
- **Python and Go count the interval from the moment the function comes back** (Python 24 Nov 2026, Go 25 Dec 2026). Deciding to fire and running are not the same instant, and seen from inside the function two runs could be a hair closer than the interval: 29.93 ms on 30 was measured in Python, 29.998 ms in Go. Now the next run cannot start sooner than one interval after the last one ended. With a slow function the throttle is a little slower for it. Until 25 Dec 2026 this did not hold for a function slower than the interval: a second run could start while the first still ran. A function that never comes back now keeps the gate shut. TypeScript still counts from the decision, which there is the line before the call; the same hair is possible and has not been measured.
- With leading and trailing both off, nothing ever fires.
- fn is called with nothing locked, so it may call the throttled function or cancel from inside itself. A function that throws still closes the gate.

Rust and lunna hold the machine itself, with time handed in as a number.
