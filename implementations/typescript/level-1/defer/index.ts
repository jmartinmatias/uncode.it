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

/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

/**
 * Schedule `fn` for execution after `delayMs` milliseconds.
 *
 * @param fn - The function to defer
 * @param delayMs - Delay in milliseconds (default: 0, i.e. next tick)
 * @returns `{ promise, cancel }` -- cancel rejects with `CancelledError`
 *
 * Rules proved in Lean (`defer` section of proofs/lean/Uncode/Level1.lean): not cancelled,
 * `fn` runs exactly once, never before the delay; cancelled in time, it never runs and the
 * promise rejects at once; a delay of zero is still later, so it can still be cancelled; a
 * cancel after it ran changes nothing; "cancelled" is reported only when `fn` did not run.
 *
 * A delay that is not a number, or is below zero, counts as 0. A delay longer than one timer
 * can hold (about 24.8 days) is waited in full. An infinite delay never runs; it can only be
 * cancelled. Cancelling when nobody listens to the promise is safe: it is not reported as an
 * unhandled rejection.
 */
export const defer = <A>(fn: () => A, delayMs = 0): DeferResult<A> => {
  let resolve: (value: A) => void
  let reject: (reason: unknown) => void
  let done = false // fn has run, or the call was cancelled
  let timer: ReturnType<typeof setTimeout> | null = null

  const promise = new Promise<A>((res, rej) => {
    resolve = res
    reject = rej
  })

  const run = (): void => {
    if (done) return
    done = true
    try {
      resolve(fn())
    } catch (error) {
      reject(error)
    }
  }

  const arm = (remaining: number): void => {
    if (remaining === Infinity) return
    const slice = Math.min(remaining, MAX_TIMER_MS)
    timer = setTimeout(() => {
      timer = null
      if (remaining > slice) arm(remaining - slice)
      else run()
    }, slice)
  }

  arm(typeof delayMs !== 'number' || Number.isNaN(delayMs) || delayMs < 0 ? 0 : delayMs)

  const cancel = (): void => {
    if (done) return
    done = true
    if (timer !== null) clearTimeout(timer)
    // The caller may only have wanted to stop the work. Without this, a cancel that nobody
    // awaits ends the whole program as an unhandled rejection.
    promise.catch(() => {})
    reject(new CancelledError())
  }

  return { promise, cancel }
}

export default { defer, CancelledError }
