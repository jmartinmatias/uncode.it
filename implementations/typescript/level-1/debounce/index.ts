/**
 * debounce — Level 1 Primitive
 * Delay execution until input settles. Resets timer on each call.
 * Only the last call within a burst fires.
 */

type DebounceOptions = {
  leading?: boolean
}

type DebouncedFn<A extends unknown[]> = {
  (...args: A): void
  cancel: () => void
  flush: () => void
}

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
