/**
 * memo — Level 1 Primitive
 *
 * Cache results of expensive function calls. Given the same input, return
 * the cached result instead of recomputing.
 *
 * **Design decisions:**
 * - Default key function uses `JSON.stringify`. This is intentionally simple
 *   and handles primitives, plain objects, and arrays well. Known limitations:
 *   - `undefined` values in objects are dropped by JSON.stringify
 *   - `Map`, `Set`, `Date`, `RegExp` serialize as `{}` or strings
 *   - Circular references will throw — provide a custom `keyFn` for these cases
 *   - Key order matters: `{a:1,b:2}` !== `{b:2,a:1}`
 *   For complex inputs, always provide a custom `keyFn`.
 * - Eviction is FIFO (first-in, first-out), not LRU. FIFO is simpler,
 *   faster (no bookkeeping on reads), and sufficient for most use cases.
 *   For LRU semantics, wrap with a custom cache.
 * - Cache is exposed as `.cache` for inspection and `.clear()` for reset.
 */

type MemoOptions<A> = {
  keyFn?: (input: A) => string
  maxSize?: number
}

type MemoizedFn<A, B> = {
  (input: A): B
  cache: Map<string, B>
  clear: () => void
}

type AsyncMemoizedFn<A, B> = {
  (input: A): Promise<B>
  cache: Map<string, B>
  clear: () => void
}

function parseOptions<A>(
  optionsOrKeyFn?: ((input: A) => string) | MemoOptions<A>
): { keyFn: (input: A) => string; maxSize: number | undefined } {
  let keyFn: (input: A) => string = (input) => JSON.stringify(input)
  let maxSize: number | undefined

  if (typeof optionsOrKeyFn === 'function') {
    keyFn = optionsOrKeyFn
  } else if (optionsOrKeyFn != null) {
    if (optionsOrKeyFn.keyFn) keyFn = optionsOrKeyFn.keyFn
    if (optionsOrKeyFn.maxSize != null) maxSize = optionsOrKeyFn.maxSize
  }

  return { keyFn, maxSize }
}

function evictIfNeeded<B>(cache: Map<string, B>, maxSize: number | undefined): void {
  if (maxSize != null && cache.size >= maxSize) {
    const firstKey = cache.keys().next().value as string
    cache.delete(firstKey)
  }
}

/**
 * Memoize `fn` — subsequent calls with the same key return cached results.
 *
 * @param fn - The function to memoize
 * @param optionsOrKeyFn - A key function, or `{ keyFn?, maxSize? }`
 * @returns Memoized function with `.cache` and `.clear()` accessors
 */
export function memo<A, B>(
  fn: (input: A) => B,
  optionsOrKeyFn?: ((input: A) => string) | MemoOptions<A>
): MemoizedFn<A, B> {
  const { keyFn, maxSize } = parseOptions(optionsOrKeyFn)
  const cache = new Map<string, B>()

  const memoized = (input: A): B => {
    const key = keyFn(input)
    if (cache.has(key)) return cache.get(key) as B
    const result = fn(input)
    evictIfNeeded(cache, maxSize)
    cache.set(key, result)
    return result
  }

  memoized.cache = cache
  memoized.clear = () => cache.clear()

  return memoized
}

/** Async variant of `memo`. Caches resolved values (not Promises). */
export function memoAsync<A, B>(
  fn: (input: A) => B | Promise<B>,
  optionsOrKeyFn?: ((input: A) => string) | MemoOptions<A>
): AsyncMemoizedFn<A, B> {
  const { keyFn, maxSize } = parseOptions(optionsOrKeyFn)
  const cache = new Map<string, B>()

  const memoized = async (input: A): Promise<B> => {
    const key = keyFn(input)
    if (cache.has(key)) return cache.get(key) as B
    const result = await fn(input)
    evictIfNeeded(cache, maxSize)
    cache.set(key, result)
    return result
  }

  memoized.cache = cache
  memoized.clear = () => cache.clear()

  return memoized
}

export default { memo, memoAsync }
