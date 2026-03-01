/**
 * memo — Level 1 Primitive
 * Cache results of expensive function calls. Given the same input, return
 * the cached result instead of recomputing.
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
