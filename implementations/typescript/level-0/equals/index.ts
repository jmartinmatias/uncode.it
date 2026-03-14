/**
 * equals — Structural equality comparison
 * 
 * Determines if two values are equivalent.
 */

/**
 * Reference equality for primitives, with special handling for NaN.
 */
export function equals<T>(a: T, b: T): boolean {
  // Handle NaN specially (NaN === NaN returns false in JS, but we want true)
  if (typeof a === 'number' && typeof b === 'number') {
    if (Number.isNaN(a) && Number.isNaN(b)) {
      return true;
    }
  }
  return a === b;
}

/**
 * Curried equality — returns a predicate.
 * equalsTo(5)(x) → x === 5
 */
export function equalsTo<T>(value: T): (x: T) => boolean {
  return (x: T) => equals(x, value);
}

/**
 * Deep structural equality comparison.
 * Handles nested structures and circular references.
 */
export function deepEquals(a: any, b: any, seenA: WeakMap<object, object[]> = new WeakMap()): boolean {
  // Handle primitives and NaN
  if (typeof a === 'number' && typeof b === 'number') {
    if (Number.isNaN(a) && Number.isNaN(b)) {
      return true;
    }
  }
  
  // Primitive equality
  if (a === b) {
    return true;
  }
  
  // If either is null/undefined and they're not equal (checked above), return false
  if (a === null || a === undefined || b === null || b === undefined) {
    return false;
  }
  
  // If not both objects, they're not equal
  if (typeof a !== 'object' || typeof b !== 'object') {
    return false;
  }
  
  // Handle circular references
  if (seenA.has(a)) {
    const seenBs = seenA.get(a)!;
    if (seenBs.includes(b)) {
      // We've seen this pair before — assume equal to break the cycle
      return true;
    }
    seenBs.push(b);
  } else {
    seenA.set(a, [b]);
  }
  
  // Array comparison
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) {
      return false;
    }
    for (let i = 0; i < a.length; i++) {
      if (!deepEquals(a[i], b[i], seenA)) {
        return false;
      }
    }
    return true;
  }
  
  // One is array, one is not
  if (Array.isArray(a) !== Array.isArray(b)) {
    return false;
  }
  
  // Object comparison — cache keys to avoid duplicate Object.keys() calls
  const keysA = Object.keys(a);
  const keyCountB = Object.keys(b).length;

  if (keysA.length !== keyCountB) {
    return false;
  }

  for (const key of keysA) {
    if (!Object.prototype.hasOwnProperty.call(b, key)) {
      return false;
    }
    if (!deepEquals(a[key], b[key], seenA)) {
      return false;
    }
  }
  
  return true;
}

export default equals;
