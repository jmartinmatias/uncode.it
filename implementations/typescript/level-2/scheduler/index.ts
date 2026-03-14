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
export function schedule<T>(task: () => T | Promise<T>, delayMs: number): ScheduledTask<T> {
  let timer: ReturnType<typeof setTimeout> | null = null
  let cancelled = false

  const promise = new Promise<Result<T, unknown>>((resolve) => {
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
      cancelled = true
      if (timer !== null) {
        clearTimeout(timer)
        timer = null
      }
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
 * Pure delay — returns a promise that resolves after ms milliseconds.
 */
export function delay(ms: number): Promise<void> & { cancel: CancelFn } {
  let timer: ReturnType<typeof setTimeout> | null = null
  let resolveFn: (() => void) | null = null

  const promise = new Promise<void>((resolve) => {
    resolveFn = resolve
    timer = setTimeout(() => {
      timer = null
      resolve()
    }, ms)
  }) as Promise<void> & { cancel: CancelFn }

  promise.cancel = () => {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
    }
    resolveFn?.()
  }

  return promise
}

export default { schedule, scheduleRepeating, delay }
