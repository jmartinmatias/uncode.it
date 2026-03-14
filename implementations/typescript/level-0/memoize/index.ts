/**
 * memoize -- Level 0 Primitive
 *
 * Cache the results of a pure function. Same input -> cached output
 * instead of recomputation.
 */

export interface MemoizeOptions<T extends unknown[]> {
  /** Maximum number of cached entries. Oldest entry is evicted when exceeded. */
  maxSize?: number
  /** Custom key function. Must return a string that uniquely identifies the arguments. */
  keyFn?: (...args: T) => string
}

/**
 * Memoize a function, caching results keyed by arguments.
 *
 * LRU eviction (when `maxSize` is set) uses Map insertion order for O(1)
 * oldest-entry removal: `map.keys().next()` yields the least-recently-inserted key.
 * On a cache hit the entry is deleted and re-inserted to refresh its position.
 *
 * @param fn - The pure function to memoize
 * @param options - Optional maxSize and keyFn
 * @returns A memoized version of fn
 */
export function memoize<T extends unknown[], R>(
  fn: (...args: T) => R,
  options: MemoizeOptions<T> = {},
): (...args: T) => R {
  const { maxSize, keyFn } = options

  const cache = new Map<string, R>()

  /**
   * Reference identity map for object arguments. Uses a WeakMap so that
   * entries are garbage-collected when the object is no longer reachable,
   * preventing unbounded growth of the ID counter.
   */
  const refMap = new WeakMap<object, number>()
  let refCounter = 0

  const getRefId = (obj: object): string => {
    let id = refMap.get(obj)
    if (id === undefined) {
      id = refCounter++
      refMap.set(obj, id)
    }
    return `ref:${id}`
  }

  /**
   * Default key function. Distinguishes null, undefined, and primitive types
   * by prefixing with the typeof tag to avoid collisions (e.g. the string
   * "undefined" vs the value undefined).
   */
  const defaultKey = (...args: T): string => {
    if (args.length === 1) {
      const a = args[0]
      if (a !== null && typeof a === 'object') {
        return getRefId(a as object)
      }
      // Prefix with type to distinguish null/"null", undefined/"undefined", etc.
      return `${typeof a}:${String(a)}`
    }
    return args
      .map((a) => {
        if (a !== null && typeof a === 'object') {
          return getRefId(a as object)
        }
        return `${typeof a}:${String(a)}`
      })
      .join('|')
  }

  return (...args: T): R => {
    const key = keyFn ? keyFn(...args) : defaultKey(...args)

    if (cache.has(key)) {
      // Refresh position for LRU: delete + re-insert is O(1)
      const value = cache.get(key) as R
      cache.delete(key)
      cache.set(key, value)
      return value
    }

    // Compute (may throw -- do not cache errors)
    const result = fn(...args)

    // Evict oldest if maxSize exceeded (Map.keys() yields insertion order)
    if (maxSize !== undefined && cache.size >= maxSize) {
      const oldest = cache.keys().next().value!
      cache.delete(oldest)
    }

    cache.set(key, result)
    return result
  }
}

export default memoize
