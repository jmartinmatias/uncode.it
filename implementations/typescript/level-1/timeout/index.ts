/**
 * timeout -- Level 1 Primitive
 *
 * Bounded execution: wraps an async operation with a time limit.
 * Composable with retry: `retry(() => timeout(op, 1000))` works naturally.
 */

/** Distinct error type for timed-out operations. */
export class TimeoutError extends Error {
  override readonly name = 'TimeoutError'
  constructor(message?: string) {
    super(message ?? 'Operation timed out')
  }
}

/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

/** Options for configuring timeout behavior. */
export interface TimeoutOptions {
  /** Cleanup callback invoked when the timer fires. */
  readonly onTimeout?: () => void
  /** Custom error message for the TimeoutError. */
  readonly message?: string
}

/**
 * Execute `operation` with a time limit of `ms` milliseconds.
 *
 * @param operation - The function to execute (sync or async)
 * @param ms - Time limit in milliseconds. Values <= 0, and a limit that is not a number, fail
 *   immediately. A limit longer than one timer can hold (about 24.8 days) is kept in full;
 *   Infinity is no limit. Before, both failed after 1 ms.
 * @param options - Optional `onTimeout` callback and custom `message`
 * @returns The operation's result if it completes in time
 * @throws TimeoutError if the operation exceeds the time limit
 * @throws The operation's own error if it fails before the timeout
 */
export const timeout = async <T>(
  operation: () => T | Promise<T>,
  ms: number,
  options?: TimeoutOptions,
): Promise<T> => {
  if (ms <= 0 || Number.isNaN(ms)) {
    options?.onTimeout?.()
    throw new TimeoutError(options?.message)
  }

  return new Promise<T>((resolve, reject) => {
    let settled = false

    let timer: ReturnType<typeof setTimeout> | undefined
    const arm = (remaining: number): void => {
      if (remaining === Infinity) return
      const slice = Math.min(remaining, MAX_TIMER_MS)
      timer = setTimeout(() => (remaining > slice ? arm(remaining - slice) : expire()), slice)
    }

    const expire = (): void => {
      if (settled) return
      settled = true
      // A cleanup that throws must not leave the caller without an outcome: the call then
      // fails with the cleanup's error, as it does on the ms <= 0 path above.
      try {
        options?.onTimeout?.()
      } catch (cleanupError) {
        reject(cleanupError)
        return
      }
      reject(new TimeoutError(options?.message))
    }

    arm(ms)

    Promise.resolve()
      .then(operation)
      .then(
        (result) => {
          if (!settled) {
            settled = true
            clearTimeout(timer)
            resolve(result)
          }
        },
        (error) => {
          if (!settled) {
            settled = true
            clearTimeout(timer)
            reject(error)
          }
        },
      )
  })
}

export default { timeout, TimeoutError }
