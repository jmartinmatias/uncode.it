/**
 * equals -- Structural equality comparison
 *
 * Determines if two values are equivalent.
 */

/** Keys that must be skipped to prevent prototype-pollution-based forgery. */
const UNSAFE_KEYS = new Set(['__proto__', 'constructor', 'prototype']);

/**
 * Reference equality for primitives, with special handling for NaN.
 */
export function equals<T>(a: T, b: T): boolean {
  if (typeof a === 'number' && typeof b === 'number') {
    if (Number.isNaN(a) && Number.isNaN(b)) {
      return true;
    }
  }
  return a === b;
}

/**
 * Curried equality -- returns a predicate.
 * equalsTo(5)(x) -> x === 5
 */
export function equalsTo<T>(value: T): (x: T) => boolean {
  return (x: T) => equals(x, value);
}

/**
 * Deep structural equality comparison.
 * Handles nested structures, circular references, Date, RegExp, Map, and Set.
 *
 * @param a - First value to compare
 * @param b - Second value to compare
 * @param seenA - Internal circular-reference tracker (do not supply externally)
 */
export function deepEquals(
  a: unknown,
  b: unknown,
  seenA: WeakMap<object, object[]> = new WeakMap(),
): boolean {
  // Handle NaN
  if (typeof a === 'number' && typeof b === 'number') {
    if (Number.isNaN(a) && Number.isNaN(b)) {
      return true;
    }
  }

  // Primitive / reference equality
  if (a === b) {
    return true;
  }

  // If either is null/undefined and they're not equal (checked above), fail
  if (a === null || a === undefined || b === null || b === undefined) {
    return false;
  }

  // Both must be objects from here
  if (typeof a !== 'object' || typeof b !== 'object') {
    return false;
  }

  // Date comparison
  if (a instanceof Date && b instanceof Date) {
    return a.getTime() === b.getTime();
  }
  if (a instanceof Date !== b instanceof Date) {
    return false;
  }

  // RegExp comparison
  if (a instanceof RegExp && b instanceof RegExp) {
    return a.source === b.source && a.flags === b.flags;
  }
  if (a instanceof RegExp !== b instanceof RegExp) {
    return false;
  }

  // Map comparison
  if (a instanceof Map && b instanceof Map) {
    if (a.size !== b.size) return false;
    for (const [key, val] of a) {
      if (!b.has(key) || !deepEquals(val, b.get(key), seenA)) {
        return false;
      }
    }
    return true;
  }
  if (a instanceof Map !== b instanceof Map) {
    return false;
  }

  // Set comparison
  if (a instanceof Set && b instanceof Set) {
    if (a.size !== b.size) return false;
    for (const item of a) {
      if (!b.has(item)) return false;
    }
    return true;
  }
  if (a instanceof Set !== b instanceof Set) {
    return false;
  }

  // Circular reference guard
  if (seenA.has(a)) {
    const seenBs = seenA.get(a)!;
    if (seenBs.includes(b)) {
      return true; // break the cycle
    }
    seenBs.push(b);
  } else {
    seenA.set(a, [b]);
  }

  // Array comparison
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) {
      if (!deepEquals(a[i], b[i], seenA)) return false;
    }
    return true;
  }
  if (Array.isArray(a) !== Array.isArray(b)) {
    return false;
  }

  // Plain object comparison -- cache keys, filter unsafe keys
  const objA = a as Record<string, unknown>;
  const objB = b as Record<string, unknown>;

  const keysA = Object.keys(objA).filter((k) => !UNSAFE_KEYS.has(k));
  const keysB = Object.keys(objB).filter((k) => !UNSAFE_KEYS.has(k));

  if (keysA.length !== keysB.length) {
    return false;
  }

  for (const key of keysA) {
    if (!Object.prototype.hasOwnProperty.call(objB, key)) {
      return false;
    }
    if (!deepEquals(objA[key], objB[key], seenA)) {
      return false;
    }
  }

  return true;
}

export default equals;
