/**
 * retry -- Level 1 Primitive
 *
 * Fault-tolerant execution with configurable retry strategies.
 * Supports fixed, linear, and exponential backoff.
 */

/** The most attempts one call makes, whatever `maxAttempts` says. SPEC.md names this cap. */
const MAX_ATTEMPTS_CAP = 50

/** Configuration for retry behavior. */
export interface RetryOptions {
  /** Maximum number of attempts (default: 3, at least 1, capped at 50). */
  readonly maxAttempts?: number
  /** Base delay in milliseconds between retries (default: 1000). */
  readonly delayMs?: number
  /** Backoff strategy (default: 'exponential'). */
  readonly backoff?: 'fixed' | 'exponential' | 'linear'
  /** Return false to stop retrying early. Receives `(error, attempt)`. */
  readonly shouldRetry?: (error: unknown, attempt: number) => boolean
  /** Called after each failed attempt, before the delay. Receives `(error, attempt)`. */
  readonly onRetry?: (error: unknown, attempt: number) => void
}

/** Backoff strategies: compute delay for a given attempt. */
const backoffStrategies: Record<string, (base: number, attempt: number) => number> = {
  fixed: (base) => base,
  // the wait after attempt k is base * 2^(k-1): base, 2 base, 4 base (spec, and the same in Python and Go)
  exponential: (base, attempt) => base * 2 ** (attempt - 1),
  linear: (base, attempt) => base * attempt,
}

/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

/** Waits in full, in slices one timer can hold; an endless delay never comes back. Before, a delay
 * above about 24.8 days was no delay: the next attempt came after 1 ms. */
const sleep = (ms: number): Promise<void> =>
  new Promise((resolve) => {
    const arm = (remaining: number): void => {
      if (remaining === Infinity) return
      const slice = Math.min(remaining, MAX_TIMER_MS)
      setTimeout(() => (remaining > slice ? arm(remaining - slice) : resolve()), slice)
    }
    arm(ms)
  })

/**
 * Execute `operation`, retrying on failure according to `options`.
 *
 * @param operation - The function to attempt (sync or async)
 * @param options - Retry configuration
 * @returns The result of the first successful attempt
 * @throws The last error if all attempts fail
 */
export const retry = async <T>(
  operation: () => T | Promise<T>,
  options: RetryOptions = {},
): Promise<T> => {
  const {
    maxAttempts: rawMax = 3,
    delayMs = 1000,
    backoff = 'exponential',
    shouldRetry = () => true,
    onRetry,
  } = options

  // At least one attempt is always made. A value that is not a number (NaN) falls back to the
  // default; before, it made the loop run zero times and the call threw `undefined`.
  const wanted = Number.isFinite(rawMax) ? Math.floor(rawMax) : 3
  const maxAttempts = Math.min(Math.max(1, wanted), MAX_ATTEMPTS_CAP)
  const computeDelay = backoffStrategies[backoff] ?? backoffStrategies.exponential
  let lastError: unknown

  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      return await operation()
    } catch (error) {
      lastError = error
      if (attempt === maxAttempts || !shouldRetry(error, attempt)) break
      onRetry?.(error, attempt)
      const delay = computeDelay(delayMs, attempt)
      if (delay > 0) await sleep(delay)
    }
  }

  throw lastError
}

export default { retry }
