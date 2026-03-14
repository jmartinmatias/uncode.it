/**
 * circuit-breaker — Level 2 Primitive
 * Fault tolerance via the circuit breaker pattern.
 * States: closed (normal) → open (fail-fast) → half-open (probe) → closed.
 *
 * Design notes:
 * - The generic constraint `T extends (...args: any[]) => any` uses `any[]`
 *   intentionally: this is the standard TypeScript idiom for "any callable",
 *   matching the built-in `Parameters<T>` / `ReturnType<T>` utility types.
 *   Using `unknown[]` would break call-site type inference.
 * - `Date.now()` is used directly for simplicity. For testing with controlled
 *   time, inject a custom clock via the `now` option, or use fake timers
 *   (e.g. `vi.useFakeTimers()`, `sinon.useFakeTimers()`).
 */

// ─── Types ───────────────────────────────────────────────────────────────────

export type CircuitState = 'closed' | 'open' | 'half-open'

export interface CircuitBreakerOptions {
  /** Number of failures before opening the circuit. Default: 5. */
  failureThreshold?: number
  /** Number of successes in half-open before closing. Default: 1. */
  successThreshold?: number
  /** Milliseconds to wait before probing (half-open). Default: 60000. */
  timeout?: number
  /** Callback on state transitions. */
  onStateChange?: (from: CircuitState, to: CircuitState) => void
  /** Injectable clock for testability. Default: Date.now. */
  now?: () => number
}

export class CircuitBreakerOpenError extends Error {
  constructor() {
    super('Circuit breaker is open')
    this.name = 'CircuitBreakerOpenError'
  }
}

export interface CircuitBreakerHandle<T extends (...args: any[]) => any> {
  /** Call the wrapped function through the circuit breaker. */
  call: T
  /** Get current state. */
  getState(): CircuitState
  /** Get current failure count. */
  getFailureCount(): number
  /** Manually reset to closed. */
  reset(): void
  /** Manually force open. */
  forceOpen(): void
}

// ─── Implementation ──────────────────────────────────────────────────────────

export function circuitBreaker<T extends (...args: any[]) => any>(
  fn: T,
  options: CircuitBreakerOptions = {},
): CircuitBreakerHandle<T> {
  const {
    failureThreshold = 5,
    successThreshold = 1,
    timeout = 60_000,
    onStateChange,
    now = Date.now,
  } = options

  let state: CircuitState = 'closed'
  let failureCount = 0
  let successCount = 0
  let lastStateChangeTime = now()

  function changeState(next: CircuitState): void {
    const prev = state
    if (prev === next) return
    state = next
    lastStateChangeTime = now()
    onStateChange?.(prev, next)
  }

  function checkState(): void {
    if (state === 'open' && now() - lastStateChangeTime >= timeout) {
      changeState('half-open')
      successCount = 0
    }
  }

  function onSuccess(): void {
    if (state === 'half-open') {
      successCount++
      if (successCount >= successThreshold) {
        changeState('closed')
        failureCount = 0
      }
    } else if (state === 'closed') {
      // Successful call in closed state — reset failure count
      failureCount = 0
    }
  }

  function onFailure(): void {
    if (state === 'half-open') {
      changeState('open')
    } else if (state === 'closed') {
      failureCount++
      if (failureCount >= failureThreshold) {
        changeState('open')
      }
    }
  }

  const call = ((...args: any[]) => {
    checkState()

    if (state === 'open') {
      throw new CircuitBreakerOpenError()
    }

    try {
      const result = fn(...args)

      // Handle async (Promise-returning) functions
      if (result && typeof result === 'object' && typeof result.then === 'function') {
        return (result as Promise<unknown>).then(
          (value) => { onSuccess(); return value },
          (error) => { onFailure(); throw error },
        )
      }

      onSuccess()
      return result
    } catch (error) {
      onFailure()
      throw error
    }
  }) as T

  return {
    call,
    getState(): CircuitState {
      checkState()
      return state
    },
    getFailureCount(): number {
      return failureCount
    },
    reset(): void {
      changeState('closed')
      failureCount = 0
      successCount = 0
    },
    forceOpen(): void {
      changeState('open')
    },
  }
}

export default { circuitBreaker, CircuitBreakerOpenError }
