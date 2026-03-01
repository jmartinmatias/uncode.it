/**
 * nothing — Level 0 Primitive
 * The absence of a value. The zero of data.
 * The singleton representing "there is no value here."
 */

// The singleton absence value — a unique symbol so it can't be confused with any real value
const NOTHING_SYMBOL = Symbol('nothing');

export type Nothing = { readonly __type: typeof NOTHING_SYMBOL };

// The single Nothing value
export const nothing: Nothing = Object.freeze({ __type: NOTHING_SYMBOL } as const) as Nothing;

/**
 * Returns true if the value is the nothing singleton.
 * 0, "", false, null, undefined are all NOT nothing — they are values.
 */
export function isNothing(value: unknown): value is Nothing {
  return typeof value === 'object' && value !== null && (value as any).__type === NOTHING_SYMBOL;
}

/**
 * Returns the value if it's not nothing, otherwise returns the fallback.
 * withDefault(nothing, 42) → 42
 * withDefault(5, 42) → 5
 */
export function withDefault<T>(value: T | Nothing, fallback: T): T {
  return isNothing(value) ? fallback : (value as T);
}

export default { nothing, isNothing, withDefault };
