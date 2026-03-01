/**
 * retry — Level 1 Primitive
 * Fault-tolerant execution with configurable retry strategies
 */

export interface RetryOptions {
  maxAttempts?: number
  delayMs?: number
  backoff?: 'fixed' | 'exponential' | 'linear'
  shouldRetry?: (error: unknown, attempt: number) => boolean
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

export async function retry<T>(
  operation: () => T | Promise<T>,
  options: RetryOptions = {}
): Promise<T> {
  const {
    maxAttempts = 3,
    delayMs = 1000,
    backoff = 'exponential',
    shouldRetry = () => true,
    onRetry,
  } = options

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
