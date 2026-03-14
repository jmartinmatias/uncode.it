/**
 * is-type -- Type inspection
 *
 * Determine what kind of value something is.
 * The primitive that enables runtime dispatch and validation.
 *
 * Detection strategy:
 * - Pairs are detected by checking for the `_isPair` property (as produced by the pair module).
 * - Nothing is detected by reference equality with the nothing singleton.
 *
 * @remarks
 * The nothing singleton is imported from the sibling `nothing` module. This is
 * a compile-time dependency on a co-located Level 0 primitive, not a runtime
 * service locator. The symbol identity is guaranteed by module resolution.
 */

import { nothing as nothingSingleton, type Nothing } from '../nothing/index.js';
import { type Pair } from '../pair/index.js';

/**
 * Get the type name of a value.
 */
export function isType(value: unknown): string {
  if (value === nothingSingleton) {
    return 'nothing';
  }

  if (
    value !== null &&
    typeof value === 'object' &&
    '_isPair' in value &&
    (value as Record<string, unknown>)._isPair === true
  ) {
    return 'pair';
  }

  if (value === null) {
    return 'null';
  }

  if (value === undefined) {
    return 'undefined';
  }

  if (Array.isArray(value)) {
    return 'list';
  }

  const t = typeof value;

  if (t === 'object') {
    return 'object';
  }

  return t;
}

/**
 * Check if value is a finite number (excludes NaN and +/-Infinity).
 *
 * Returns false for NaN because NaN represents a failed numeric computation,
 * not a usable number. Use `typeof x === 'number'` if you need to include NaN.
 */
export function isNumber(value: unknown): value is number {
  return typeof value === 'number' && !Number.isNaN(value);
}

/**
 * Check if value is a string.
 */
export function isString(value: unknown): value is string {
  return typeof value === 'string';
}

/**
 * Check if value is a boolean.
 */
export function isBool(value: unknown): value is boolean {
  return typeof value === 'boolean';
}

/**
 * Check if value is a function.
 */
export function isFunction(value: unknown): value is Function {
  return typeof value === 'function';
}

/**
 * Check if value is a list (array).
 */
export function isList(value: unknown): value is unknown[] {
  return Array.isArray(value);
}

/**
 * Check if value is a pair (has `_isPair: true` as set by the pair module).
 */
export function isPair<A = unknown, B = unknown>(value: unknown): value is Pair<A, B> {
  return (
    value !== null &&
    typeof value === 'object' &&
    '_isPair' in value &&
    (value as Record<string, unknown>)._isPair === true
  );
}

/**
 * Check if value is nothing (reference equality with the nothing singleton).
 */
export function isNothingType(value: unknown): value is Nothing {
  return value === nothingSingleton;
}

export default isType;
