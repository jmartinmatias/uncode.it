/**
 * pair — Level 0 Primitive
 * The simplest possible container. Two values, together.
 * The atom of data structures — everything more complex can be built from pairs.
 */

// Pair type: an immutable tuple of two values
export type Pair<A, B> = { readonly _fst: A; readonly _snd: B };

/**
 * Creates an immutable pair of two values.
 */
export function pair<A, B>(fst: A, snd: B): Pair<A, B> {
  return Object.freeze({ _fst: fst, _snd: snd });
}

/**
 * Returns the first element of a pair.
 */
export function first<A, B>(p: Pair<A, B>): A {
  return p._fst;
}

/**
 * Returns the second element of a pair.
 */
export function second<A, B>(p: Pair<A, B>): B {
  return p._snd;
}

/**
 * Maps two functions over the first and second elements of a pair.
 * Returns a new pair — original is unchanged.
 */
export function mapPair<A, B, C, D>(
  fn1: (a: A) => C,
  fn2: (b: B) => D,
  p: Pair<A, B>
): Pair<C, D> {
  return pair(fn1(p._fst), fn2(p._snd));
}

export default { pair, first, second, mapPair };
