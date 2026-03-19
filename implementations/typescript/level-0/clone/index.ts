/**
 * clone -- Level 0 Primitive
 *
 * Creates an independent deep copy of a value. Ensures downstream mutations
 * cannot affect the original. Without clone, composition with impure
 * functions is unsafe.
 *
 * Per spec: prototype chain is NOT preserved -- clone produces plain objects.
 * Clone is for data, not class instances.
 *
 * @param value - Any value to clone
 * @param maxDepth - Maximum recursion depth (default 512), guards against
 *   stack overflow on adversarial structures
 * @returns A structurally identical but referentially independent copy
 */
export function clone<T>(value: T, maxDepth = 512): T {
  return cloneInner(value, new WeakMap(), 0, maxDepth);
}

function cloneInner<T>(
  value: T,
  seen: WeakMap<object, unknown>,
  depth: number,
  maxDepth: number,
): T {
  // Primitives and functions: returned as-is
  if (value === null || value === undefined) return value;
  if (typeof value === 'function') return value;
  if (typeof value !== 'object') return value;

  // Depth guard
  if (depth >= maxDepth) return value;

  const obj = value as object;

  // Circular reference detection
  if (seen.has(obj)) return seen.get(obj) as T;

  // Date
  if (value instanceof Date) {
    return new Date(value.getTime()) as unknown as T;
  }

  // RegExp
  if (value instanceof RegExp) {
    return new RegExp(value.source, value.flags) as unknown as T;
  }

  // Map
  if (value instanceof Map) {
    const result = new Map();
    seen.set(obj, result);
    for (const [k, v] of value) {
      result.set(
        cloneInner(k, seen, depth + 1, maxDepth),
        cloneInner(v, seen, depth + 1, maxDepth),
      );
    }
    return result as unknown as T;
  }

  // Set
  if (value instanceof Set) {
    const result = new Set();
    seen.set(obj, result);
    for (const item of value) {
      result.add(cloneInner(item, seen, depth + 1, maxDepth));
    }
    return result as unknown as T;
  }

  // Array
  if (Array.isArray(value)) {
    const result: unknown[] = [];
    seen.set(obj, result);
    for (let i = 0; i < value.length; i++) {
      result[i] = cloneInner(value[i], seen, depth + 1, maxDepth);
    }
    return result as unknown as T;
  }

  // Plain object -- spec says prototype chain is NOT preserved
  const result = Object.create(null) as Record<string | symbol, unknown>;
  seen.set(obj, result);

  // Own string-keyed properties, skipping prototype-pollution vectors
  for (const key of Object.keys(obj)) {
    if (key === '__proto__') continue;
    result[key] = cloneInner(
      (obj as Record<string, unknown>)[key],
      seen,
      depth + 1,
      maxDepth,
    );
  }

  // Own symbol-keyed properties
  for (const sym of Object.getOwnPropertySymbols(obj)) {
    result[sym] = cloneInner(
      (obj as Record<symbol, unknown>)[sym],
      seen,
      depth + 1,
      maxDepth,
    );
  }

  return result as unknown as T;
}

export default clone;
