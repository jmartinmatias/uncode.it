# SPEC: circuit-breaker

## Purpose
Fail fast after repeated failures. Prevents cascading failures by stopping calls to a known-broken dependency. Three states: closed (normal), open (blocking), half-open (testing recovery).

## Composed From (Level 0-1)
- `retry` (Level 1) — controlled retry in half-open state
- `guard` (Level 1) — check state before allowing call
- `memo` (Level 1) — remember failure count and state
- `try-catch` (Level 1) — capture call outcomes
- `timeout` (Level 1) — time-bound calls

## Interface (pseudocode)
```
circuitBreaker(fn, options) → function(input) → Promise<Result<A, E>>

Options:
  failureThreshold: number (default 5 — failures before opening)
  resetTimeMs: number (default 30000 — time before trying half-open)
  timeoutMs: number (optional — per-call timeout)
  onStateChange: (from, to) → void (optional — monitoring callback)
```

## Behavior
- **Closed** (normal): calls pass through to fn. Failures increment counter.
- When failures reach threshold: transitions to **Open**
- **Open**: all calls fail immediately with CircuitOpenError (fn not called)
- After resetTimeMs: transitions to **Half-Open**
- **Half-Open**: allows ONE call through. If it succeeds → Closed (counter reset). If it fails → Open (timer restarts)
- Success in Closed state resets failure counter to 0
- Returns Result: ok(value) or error(reason)
- Never throws — errors captured in Result
- State is per-instance (not global)
- Provides .state() → 'closed' | 'open' | 'half-open'
- Provides .reset() → force back to Closed
- Composable: returns a function, pipeable
