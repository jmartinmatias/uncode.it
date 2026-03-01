/**
 * is-type — Type inspection
 * 
 * Determine what kind of value something is.
 * The primitive that enables runtime dispatch and validation.
 */

// Symbol to mark pairs
export const PAIR_SYMBOL = Symbol.for('uncode.pair');
// Symbol to mark nothing
export const NOTHING_SYMBOL = Symbol.for('uncode.nothing');

// The nothing singleton
export const nothing: { [NOTHING_SYMBOL]: true } = { [NOTHING_SYMBOL]: true };

// Pair type (for reference by other modules)
export interface Pair<A, B> {
  [PAIR_SYMBOL]: true;
  first: A;
  second: B;
}

/**
 * Get the type name of a value.
 */
export function isType(value: any): string {
  // Check for nothing first
  if (value !== null && typeof value === 'object' && NOTHING_SYMBOL in value) {
    return 'nothing';
  }
  
  // Check for pair
  if (value !== null && typeof value === 'object' && PAIR_SYMBOL in value) {
    return 'pair';
  }
  
  // Null
  if (value === null) {
    return 'null';
  }
  
  // Undefined
  if (value === undefined) {
    return 'undefined';
  }
  
  // Arrays
  if (Array.isArray(value)) {
    return 'list';
  }
  
  // typeof handles: number, string, boolean, function, object, symbol, bigint
  const t = typeof value;
  
  if (t === 'object') {
    return 'object';
  }
  
  return t;
}

/**
 * Check if value is a number.
 */
export function isNumber(value: any): value is number {
  return typeof value === 'number';
}

/**
 * Check if value is a string.
 */
export function isString(value: any): value is string {
  return typeof value === 'string';
}

/**
 * Check if value is a boolean.
 */
export function isBool(value: any): value is boolean {
  return typeof value === 'boolean';
}

/**
 * Check if value is a function.
 */
export function isFunction(value: any): value is Function {
  return typeof value === 'function';
}

/**
 * Check if value is a list (array).
 */
export function isList(value: any): value is any[] {
  return Array.isArray(value);
}

/**
 * Check if value is a pair.
 */
export function isPair(value: any): value is Pair<any, any> {
  return value !== null && typeof value === 'object' && PAIR_SYMBOL in value;
}

/**
 * Check if value is nothing.
 */
export function isNothingType(value: any): boolean {
  return value !== null && typeof value === 'object' && NOTHING_SYMBOL in value;
}

export default isType;
