/**
 * clone — Deep copy with isolation guarantee
 * 
 * Creates an independent deep copy of a value. Ensures downstream mutations
 * cannot affect the original. Without clone, composition with impure functions is unsafe.
 * 
 * @param value - Any value to clone
 * @returns A structurally identical but referentially independent copy
 */
export function clone<T>(value: T): T {
  return cloneWithCircularRefs(value, new WeakMap());
}

function cloneWithCircularRefs<T>(value: T, seen: WeakMap<object, any>): T {
  // Primitives: returned as-is (already immutable)
  if (value === null || value === undefined) {
    return value;
  }
  
  if (typeof value !== 'object') {
    // Covers number, string, boolean, symbol, bigint, function
    return value;
  }
  
  // Functions: returned as-is (not cloned)
  if (typeof value === 'function') {
    return value;
  }
  
  // Check for circular reference
  if (seen.has(value as object)) {
    return seen.get(value as object);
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
        cloneWithCircularRefs(key, seen),
        cloneWithCircularRefs(val, seen)
      );
    }
    return clonedMap as T;
  }
  
  // Set: new Set with cloned entries
  if (value instanceof Set) {
    const clonedSet = new Set();
    seen.set(value as object, clonedSet);
    for (const item of value) {
      clonedSet.add(cloneWithCircularRefs(item, seen));
    }
    return clonedSet as T;
  }
  
  // Array: recursively copied
  if (Array.isArray(value)) {
    const clonedArray: any[] = [];
    seen.set(value as object, clonedArray);
    for (let i = 0; i < value.length; i++) {
      clonedArray[i] = cloneWithCircularRefs(value[i], seen);
    }
    return clonedArray as T;
  }
  
  // Object: recursively copied (plain object, prototype not preserved)
  const clonedObj: Record<string | symbol, any> = {};
  seen.set(value as object, clonedObj);
  
  // Get all own property keys including symbols
  const keys = [
    ...Object.keys(value as object),
    ...Object.getOwnPropertySymbols(value as object)
  ];
  
  for (const key of keys) {
    clonedObj[key] = cloneWithCircularRefs((value as any)[key], seen);
  }
  
  return clonedObj as T;
}

export default clone;
