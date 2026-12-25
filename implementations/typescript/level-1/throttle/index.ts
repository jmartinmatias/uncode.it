/**
 * throttle -- Level 1 Primitive
 *
 * Limit execution frequency. Fires at most once per interval.
 * Leading edge fires immediately; trailing edge optionally fires with last args.
 */

/** Options for configuring throttle behavior. */
export interface ThrottleOptions {
  /** Fire on the first call of each interval. Default true. */
  readonly leading?: boolean
  /** Also fire at the end of the interval with the last args that arrived inside it. Default false. */
  readonly trailing?: boolean
}

/** A throttled function with a cancel control. */
export interface ThrottledFn<A extends unknown[]> {
  (...args: A): void
  /** Drop the waiting trailing call. The interval itself keeps running. */
  readonly cancel: () => void
}

/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

const cleanInterval = (ms: number): number =>
  typeof ms !== 'number' || Number.isNaN(ms) || ms < 0 ? 0 : ms

/**
 * Create a throttled version of `fn` that fires at most once per `intervalMs`.
 *
 * @param fn - The function to throttle
 * @param intervalMs - Minimum milliseconds between invocations
 * @param options - `{ leading?: boolean, trailing?: boolean }`
 * @returns A throttled function with a `.cancel()` method
 *
 * Rules proved in Lean (`throttle` section of proofs/lean/Uncode/Level1.lean): two firings
 * are never closer than the interval, in any mode, whatever is called or cancelled; it never
 * fires more often than it was called; with `trailing`, the last call inside the interval
 * fires when it ends, and that firing starts the next interval; cancel drops the waiting
 * call and does not reopen the gate.
 *
 * An interval that is not a number, or is below zero, counts as 0 (every call fires). An
 * infinite interval lets one call through, ever. With both options off nothing ever fires.
 */
export const throttle = <A extends unknown[]>(
  fn: (...args: A) => void,
  intervalMs: number,
  options: ThrottleOptions = {},
): ThrottledFn<A> => {
  const { leading = true, trailing = false } = options
  const interval = cleanInterval(intervalMs)
  let windowEnd: number | null = null // on the performance.now() clock
  let timer: ReturnType<typeof setTimeout> | null = null
  let pendingArgs: A | null = null

  const stop = (): void => {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
    }
  }

  const fireWaiting = (): void => {
    stop()
    const args = pendingArgs
    pendingArgs = null
    if (args === null) return
    // State first, then the call: the firing opens the next interval even if fn throws.
    windowEnd = performance.now() + interval
    fn(...args)
  }

  const arm = (remaining: number): void => {
    stop()
    if (remaining === Infinity) return
    const slice = Math.min(Math.ceil(Math.max(remaining, 0)), MAX_TIMER_MS)
    timer = setTimeout(() => {
      timer = null
      // A timer can run a little early. Firing before the interval is over would break the rule.
      const left = windowEnd === null ? 0 : windowEnd - performance.now()
      if (left > 0) arm(left)
      else fireWaiting()
    }, slice)
  }

  const wait = (args: A, remaining: number): void => {
    if (!trailing) return
    pendingArgs = args
    if (timer === null) arm(remaining)
  }

  const throttled = (...args: A): void => {
    const now = performance.now()
    if (windowEnd !== null && now < windowEnd) {
      wait(args, windowEnd - now)
      return
    }
    if (pendingArgs !== null) {
      // The interval is over but its timer has not run yet: the waiting call goes first,
      // and this one waits in the interval that firing opens. It is put in line before fn runs,
      // so that fn may throw, call again or cancel as it does in any other firing.
      const late = pendingArgs
      stop()
      windowEnd = now + interval
      wait(args, interval)
      fn(...late)
      return
    }
    windowEnd = now + interval
    if (leading) fn(...args)
    else wait(args, interval)
  }

  throttled.cancel = (): void => {
    stop()
    pendingArgs = null
  }

  return throttled as ThrottledFn<A>
}

export default { throttle }
