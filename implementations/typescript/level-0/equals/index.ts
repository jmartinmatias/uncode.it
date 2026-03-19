/**
 * equals -- Level 0 Primitive
 *
 * Structural equality comparison. Determines if two values are equivalent.
 */

/**
 * Reference equality with NaN-safe semantics.
 * NaN equals NaN (unlike IEEE 754, for practical utility).
 * null does NOT equal undefined.
 *
 * @param a - First value
 * @param b - Second value
 * @returns true if the values are reference-equal (or both NaN)
 */
export function equals<T>(a: T, b: T): boolean {
  if (typeof a === 'number' && typeof b === 'number') {
    if (Number.isNaN(a) && Number.isNaN(b)) return true;
  }
  return a === b;
}

/**
 * Curried equality predicate.
 * Useful in filter/select: `equalsTo(5)(x)` tests if x equals 5.
 *
 * @param value - The value to compare against
 * @returns A predicate testing equality with value
 */
export function equalsTo<T>(value: T): (x: T) => boolean {
  return (x: T) => equals(x, value);
}

/**
 * Deep structural equality comparison.
 * Handles nested objects, arrays, Date, RegExp, Map, Set, symbol keys,
 * and circular references (detected, not infinite-looped).
 *
 * @param a - First value
 * @param b - Second value
 * @returns true if the values are structurally equal
 */
export function deepEquals(a: unknown, b: unknown): boolean {
  return deepEqualsInner(a, b, new WeakMap());
}

function deepEqualsInner(
  a: unknown,
  b: unknown,
  seen: WeakMap<object, Set<object>>,
): boolean {
  // NaN
  if (typeof a === 'number' && typeof b === 'number') {
    if (Number.isNaN(a) && Number.isNaN(b)) return true;
  }

  // Primitive / reference equality
  if (a === b) return true;

  // null / undefined mismatch (if equal, caught above)
  if (a == null || b == null) return false;

  // Both must be objects
  if (typeof a !== 'object' || typeof b !== 'object') return false;

  // Date
  if (a instanceof Date || b instanceof Date) {
    return a instanceof Date && b instanceof Date && a.getTime() === b.getTime();
  }

  // RegExp
  if (a instanceof RegExp || b instanceof RegExp) {
    return a instanceof RegExp && b instanceof RegExp &&
      a.source === b.source && a.flags === b.flags;
  }

  // Map
  if (a instanceof Map || b instanceof Map) {
    if (!(a instanceof Map) || !(b instanceof Map)) return false;
    if (a.size !== b.size) return false;
    for (const [key, val] of a) {
      if (!b.has(key) || !deepEqualsInner(val, b.get(key), seen)) return false;
    }
    return true;
  }

  // Set
  if (a instanceof Set || b instanceof Set) {
    if (!(a instanceof Set) || !(b instanceof Set)) return false;
    if (a.size !== b.size) return false;
    for (const item of a) {
      if (!b.has(item)) return false;
    }
    return true;
  }

  // Circular reference guard
  const seenBs = seen.get(a);
  if (seenBs?.has(b as object)) return true;
  if (seenBs) {
    seenBs.add(b as object);
  } else {
    seen.set(a, new Set([b as object]));
  }

  // Array
  if (Array.isArray(a) || Array.isArray(b)) {
    if (!Array.isArray(a) || !Array.isArray(b)) return false;
    if (a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) {
      if (!deepEqualsInner(a[i], b[i], seen)) return false;
    }
    return true;
  }

  // Plain object
  const objA = a as Record<string | symbol, unknown>;
  const objB = b as Record<string | symbol, unknown>;

  const keysA = Object.keys(objA);
  const keysB = Object.keys(objB);
  if (keysA.length !== keysB.length) return false;

  for (const key of keysA) {
    if (key === '__proto__') continue;
    if (!Object.prototype.hasOwnProperty.call(objB, key)) return false;
    if (!deepEqualsInner(objA[key], objB[key], seen)) return false;
  }

  // Symbol keys
  const symsA = Object.getOwnPropertySymbols(objA);
  const symsB = Object.getOwnPropertySymbols(objB);
  if (symsA.length !== symsB.length) return false;

  for (const sym of symsA) {
    if (!Object.prototype.hasOwnProperty.call(objB, sym)) return false;
    if (!deepEqualsInner(objA[sym], objB[sym], seen)) return false;
  }

  return true;
}

export default equals;
