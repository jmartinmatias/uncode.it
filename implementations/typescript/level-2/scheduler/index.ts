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
export function schedule<T>(task: () => T | Promise<T>, delayMs: number): ScheduledTask<T> {
  let timer: ReturnType<typeof setTimeout> | null = null
  let cancelled = false
  let resolvePromise: ((value: Result<T, unknown>) => void) | null = null

  const promise = new Promise<Result<T, unknown>>((resolve) => {
    resolvePromise = resolve
    timer = setTimeout(async () => {
      timer = null
      if (cancelled) return
      try {
        const result = await task()
        if (!cancelled) resolve(ok(result))
      } catch (e) {
        if (!cancelled) resolve(err(e))
      }
    }, delayMs)
  })

  return {
    promise,
    cancel(): void {
      if (cancelled) return
      cancelled = true
      if (timer !== null) {
        clearTimeout(timer)
        timer = null
      }
      resolvePromise?.(err('cancelled'))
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
  let timer: ReturnType<typeof setInterval> | null = null
  let active = true

  if (options?.immediate) {
    try { task() } catch { /* swallow -- repeating tasks do not throw to caller */ }
  }

  timer = setInterval(async () => {
    if (!active) return
    try {
      await task()
    } catch { /* swallow */ }
  }, intervalMs)

  return {
    cancel(): void {
      active = false
      if (timer !== null) {
        clearInterval(timer)
        timer = null
      }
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
  let timer: ReturnType<typeof setTimeout> | null = null
  let resolveFn: (() => void) | null = null

  const promise = new Promise<void>((resolve) => {
    resolveFn = resolve
    timer = setTimeout(() => {
      timer = null
      resolve()
    }, ms)
  })

  return {
    promise,
    cancel(): void {
      if (timer !== null) {
        clearTimeout(timer)
        timer = null
      }
      resolveFn?.()
    },
    then: promise.then.bind(promise),
  }
}

export default { schedule, scheduleRepeating, delay }
