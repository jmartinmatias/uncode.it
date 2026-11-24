/**
 * scheduler — Level 2 Primitive
 * Delayed and periodic execution with cancel support.
 */

import { ok, err, type Result } from '../result/index'

// ─── Types ───────────────────────────────────────────────────────────────────

/** Function that cancels a scheduled task. */
export type CancelFn = () => void

/** Handle for a one-time scheduled task. */
export interface ScheduledTask<T> {
  /** Promise that resolves with the task result (or Err on error/cancel). */
  readonly promise: Promise<Result<T, unknown>>
  /** Cancel the scheduled task before it fires. */
  readonly cancel: CancelFn
}

/** Handle for a repeating task. */
export interface RepeatingTask {
  /** Cancel the repeating task. */
  readonly cancel: CancelFn
  /** Whether the task is still active. */
  isActive(): boolean
}

// ─── Core Operations ─────────────────────────────────────────────────────────

/**
 * Schedule a task to run after a delay.
 * Returns a handle with a promise (resolves to Result) and a cancel function.
 * When cancelled, the promise resolves with `Err('cancelled')`.
 *
 * @example
 * const { promise, cancel } = schedule(() => fetchData(), 5000)
 * const result = await promise
 */
/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

/**
 * Call `fn` after `ms` milliseconds; gives back a function that stops it. A wait that is not a
 * number, or below zero, counts as 0. A wait longer than one timer can hold is waited in full,
 * in slices. An infinite wait never fires.
 */
function after(ms: number, fn: () => void): () => void {
  let timer: ReturnType<typeof setTimeout> | null = null
  const arm = (remaining: number): void => {
    if (remaining === Infinity) return
    const slice = Math.min(remaining, MAX_TIMER_MS)
    timer = setTimeout(() => {
      timer = null
      if (remaining > slice) arm(remaining - slice)
      else fn()
    }, slice)
  }
  arm(typeof ms !== 'number' || Number.isNaN(ms) || ms < 0 ? 0 : ms)
  return () => {
    if (timer !== null) clearTimeout(timer)
    timer = null
  }
}

export function schedule<T>(task: () => T | Promise<T>, delayMs: number): ScheduledTask<T> {
  let done = false // the task has started, or the schedule was cancelled
  let resolvePromise: (value: Result<T, unknown>) => void = () => {}

  const promise = new Promise<Result<T, unknown>>((resolve) => { resolvePromise = resolve })

  const stop = after(delayMs, async () => {
    if (done) return
    done = true
    try {
      resolvePromise(ok(await task()))
    } catch (e) {
      resolvePromise(err(e))
    }
  })

  return {
    promise,
    // "Cancelled" is reported only when the task did not run. Until 24 Nov 2026 a cancel
    // that arrived while the task was running reported 'cancelled' although it ran to the end.
    cancel(): void {
      if (done) return
      done = true
      stop()
      resolvePromise(err('cancelled'))
    },
  }
}

/**
 * Schedule a task to run repeatedly at an interval.
 * Returns a handle with a cancel function and isActive check.
 *
 * @example
 * const task = scheduleRepeating(() => tick(), 1000, { immediate: true })
 * task.cancel()
 */
export function scheduleRepeating(
  task: () => void | Promise<void>,
  intervalMs: number,
  options?: { readonly immediate?: boolean },
): RepeatingTask {
  // An interval that is not a number, or below 1 ms, counts as 1 ms.
  const interval = typeof intervalMs !== 'number' || Number.isNaN(intervalMs) || intervalMs < 1 ? 1 : intervalMs
  let active = true
  let stop: () => void = () => {}

  // Repeating tasks never throw to the caller, whether they fail at once or later.
  const run = (): void => {
    try {
      const outcome = task() as unknown
      if (outcome !== null && typeof outcome === 'object' && typeof (outcome as Promise<unknown>).then === 'function') {
        ;(outcome as Promise<unknown>).then(undefined, () => {})
      }
    } catch { /* swallow */ }
  }

  // Runs are planned at start + k * interval, so a slow run does not push the later ones back.
  const start = performance.now()
  let k = 0
  const plan = (): void => {
    k = Math.max(k + 1, Math.floor((performance.now() - start) / interval) + 1)
    stop = after(start + k * interval - performance.now(), () => {
      if (!active) return
      run()
      if (active) plan()
    })
  }

  if (options?.immediate) run()
  plan()

  return {
    cancel(): void {
      active = false
      stop()
    },
    isActive: () => active,
  }
}

/**
 * A cancellable delay handle. The object is thenable, so it can be awaited directly.
 */
export interface DelayHandle {
  /** The underlying promise. */
  readonly promise: Promise<void>
  /** Cancel the delay, resolving the promise immediately. */
  readonly cancel: CancelFn
  /** Thenable -- allows `await delay(ms)` directly. */
  readonly then: Promise<void>['then']
}

/**
 * Pure delay -- returns a thenable handle that resolves after `ms` milliseconds.
 * Can be cancelled, which resolves the promise immediately.
 *
 * @example
 * await delay(1000) // wait 1 second
 */
export function delay(ms: number): DelayHandle {
  let resolveFn: () => void = () => {}
  const promise = new Promise<void>((resolve) => { resolveFn = resolve })
  const stop = after(ms, resolveFn)

  return {
    promise,
    cancel(): void {
      stop()
      resolveFn()
    },
    then: promise.then.bind(promise),
  }
}

export default { schedule, scheduleRepeating, delay }
