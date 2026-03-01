/**
 * or — Level 0 Primitive
 * Logical disjunction with short-circuit evaluation.
 */

/**
 * Direct boolean disjunction with short-circuit.
 * or(true, x) → true without evaluating x if x is a thunk.
 * Accepts a lazy second argument (thunk) to enable genuine short-circuit.
 */
export function or(a: boolean, b: boolean | (() => boolean)): boolean {
  if (a) return true;
  return typeof b === 'function' ? b() : b;
}

/**
 * Predicate combiner: at least one predicate must return true.
 * orFn(p1, p2)(x) ≡ or(p1(x), p2(x))
 */
export function orFn<T>(
  pred1: (x: T) => boolean,
  pred2: (x: T) => boolean
): (x: T) => boolean {
  return (x: T) => pred1(x) || pred2(x);
}

/**
 * N-ary: any predicate must return true (short-circuits at first true).
 * orAll() → always false (vacuous: no condition satisfied)
 */
export function orAll<T>(
  ...predicates: Array<(x: T) => boolean>
): (x: T) => boolean {
  return (x: T) => {
    for (const pred of predicates) {
      if (pred(x)) return true;
    }
    return false;
  };
}

export default { or, orFn, orAll };
