/**
 * retry — Level 1 Primitive
 *
 * Fault-tolerant execution with configurable retry strategies.
 *
 * **Design decisions:**
 * - `maxAttempts` defaults to 3 and is capped at 50 to prevent accidental
 *   infinite retry loops. For unbounded retries, use a loop with `shouldRetry`.
 * - Not curried: retry wraps an operation, not a data transform. It does not
 *   compose in `pipe` — use `tryCatch` + `fallback` for composable error recovery.
 * - Backoff strategies: `fixed`, `exponential` (2^attempt * delay), `linear`
 *   (attempt * delay). Default is `exponential` with 1000ms base delay.
 */

/** Maximum allowed value for `maxAttempts` to prevent runaway retries. */
const MAX_ATTEMPTS_CAP = 50

export interface RetryOptions {
  /** Maximum number of attempts (default: 3, capped at 50). */
  maxAttempts?: number
  /** Base delay in milliseconds between retries (default: 1000). */
  delayMs?: number
  /** Backoff strategy (default: 'exponential'). */
  backoff?: 'fixed' | 'exponential' | 'linear'
  /** Return false to stop retrying early. */
  shouldRetry?: (error: unknown, attempt: number) => boolean
  /** Called after each failed attempt (before delay). */
  onRetry?: (error: unknown, attempt: number) => void
}

function computeDelay(delayMs: number, backoff: 'fixed' | 'exponential' | 'linear', attempt: number): number {
  switch (backoff) {
    case 'fixed':       return delayMs
    case 'exponential': return delayMs * Math.pow(2, attempt)
    case 'linear':      return delayMs * attempt
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

/**
 * Execute `operation`, retrying on failure according to `options`.
 *
 * @param operation - The function to attempt
 * @param options - Retry configuration
 * @returns The result of the first successful attempt
 * @throws The last error if all attempts fail
 */
export async function retry<T>(
  operation: () => T | Promise<T>,
  options: RetryOptions = {}
): Promise<T> {
  const {
    maxAttempts: rawMaxAttempts = 3,
    delayMs = 1000,
    backoff = 'exponential',
    shouldRetry = () => true,
    onRetry,
  } = options

  const maxAttempts = Math.min(Math.max(1, rawMaxAttempts), MAX_ATTEMPTS_CAP)

  let lastError: unknown

  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      return await operation()
    } catch (error) {
      lastError = error
      const isLastAttempt = attempt === maxAttempts
      if (isLastAttempt || !shouldRetry(error, attempt)) {
        break
      }
      if (onRetry) {
        onRetry(error, attempt)
      }
      const delay = computeDelay(delayMs, backoff, attempt)
      if (delay > 0) {
        await sleep(delay)
      }
    }
  }

  throw lastError
}

export default { retry }
