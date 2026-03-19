/**
 * circuit-breaker — Level 2 Primitive
 * Fault tolerance via the circuit breaker pattern.
 * States: closed (normal) -> open (fail-fast) -> half-open (probe) -> closed.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** The three possible states of a circuit breaker. */
export type CircuitState = 'closed' | 'open' | 'half-open'

/** Configuration for a circuit breaker. */
export interface CircuitBreakerOptions {
  /** Number of failures before opening the circuit. Default: 5. */
  readonly failureThreshold?: number
  /** Number of successes in half-open before closing. Default: 1. */
  readonly successThreshold?: number
  /** Milliseconds to wait before probing (half-open). Default: 60000. */
  readonly timeout?: number
  /** Callback on state transitions. */
  readonly onStateChange?: (from: CircuitState, to: CircuitState) => void
  /** Injectable clock for testability. Default: Date.now. */
  readonly now?: () => number
}

/** Error thrown when the circuit breaker is open. */
export class CircuitBreakerOpenError extends Error {
  constructor() {
    super('Circuit breaker is open')
    this.name = 'CircuitBreakerOpenError'
  }
}

/** Handle returned by `circuitBreaker` to call the wrapped function and inspect state. */
export interface CircuitBreakerHandle<T extends (...args: Parameters<T>) => ReturnType<T>> {
  /** Call the wrapped function through the circuit breaker. */
  readonly call: T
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

/**
 * Wrap a function with a circuit breaker for fault tolerance.
 *
 * When the wrapped function fails `failureThreshold` times, the circuit opens
 * and subsequent calls throw `CircuitBreakerOpenError` immediately. After
 * `timeout` ms the circuit moves to half-open and allows a probe call through.
 * If `successThreshold` probes succeed, the circuit closes again.
 *
 * @example
 * const cb = circuitBreaker(fetchAPI, { failureThreshold: 3, timeout: 10000 })
 * try { await cb.call('/data') } catch (e) { ... }
 */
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

  const changeState = (next: CircuitState): void => {
    const prev = state
    if (prev === next) return
    state = next
    lastStateChangeTime = now()
    onStateChange?.(prev, next)
  }

  const checkState = (): void => {
    if (state === 'open' && now() - lastStateChangeTime >= timeout) {
      changeState('half-open')
      successCount = 0
    }
  }

  const onSuccess = (): void => {
    if (state === 'half-open') {
      successCount++
      if (successCount >= successThreshold) {
        changeState('closed')
        failureCount = 0
      }
    } else if (state === 'closed') {
      failureCount = 0
    }
  }

  const onFailure = (): void => {
    if (state === 'half-open') {
      changeState('open')
    } else if (state === 'closed') {
      failureCount++
      if (failureCount >= failureThreshold) {
        changeState('open')
      }
    }
  }

  const call = ((...args: Parameters<T>): ReturnType<T> => {
    checkState()

    if (state === 'open') {
      throw new CircuitBreakerOpenError()
    }

    try {
      const result = fn(...args)

      if (result && typeof result === 'object' && typeof result.then === 'function') {
        return (result as Promise<unknown>).then(
          (value) => { onSuccess(); return value },
          (error) => { onFailure(); throw error },
        ) as ReturnType<T>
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
    getFailureCount: () => failureCount,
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
