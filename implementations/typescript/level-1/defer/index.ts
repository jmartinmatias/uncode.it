/**
 * defer — Level 1 Primitive
 * Schedule a function for later execution.
 * Defers work to the next tick or a specific delay.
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
