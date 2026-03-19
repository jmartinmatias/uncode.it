/**
 * is-type -- Level 0 Primitive
 *
 * Type inspection. Determine what kind of value something is.
 * The primitive that enables runtime dispatch and validation.
 *
 * Detection strategy:
 * - Nothing: reference equality with the nothing singleton
 * - Pairs: detected via the `_isPair` brand property (as set by the pair module)
 * - Lists: Array.isArray
 * - Everything else: typeof
 */

import { nothing as nothingSingleton, type Nothing } from '../nothing/index.js';
import { type Pair } from '../pair/index.js';

/** The set of type names returned by isType. */
export type TypeName =
  | 'number'
  | 'string'
  | 'boolean'
  | 'function'
  | 'pair'
  | 'list'
  | 'nothing'
  | 'null'
  | 'undefined'
  | 'object';

/**
 * Get the runtime type name of a value.
 *
 * @param value - Any value to inspect
 * @returns A string identifying the type
 */
export function isType(value: unknown): TypeName {
  if (value === nothingSingleton) return 'nothing';
  if (value === null) return 'null';
  if (value === undefined) return 'undefined';

  const t = typeof value;
  if (t !== 'object') return t as TypeName;

  if (isPair(value)) return 'pair';
  if (Array.isArray(value)) return 'list';

  return 'object';
}

/**
 * Check if value is a number (includes NaN and Infinity, as they are
 * typeof "number"). Excludes NaN for practical safety -- NaN represents
 * a failed computation, not a usable number.
 */
export function isNumber(value: unknown): value is number {
  return typeof value === 'number' && !Number.isNaN(value);
}

/** Check if value is a string. */
export function isString(value: unknown): value is string {
  return typeof value === 'string';
}

/** Check if value is a boolean. */
export function isBool(value: unknown): value is boolean {
  return typeof value === 'boolean';
}

/** Check if value is a function. */
// eslint-disable-next-line @typescript-eslint/no-unsafe-function-type
export function isFunction(value: unknown): value is Function {
  return typeof value === 'function';
}

/** Check if value is a list (array). */
export function isList(value: unknown): value is unknown[] {
  return Array.isArray(value);
}

/**
 * Check if value is a pair (has `_isPair: true` brand as set by the pair module).
 * Uses Object.prototype.hasOwnProperty to prevent prototype pollution.
 */
export function isPair<A = unknown, B = unknown>(value: unknown): value is Pair<A, B> {
  return (
    value !== null &&
    typeof value === 'object' &&
    Object.prototype.hasOwnProperty.call(value, '_isPair') &&
    (value as Record<string, unknown>)._isPair === true
  );
}

/**
 * Check if value is the nothing singleton.
 */
export function isNothingType(value: unknown): value is Nothing {
  return value === nothingSingleton;
}

export default isType;
