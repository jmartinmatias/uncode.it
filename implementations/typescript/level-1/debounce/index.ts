/**
 * debounce — Level 1 Primitive
 *
 * Delay execution until input settles. Resets timer on each call.
 * Only the last call within a burst fires.
 *
 * **Design decisions:**
 * - Returns `void` intentionally: debounce is a timing control, not a data
 *   transform. Composable data pipelines should use `pipe`/`map` instead.
 * - `leading` mode fires on the leading edge only. Combined leading+trailing
 *   is not supported — use separate debounce instances or throttle with
 *   `trailing: true` for that pattern. This keeps the API minimal.
 * - `cancel()` clears pending invocations. `flush()` fires pending args immediately.
 */

type DebounceOptions = {
  leading?: boolean
}

type DebouncedFn<A extends unknown[]> = {
  (...args: A): void
  cancel: () => void
  flush: () => void
}

/**
 * Create a debounced version of `fn` that delays invocation until `delayMs`
 * milliseconds have elapsed since the last call.
 *
 * @param fn - The function to debounce
 * @param delayMs - Milliseconds to wait after the last call before invoking
 * @param options - `{ leading?: boolean }` — fire on leading edge instead of trailing
 * @returns A debounced function with `.cancel()` and `.flush()` methods
 */
export function debounce<A extends unknown[]>(
  fn: (...args: A) => void,
  delayMs: number,
  options: DebounceOptions = {}
): DebouncedFn<A> {
  const { leading = false } = options
  let timer: ReturnType<typeof setTimeout> | null = null
  let pendingArgs: A | null = null

  const debounced = (...args: A): void => {
    pendingArgs = args

    if (leading && timer === null) {
      fn(...args)
      pendingArgs = null
    }

    if (timer !== null) clearTimeout(timer)

    timer = setTimeout(() => {
      timer = null
      if (!leading && pendingArgs !== null) {
        fn(...pendingArgs)
        pendingArgs = null
      } else if (leading) {
        pendingArgs = null
      }
    }, delayMs)
  }

  debounced.cancel = (): void => {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
    }
    pendingArgs = null
  }

  debounced.flush = (): void => {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
      if (pendingArgs !== null) {
        fn(...pendingArgs)
        pendingArgs = null
      }
    }
  }

  return debounced
}

export default { debounce }
