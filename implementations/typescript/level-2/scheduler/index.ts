/**
 * scheduler — Level 2 Primitive
 * Delayed and periodic execution with cancel support.
 */

import { ok, err, type Result } from '../result/index'

// ─── Types ───────────────────────────────────────────────────────────────────

export type CancelFn = () => void

export interface ScheduledTask<T> {
  /** Promise that resolves with the task result (or rejects on error). */
  promise: Promise<Result<T, unknown>>
  /** Cancel the scheduled task before it fires. */
  cancel: CancelFn
}

export interface RepeatingTask {
  /** Cancel the repeating task. */
  cancel: CancelFn
  /** Whether the task is still active. */
  isActive(): boolean
}

// ─── Core Operations ─────────────────────────────────────────────────────────

/**
 * Schedule a task to run after a delay.
 * Returns a handle with a promise (resolves to Result) and a cancel function.
 */
/**
 * Schedule a task to run after a delay.
 * Returns a handle with a promise (resolves to Result) and a cancel function.
 *
 * When cancelled, the promise resolves with Err('cancelled') so that
 * awaiting callers are never left hanging with an unresolved promise.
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
      // Resolve with Err so awaiting callers are not left pending forever
      resolvePromise?.(err('cancelled'))
    },
  }
}

/**
 * Schedule a task to run repeatedly at an interval.
 * Returns a handle with a cancel function.
 */
export function scheduleRepeating(
  task: () => void | Promise<void>,
  intervalMs: number,
  options?: { immediate?: boolean },
): RepeatingTask {
  let timer: ReturnType<typeof setInterval> | null = null
  let active = true

  if (options?.immediate) {
    try { task() } catch { /* swallow — repeating tasks shouldn't throw to caller */ }
  }

  timer = setInterval(async () => {
    if (!active) return
    try {
      await task()
    } catch {
      /* swallow — repeating tasks shouldn't throw to caller */
    }
  }, intervalMs)

  return {
    cancel(): void {
      active = false
      if (timer !== null) {
        clearInterval(timer)
        timer = null
      }
    },
    isActive(): boolean {
      return active
    },
  }
}

/**
 * A cancellable delay handle. Wraps a Promise with a cancel method.
 *
 * Unlike the pattern of augmenting Promise with extra properties (which
 * mutates the promise instance and can confuse type checkers), this uses
 * a clean interface with explicit `promise` and `cancel` fields.
 * The object is also thenable, so it can be awaited directly.
 */
export interface DelayHandle {
  /** The underlying promise — resolves after the delay (or immediately on cancel). */
  promise: Promise<void>
  /** Cancel the delay, resolving the promise immediately. */
  cancel: CancelFn
  /** Thenable — allows `await delay(ms)` directly. */
  then: Promise<void>['then']
}

/**
 * Pure delay — returns a thenable handle that resolves after ms milliseconds.
 * Can be cancelled, which resolves the promise immediately.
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
