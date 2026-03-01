/**
 * memoize — Level 0 Primitive
 * Cache the results of a pure function. Same input → cached output instead of recomputation.
 */

export interface MemoizeOptions<T extends unknown[]> {
  maxSize?: number
  keyFn?: (...args: T) => string
}

export function memoize<T extends unknown[], R>(
  fn: (...args: T) => R,
  options: MemoizeOptions<T> = {}
): (...args: T) => R {
  const { maxSize, keyFn } = options

  // Ordered list of keys for LRU eviction
  const keyOrder: string[] = []
  const cache = new Map<string, R>()

  const defaultKey = (...args: T): string => {
    if (args.length === 1 && typeof args[0] !== 'object') {
      return String(args[0])
    }
    // For multiple or object args, use JSON (or reference-based via Map instead)
    return args.map((a) => {
      if (typeof a === 'object' && a !== null) {
        // Use a symbol-based id for reference equality
        return getRefId(a as object)
      }
      return String(a)
    }).join('|')
  }

  // Reference identity map for object args
  const refMap = new WeakMap<object, number>()
  let refCounter = 0
  const getRefId = (obj: object): string => {
    if (!refMap.has(obj)) {
      refMap.set(obj, refCounter++)
    }
    return `ref:${refMap.get(obj)}`
  }

  return (...args: T): R => {
    const key = keyFn ? keyFn(...args) : defaultKey(...args)

    if (cache.has(key)) {
      return cache.get(key) as R
    }

    // Compute (may throw — do not cache errors)
    const result = fn(...args)

    // Evict oldest if maxSize exceeded
    if (maxSize !== undefined && cache.size >= maxSize) {
      const oldest = keyOrder.shift()!
      cache.delete(oldest)
    }

    cache.set(key, result)
    keyOrder.push(key)

    return result
  }
}

export default memoize
