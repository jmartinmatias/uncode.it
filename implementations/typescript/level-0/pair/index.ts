/**
 * pair — Level 0 Primitive
 * The simplest possible container. Two values, together.
 * Everything more complex (lists, maps, trees) can be built from pairs.
 */

export interface Pair<A, B> {
  readonly _first: A
  readonly _second: B
  readonly _isPair: true
}

/**
 * Create an immutable pair of two values.
 */
export function pair<A, B>(a: A, b: B): Pair<A, B> {
  return Object.freeze({
    _first: a,
    _second: b,
    _isPair: true as const
  })
}

/**
 * Extract the first value from a pair.
 */
export function first<A, B>(p: Pair<A, B>): A {
  return p._first
}

/**
 * Extract the second value from a pair.
 */
export function second<A, B>(p: Pair<A, B>): B {
  return p._second
}

/**
 * Apply fn1 to first and fn2 to second, return a new pair.
 */
export function mapPair<A, B, C, D>(
  fn1: (a: A) => C,
  fn2: (b: B) => D,
  p: Pair<A, B>
): Pair<C, D> {
  return pair(fn1(p._first), fn2(p._second))
}

export default { pair, first, second, mapPair }
