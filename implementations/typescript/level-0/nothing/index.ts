/**
 * nothing — Level 0 Primitive
 * The absence of a value. The zero of data.
 * Distinct from null/undefined but maps to them idiomatically.
 */

// Unique symbol ensures nothing is distinct from all other values
const NOTHING_SYMBOL = Symbol('nothing')

// The singleton absence value
export const nothing: unique symbol = NOTHING_SYMBOL as unique symbol

export type Nothing = typeof nothing

/**
 * Returns true only for the nothing singleton.
 * 0, "", false, null, undefined are all values — not nothing.
 */
export function isNothing(value: unknown): value is Nothing {
  return value === nothing
}

/**
 * Returns the value if it's not nothing, otherwise returns fallback.
 */
export function withDefault<T>(value: T | Nothing, fallback: T): T {
  return isNothing(value) ? fallback : (value as T)
}

export default { nothing, isNothing, withDefault }
