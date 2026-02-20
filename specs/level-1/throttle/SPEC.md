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
