/**
 * throttle -- Level 1 Primitive
 *
 * Limit execution frequency. Fires at most once per interval.
 * Leading edge fires immediately; trailing edge optionally fires with last args.
 */

/** Options for configuring throttle behavior. */
export interface ThrottleOptions {
  /** Also fire at the trailing edge of the interval with the last args. */
  readonly trailing?: boolean
}

/** A throttled function with a cancel control. */
export interface ThrottledFn<A extends unknown[]> {
  (...args: A): void
  /** Cancel the interval timer and any pending trailing invocation. */
  readonly cancel: () => void
}

/**
 * Create a throttled version of `fn` that fires at most once per `intervalMs`.
 *
 * @param fn - The function to throttle
 * @param intervalMs - Minimum milliseconds between invocations
 * @param options - `{ trailing?: boolean }` -- fire with last args after interval
 * @returns A throttled function with a `.cancel()` method
 */
export const throttle = <A extends unknown[]>(
  fn: (...args: A) => void,
  intervalMs: number,
  options: ThrottleOptions = {},
): ThrottledFn<A> => {
  const { trailing = false } = options
  let timer: ReturnType<typeof setTimeout> | null = null
  let trailingArgs: A | null = null

  const throttled = (...args: A): void => {
    if (timer === null) {
      fn(...args)
      timer = setTimeout(() => {
        timer = null
        if (trailing && trailingArgs !== null) {
          fn(...trailingArgs)
          trailingArgs = null
        }
      }, intervalMs)
    } else if (trailing) {
      trailingArgs = args
    }
  }

  throttled.cancel = (): void => {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
    }
    trailingArgs = null
  }

  return throttled as ThrottledFn<A>
}

export default { throttle }
