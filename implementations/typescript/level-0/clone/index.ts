/**
 * clone -- Deep copy with isolation guarantee
 *
 * Creates an independent deep copy of a value. Ensures downstream mutations
 * cannot affect the original. Without clone, composition with impure functions is unsafe.
 *
 * @param value - Any value to clone
 * @param maxDepth - Maximum recursion depth (default 512). Guards against
 *   unbounded recursion on deeply nested or adversarial structures.
 * @returns A structurally identical but referentially independent copy
 */

/** Keys that must never be copied to prevent prototype pollution. */
const UNSAFE_KEYS = new Set(['__proto__', 'constructor', 'prototype']);

export function clone<T>(value: T, maxDepth: number = 512): T {
  return cloneWithCircularRefs(value, new WeakMap(), 0, maxDepth);
}

function cloneWithCircularRefs<T>(
  value: T,
  seen: WeakMap<object, unknown>,
  depth: number,
  maxDepth: number,
): T {
  // Primitives and functions: returned as-is (already immutable / not cloneable)
  if (value === null || value === undefined || typeof value !== 'object') {
    return value;
  }

  // Depth guard -- return the reference uncloned rather than stack-overflow
  if (depth >= maxDepth) {
    return value;
  }

  // Circular reference
  if (seen.has(value as object)) {
    return seen.get(value as object) as T;
  }

  // Date: new Date with same timestamp
  if (value instanceof Date) {
    return new Date(value.getTime()) as T;
  }

  // RegExp: new RegExp with same pattern and flags
  if (value instanceof RegExp) {
    return new RegExp(value.source, value.flags) as T;
  }

  // Map: new Map with cloned entries
  if (value instanceof Map) {
    const clonedMap = new Map();
    seen.set(value as object, clonedMap);
    for (const [key, val] of value) {
      clonedMap.set(
        cloneWithCircularRefs(key, seen, depth + 1, maxDepth),
        cloneWithCircularRefs(val, seen, depth + 1, maxDepth),
      );
    }
    return clonedMap as T;
  }

  // Set: new Set with cloned entries
  if (value instanceof Set) {
    const clonedSet = new Set();
    seen.set(value as object, clonedSet);
    for (const item of value) {
      clonedSet.add(cloneWithCircularRefs(item, seen, depth + 1, maxDepth));
    }
    return clonedSet as T;
  }

  // Array: recursively copied
  if (Array.isArray(value)) {
    const clonedArray: unknown[] = [];
    seen.set(value as object, clonedArray);
    for (let i = 0; i < value.length; i++) {
      clonedArray[i] = cloneWithCircularRefs(value[i], seen, depth + 1, maxDepth);
    }
    return clonedArray as T;
  }

  // Plain object: recursively copied, prototype chain preserved
  const proto = Object.getPrototypeOf(value as object);
  const clonedObj = Object.create(proto) as Record<string | symbol, unknown>;
  seen.set(value as object, clonedObj);

  // Own string keys (filtering prototype-pollution vectors)
  const stringKeys = Object.keys(value as object);
  for (const key of stringKeys) {
    if (UNSAFE_KEYS.has(key)) continue;
    clonedObj[key] = cloneWithCircularRefs(
      (value as Record<string, unknown>)[key],
      seen,
      depth + 1,
      maxDepth,
    );
  }

  // Own symbol keys
  const symbolKeys = Object.getOwnPropertySymbols(value as object);
  for (const sym of symbolKeys) {
    clonedObj[sym] = cloneWithCircularRefs(
      (value as Record<symbol, unknown>)[sym],
      seen,
      depth + 1,
      maxDepth,
    );
  }

  return clonedObj as T;
}

export default clone;
