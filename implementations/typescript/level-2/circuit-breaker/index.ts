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
  /** Callback on state transitions. One that throws changes nothing: it is dropped. */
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

    // A limit that is not a number, or below 1, counts as 1; a wait that is not a number, or
  // below 0, counts as 0. Otherwise a NaN limit made a breaker that could never open.
  const atLeastOne = (n: number): number => (typeof n !== 'number' || Number.isNaN(n) || n < 1 ? 1 : n)
  const failMax = atLeastOne(failureThreshold)
  const succMax = atLeastOne(successThreshold)
  const wait = typeof timeout !== 'number' || Number.isNaN(timeout) || timeout < 0 ? 0 : timeout

  let state: CircuitState = 'closed'
  let failureCount = 0
  let successCount = 0
  let lastStateChangeTime = now()
  // Every change of state starts a new epoch. A call that started in an older epoch has
  // nothing to say about the present one: its result is passed on but not counted.
  let epoch = 0
  // In half-open, one trial at a time. Others are refused as if the breaker were open.
  let trialInFlight = false

  const changeState = (next: CircuitState): void => {
    const prev = state
    if (prev === next) return
        state = next
    lastStateChangeTime = now()
    epoch++
    trialInFlight = false
    // The counts belong to the new state before anyone hears of the change. They were set after
    // the callback: one that threw left a breaker just closed with its old failures counted, and
    // the next single failure opened it again.
    if (next !== 'open') successCount = 0
    if (next === 'closed') failureCount = 0
    tell(prev, next)
  }

  // A callback that fails changes nothing: not the breaker, and not the answer of the call that
  // happened to bring the change about.
  const tell = (from: CircuitState, to: CircuitState): void => {
    try {
      const heard = onStateChange?.(from, to) as unknown
      if (heard !== null && typeof heard === 'object' && typeof (heard as Promise<unknown>).then === 'function') {
        ;(heard as Promise<unknown>).then(undefined, () => {})
      }
    } catch { /* it has nowhere to go */ }
  }

  const checkState = (): void => {
    if (state === 'open' && now() - lastStateChangeTime >= wait) {
      changeState('half-open')
    }
  }

  const onSuccess = (): void => {
    if (state === 'half-open') {
      successCount++
      if (successCount >= succMax) changeState('closed')
    } else if (state === 'closed') {
      failureCount = 0
    }
  }

  const onFailure = (): void => {
    if (state === 'half-open') {
      changeState('open')
    } else if (state === 'closed') {
      failureCount++
      if (failureCount >= failMax) {
        changeState('open')
      }
    }
  }

  const call = ((...args: Parameters<T>): ReturnType<T> => {
        checkState()

    if (state === 'open' || (state === 'half-open' && trialInFlight)) {
      throw new CircuitBreakerOpenError()
    }

    const started = epoch
    const isTrial = state === 'half-open'
    if (isTrial) trialInFlight = true
    const settle = (ok: boolean): void => {
      if (started !== epoch) return
      if (isTrial) trialInFlight = false
      if (ok) onSuccess()
      else onFailure()
    }

    let result: any
    try {
      result = fn(...args)
    } catch (error) {
      settle(false)
      throw error
    }

    if (result && typeof result === 'object' && typeof result.then === 'function') {
      return (result as Promise<unknown>).then(
        (value) => { settle(true); return value },
        (error) => { settle(false); throw error },
      ) as ReturnType<T>
    }

    settle(true)
    return result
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
      epoch++ // calls still in flight belong to before the reset
      trialInFlight = false
    },
    forceOpen(): void {
      changeState('open')
    },
  }
}

export default { circuitBreaker, CircuitBreakerOpenError }
