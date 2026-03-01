/**
 * throttle — Level 1 Primitive
 * Limit execution frequency. Fires at most once per interval.
 * Leading edge fires immediately; trailing edge optionally fires with last args.
 */

type ThrottleOptions = {
  trailing?: boolean
}

type ThrottledFn<A extends unknown[]> = {
  (...args: A): void
  cancel: () => void
}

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
