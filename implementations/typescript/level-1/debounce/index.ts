/**
 * debounce -- Level 1 Primitive
 *
 * Delay execution until input settles. Resets timer on each call.
 * Only the last call within a burst fires.
 */

/** Options for configuring debounce behavior. */
export interface DebounceOptions {
  /** Fire on the leading edge instead of the trailing edge. */
  readonly leading?: boolean
}

/** A debounced function with cancel and flush controls. */
export interface DebouncedFn<A extends unknown[]> {
  (...args: A): void
  /** Cancel any pending invocation. */
  readonly cancel: () => void
  /** If a call is pending, execute it immediately and cancel the timer. */
  readonly flush: () => void
}

/**
 * Create a debounced version of `fn` that delays invocation until `delayMs`
 * milliseconds have elapsed since the last call.
 *
 * @param fn - The function to debounce
 * @param delayMs - Milliseconds to wait after the last call before invoking
 * @param options - `{ leading?: boolean }` -- fire on leading edge instead of trailing
 * @returns A debounced function with `.cancel()` and `.flush()` methods
 */
export const debounce = <A extends unknown[]>(
  fn: (...args: A) => void,
  delayMs: number,
  options: DebounceOptions = {},
): DebouncedFn<A> => {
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
      }
      pendingArgs = null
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
    }
    if (pendingArgs !== null) {
      const args = pendingArgs
      pendingArgs = null
      fn(...args)
    }
  }

  return debounced as DebouncedFn<A>
}

export default { debounce }
