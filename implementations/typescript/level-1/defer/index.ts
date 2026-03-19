/**
 * defer -- Level 1 Primitive
 *
 * Schedule a function for later execution.
 * Defers work to the next tick or a specific delay.
 */

/** Error thrown when a deferred operation is cancelled before execution. */
export class CancelledError extends Error {
  override readonly name = 'CancelledError'
  constructor() {
    super('Deferred function was cancelled')
  }
}

/** Result of a deferred call: a promise and a cancel handle. */
export interface DeferResult<A> {
  /** Resolves with `fn`'s return value, or rejects on cancel/throw. */
  readonly promise: Promise<A>
  /** Prevent execution if `fn` hasn't run yet. Rejects promise with `CancelledError`. */
  readonly cancel: () => void
}

/**
 * Schedule `fn` for execution after `delayMs` milliseconds.
 *
 * @param fn - The function to defer
 * @param delayMs - Delay in milliseconds (default: 0, i.e. next tick)
 * @returns `{ promise, cancel }` -- cancel rejects with `CancelledError`
 */
export const defer = <A>(fn: () => A, delayMs = 0): DeferResult<A> => {
  let resolve: (value: A) => void
  let reject: (reason: unknown) => void
  let cancelled = false

  const promise = new Promise<A>((res, rej) => {
    resolve = res
    reject = rej
  })

  const timer = setTimeout(() => {
    if (cancelled) return
    try {
      resolve(fn())
    } catch (error) {
      reject(error)
    }
  }, delayMs)

  const cancel = (): void => {
    if (cancelled) return
    cancelled = true
    clearTimeout(timer)
    reject(new CancelledError())
  }

  return { promise, cancel }
}

export default { defer, CancelledError }
