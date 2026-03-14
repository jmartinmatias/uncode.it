/**
 * defer — Level 1 Primitive
 *
 * Schedule a function for later execution.
 * Defers work to the next tick or a specific delay.
 *
 * **Design decisions:**
 * - `resolve`/`reject` are assigned inside the Promise constructor via closure
 *   and used in the outer scope. This is a standard deferred-promise pattern
 *   and is safe because the Promise constructor callback runs synchronously.
 * - Cancellation rejects with `CancelledError`. Callers must handle this
 *   rejection (via `.catch()` or try/catch with await) to avoid unhandled
 *   rejection warnings. This is intentional — silent cancellation hides bugs.
 */

/**
 * Error thrown when a deferred operation is cancelled before execution.
 * Callers should catch this to distinguish cancellation from other failures.
 */
export class CancelledError extends Error {
  constructor() {
    super('Deferred function was cancelled')
    this.name = 'CancelledError'
  }
}

type DeferResult<A> = {
  promise: Promise<A>
  cancel: () => void
}

/**
 * Schedule `fn` for execution after `delayMs` milliseconds.
 *
 * @param fn - The function to defer
 * @param delayMs - Delay in milliseconds (default: 0, i.e. next tick)
 * @returns `{ promise, cancel }` — cancel rejects with `CancelledError`
 */
export function defer<A>(fn: () => A, delayMs: number = 0): DeferResult<A> {
  let resolve: (value: A) => void
  let reject: (reason: unknown) => void
  let cancelled = false
  let timer: ReturnType<typeof setTimeout>

  const promise = new Promise<A>((res, rej) => {
    resolve = res
    reject = rej
  })

  timer = setTimeout(() => {
    if (cancelled) return
    try {
      resolve(fn())
    } catch (e) {
      reject(e)
    }
  }, delayMs)

  const cancel = () => {
    if (cancelled) return
    cancelled = true
    clearTimeout(timer)
    reject(new CancelledError())
  }

  return { promise, cancel }
}

export default { defer }
