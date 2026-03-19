/**
 * or -- Level 0 Primitive
 *
 * Logical disjunction with short-circuit evaluation.
 * At least one condition must be true. Complements `and`.
 */

/** Predicate function that tests a value of type T. */
type Predicate<T> = (x: T) => boolean;

/**
 * Direct disjunction with short-circuit evaluation.
 *
 * When `a` is true, `b` is never evaluated -- enabling safe short-circuit
 * semantics when `b` is a thunk `() => boolean`.
 *
 * @param a - First boolean operand
 * @param b - Second operand: a boolean or a deferred thunk
 * @returns true when at least one operand is true
 */
export function or(a: boolean, b: boolean | (() => boolean)): boolean {
  if (typeof a !== 'boolean') return false;
  if (a) return true;
  const resolved = typeof b === 'function' ? b() : b;
  return resolved === true;
}

/**
 * Predicate combiner: at least one predicate must return true.
 *
 * @param pred1 - First predicate
 * @param pred2 - Second predicate
 * @returns A predicate that is the disjunction of pred1 and pred2
 */
export function orFn<T>(pred1: Predicate<T>, pred2: Predicate<T>): Predicate<T> {
  return (x: T) => pred1(x) || pred2(x);
}

/**
 * N-ary predicate disjunction. At least one predicate must return true.
 * Short-circuits at first true. Empty list yields false (vacuous falsehood).
 *
 * @param predicates - Zero or more predicates to disjoin
 * @returns A single predicate that is the disjunction of all inputs
 */
export function orAll<T>(...predicates: ReadonlyArray<Predicate<T>>): Predicate<T> {
  return (x: T) => {
    for (const pred of predicates) {
      if (pred(x)) return true;
    }
    return false;
  };
}

export { or as default };
