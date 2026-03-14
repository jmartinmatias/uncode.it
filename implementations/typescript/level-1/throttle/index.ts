/**
 * throttle — Level 1 Primitive
 *
 * Limit execution frequency. Fires at most once per interval.
 * Leading edge fires immediately; trailing edge optionally fires with last args.
 *
 * **Design decisions:**
 * - Returns `void` intentionally: throttle is a rate-limiting control, not a
 *   data transform. Like debounce, composable data pipelines should use
 *   `pipe`/`map` for transformations.
 * - When `trailing: true`, the trailing invocation fires after the interval
 *   expires but does NOT start a new throttle window. This means the next
 *   call after the trailing fire will execute immediately (leading edge).
 *   This is simpler and more predictable than recursive re-throttling.
 * - `cancel()` clears both the timer and any pending trailing args.
 */

type ThrottleOptions = {
  trailing?: boolean
}

type ThrottledFn<A extends unknown[]> = {
  (...args: A): void
  cancel: () => void
}

/**
 * Create a throttled version of `fn` that fires at most once per `intervalMs`.
 *
 * @param fn - The function to throttle
 * @param intervalMs - Minimum interval between invocations
 * @param options - `{ trailing?: boolean }` — fire with last args after interval
 * @returns A throttled function with a `.cancel()` method
 */
export function throttle<A extends unknown[]>(
  fn: (...args: A) => void,
  intervalMs: number,
  options: ThrottleOptions = {}
): ThrottledFn<A> {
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
    } else {
      if (trailing) {
        trailingArgs = args
      }
    }
  }

  throttled.cancel = (): void => {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
    }
    trailingArgs = null
  }

  return throttled
}

export default { throttle }
