# circuit-breaker — Fault Tolerance

## Core Operations

#### `circuitBreaker(fn, options) → fn`
Wrap function with circuit breaker.
```
circuitBreaker(fetchAPI, { failureThreshold: 5, timeout: 60000 })
```

#### States: closed → open → half-open → closed

#### Options
- `failureThreshold: n` — open after n failures
- `successThreshold: n` — close after n successes in half-open
- `timeout: ms` — when to retry (half-open)

## Holdout Scenarios
1. Closed (normal): requests pass through
2. Open (broken): requests fail fast
3. Half-open: test single request
4. State transitions
5. Reset on success
