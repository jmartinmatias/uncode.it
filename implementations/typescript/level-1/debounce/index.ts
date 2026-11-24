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
 *
 * Rules proved in Lean (`debounce` section of proofs/lean/Uncode/Level1.lean):
 * a burst fires once, with the last call's arguments, `delayMs` after the last call;
 * it never fires more often than it was called; cancel fires nothing; flush fires the
 * waiting call once. With `leading`, the first call of a burst fires at once and the
 * last later call of the burst fires when the burst ends.
 *
 * A delay that is not a number, or is below zero, counts as 0. An infinite delay never
 * fires by the clock, only by flush. A delay above what one timer can hold (about 24.8
 * days) is waited in full, in slices.
 */
/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

const cleanDelay = (ms: number): number =>
  typeof ms !== 'number' || Number.isNaN(ms) || ms < 0 ? 0 : ms

export const debounce = <A extends unknown[]>(
  fn: (...args: A) => void,
  delayMs: number,
  options: DebounceOptions = {},
): DebouncedFn<A> => {
  const { leading = false } = options
  const delay = cleanDelay(delayMs)
  let timer: ReturnType<typeof setTimeout> | null = null
  let waiting = false // a burst is going on
  let pendingArgs: A | null = null

  const stop = (): void => {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
    }
  }

  const expire = (): void => {
    waiting = false
    const args = pendingArgs
    pendingArgs = null
    if (args !== null) fn(...args)
  }

  const arm = (remaining: number): void => {
    stop()
    if (remaining === Infinity) return
    const slice = Math.min(remaining, MAX_TIMER_MS)
    timer = setTimeout(() => {
      timer = null
      if (remaining > slice) arm(remaining - slice)
      else expire()
    }, slice)
  }

  const debounced = (...args: A): void => {
    if (leading && !waiting) {
      // State first, then the call: a function that throws leaves nothing half-set.
      waiting = true
      pendingArgs = null
      arm(delay)
      fn(...args)
      return
    }
    waiting = true
    pendingArgs = args
    arm(delay)
  }

  debounced.cancel = (): void => {
    stop()
    waiting = false
    pendingArgs = null
  }

  debounced.flush = (): void => {
    stop()
    waiting = false
    const args = pendingArgs
    pendingArgs = null
    if (args !== null) fn(...args)
  }

  return debounced as DebouncedFn<A>
}

export default { debounce }
