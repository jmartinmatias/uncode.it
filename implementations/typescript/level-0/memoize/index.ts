/**
 * memoize -- Level 0 Primitive
 *
 * Cache the results of a pure function. Same input yields cached output
 * instead of recomputation. The primitive that trades space for time.
 */

/** Configuration options for memoize. */
export interface MemoizeOptions<T extends unknown[]> {
  /** Maximum cache entries. Oldest evicted when exceeded (LRU). */
  readonly maxSize?: number;
  /** Custom cache key generator. Must return a string uniquely identifying the arguments. */
  readonly keyFn?: (...args: T) => string;
}

/**
 * Memoize a pure function, caching results keyed by arguments.
 *
 * Default keying uses type-prefixed serialisation for primitives and
 * reference identity (via WeakMap) for objects, preventing collisions
 * between e.g. the string "null" and actual null.
 *
 * LRU eviction (when maxSize is set) leverages Map insertion order:
 * on a cache hit the entry is deleted and re-inserted to refresh position.
 *
 * Errors are NOT cached -- if `fn` throws, subsequent calls will retry.
 *
 * @param fn - The pure function to memoize
 * @param options - Optional maxSize and keyFn
 * @returns A memoized version of fn with the same interface
 */
export function memoize<T extends unknown[], R>(
  fn: (...args: T) => R,
  options: MemoizeOptions<T> = {},
): (...args: T) => R {
  const { maxSize, keyFn } = options;
  const cache = new Map<string, R>();

  // Reference identity tracking for object arguments.
  // WeakMap ensures entries are GC'd when objects become unreachable.
  const refMap = new WeakMap<object, number>();
  let nextRefId = 0;

  const getRefId = (obj: object): string => {
    let id = refMap.get(obj);
    if (id === undefined) {
      id = nextRefId++;
      refMap.set(obj, id);
    }
    return `ref:${id}`;
  };

  const serializeArg = (arg: unknown): string => {
    if (arg !== null && (typeof arg === 'object' || typeof arg === 'function')) {
      return getRefId(arg as object);
    }
    return `${typeof arg}:${String(arg)}`;
  };

  const defaultKey = (...args: T): string => {
    if (args.length === 1) return serializeArg(args[0]);
    let key = '';
    for (let i = 0; i < args.length; i++) {
      if (i > 0) key += '|';
      key += serializeArg(args[i]);
    }
    return key;
  };

  const resolveKey = keyFn ?? defaultKey;

  return (...args: T): R => {
    const key = resolveKey(...args);

    if (cache.has(key)) {
      const value = cache.get(key) as R;
      // Refresh LRU position: delete + re-insert is O(1) on Map
      if (maxSize !== undefined) {
        cache.delete(key);
        cache.set(key, value);
      }
      return value;
    }

    // Compute -- errors are not cached
    const result = fn(...args);

    // Evict oldest if at capacity
    if (maxSize !== undefined && cache.size >= maxSize) {
      const oldest = cache.keys().next().value!;
      cache.delete(oldest);
    }

    cache.set(key, result);
    return result;
  };
}

export default memoize;
