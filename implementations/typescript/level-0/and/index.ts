/**
 * and -- Level 0 Primitive
 *
 * Logical conjunction with short-circuit evaluation.
 * Both conditions must be true. Also: combines predicates.
 */

/** Predicate function that tests a value of type T. */
type Predicate<T> = (x: T) => boolean;

/**
 * Direct conjunction with short-circuit evaluation.
 *
 * When `a` is false, `b` is never evaluated -- enabling safe short-circuit
 * semantics when `b` is a thunk `() => boolean`.
 *
 * @param a - First boolean operand
 * @param b - Second operand: a boolean or a deferred thunk
 * @returns true only when both operands are true
 */
export function and(a: boolean, b: boolean | (() => boolean)): boolean {
  if (typeof a !== 'boolean') return false;
  if (!a) return false;
  const resolved = typeof b === 'function' ? b() : b;
  return resolved === true;
}

/**
 * Predicate combiner: both predicates must return true.
 *
 * @param pred1 - First predicate
 * @param pred2 - Second predicate
 * @returns A predicate that is the conjunction of pred1 and pred2
 */
export function andFn<T>(pred1: Predicate<T>, pred2: Predicate<T>): Predicate<T> {
  return (x: T) => pred1(x) && pred2(x);
}

/**
 * N-ary predicate conjunction. All predicates must return true.
 * Short-circuits at first false. Empty list yields true (vacuous truth).
 *
 * @param predicates - Zero or more predicates to conjoin
 * @returns A single predicate that is the conjunction of all inputs
 */
export function andAll<T>(...predicates: ReadonlyArray<Predicate<T>>): Predicate<T> {
  return (x: T) => {
    for (const pred of predicates) {
      if (!pred(x)) return false;
    }
    return true;
  };
}

export { and as default };
