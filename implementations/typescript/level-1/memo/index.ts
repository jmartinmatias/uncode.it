/**
 * memo -- Level 1 Primitive
 *
 * Cache results of expensive function calls. Given the same input, return
 * the cached result instead of recomputing.
 */

/** Configuration for memoization behavior. */
export interface MemoOptions<A> {
  /** Custom function to derive a cache key from the input. */
  readonly keyFn?: (input: A) => string
  /** Maximum cache entries. Oldest is evicted (FIFO) when exceeded. */
  readonly maxSize?: number
}

/** A memoized function with cache inspection and manual invalidation. */
export interface MemoizedFn<A, B> {
  (input: A): B
  /** The underlying cache map (key -> result). */
  readonly cache: Map<string, B>
  /** Clear all cached entries. */
  readonly clear: () => void
}

/** Async variant of MemoizedFn. */
export interface AsyncMemoizedFn<A, B> {
  (input: A): Promise<B>
  /** The underlying cache map (key -> resolved value). */
  readonly cache: Map<string, B>
  /** Clear all cached entries. */
  readonly clear: () => void
}

const defaultKeyFn = <A>(input: A): string => JSON.stringify(input)

const resolveOptions = <A>(
  optionsOrKeyFn?: ((input: A) => string) | MemoOptions<A>,
): { keyFn: (input: A) => string; maxSize: number | undefined } => {
  if (typeof optionsOrKeyFn === 'function') {
    return { keyFn: optionsOrKeyFn, maxSize: undefined }
  }
  return {
    keyFn: optionsOrKeyFn?.keyFn ?? defaultKeyFn,
    maxSize: optionsOrKeyFn?.maxSize,
  }
}

const evictOldest = <B>(cache: Map<string, B>, maxSize: number | undefined): void => {
  if (maxSize !== undefined && cache.size >= maxSize) {
    const firstKey = cache.keys().next().value
    if (firstKey !== undefined) cache.delete(firstKey)
  }
}

/**
 * Memoize `fn` -- subsequent calls with the same key return cached results.
 *
 * @param fn - The function to memoize (single argument)
 * @param optionsOrKeyFn - A key function `(input) => string`, or `{ keyFn?, maxSize? }`
 * @returns Memoized function with `.cache` (Map) and `.clear()` for invalidation
 */
export const memo = <A, B>(
  fn: (input: A) => B,
  optionsOrKeyFn?: ((input: A) => string) | MemoOptions<A>,
): MemoizedFn<A, B> => {
  const { keyFn, maxSize } = resolveOptions(optionsOrKeyFn)
  const cache = new Map<string, B>()

  const memoized = (input: A): B => {
    const key = keyFn(input)
    if (cache.has(key)) return cache.get(key)!
    const result = fn(input)
    evictOldest(cache, maxSize)
    cache.set(key, result)
    return result
  }

  memoized.cache = cache
  memoized.clear = (): void => { cache.clear() }

  return memoized as MemoizedFn<A, B>
}

/**
 * Async variant of `memo`. Caches the resolved value, not the Promise.
 *
 * @param fn - The async function to memoize
 * @param optionsOrKeyFn - A key function or options object
 * @returns Async memoized function with `.cache` and `.clear()`
 */
export const memoAsync = <A, B>(
  fn: (input: A) => B | Promise<B>,
  optionsOrKeyFn?: ((input: A) => string) | MemoOptions<A>,
): AsyncMemoizedFn<A, B> => {
  const { keyFn, maxSize } = resolveOptions(optionsOrKeyFn)
  const cache = new Map<string, B>()

  const memoized = async (input: A): Promise<B> => {
    const key = keyFn(input)
    if (cache.has(key)) return cache.get(key)!
    const result = await fn(input)
    evictOldest(cache, maxSize)
    cache.set(key, result)
    return result
  }

  memoized.cache = cache
  memoized.clear = (): void => { cache.clear() }

  return memoized as AsyncMemoizedFn<A, B>
}

export default { memo, memoAsync }
