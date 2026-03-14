/**
 * or -- Level 0 Primitive
 *
 * Logical disjunction with short-circuit evaluation.
 * Complements `and`. Boolean algebra completeness with AND + NOT.
 */

/** A thunk that defers boolean evaluation for short-circuit semantics. */
type BoolThunk = () => boolean;

/**
 * Direct disjunction with short-circuit evaluation.
 *
 * The second argument `b` may be a thunk `() => boolean` to enable
 * short-circuit semantics: when `a` is true, the thunk is never called,
 * avoiding potentially expensive computation. This mirrors how `||` works
 * in JavaScript but makes the deferred evaluation explicit in the type.
 */
export function or(a: boolean, b: boolean | BoolThunk): boolean {
  if (a) return true;
  return typeof b === 'function' ? (b as BoolThunk)() : b;
}

/**
 * Predicate combiner: at least one predicate must return true.
 */
export function orFn<T>(
  pred1: (x: T) => boolean,
  pred2: (x: T) => boolean,
): (x: T) => boolean {
  return (x: T) => pred1(x) || pred2(x);
}

/**
 * N-ary: at least one predicate must be true (short-circuits at first true).
 */
export function orAll<T>(
  ...predicates: Array<(x: T) => boolean>
): (x: T) => boolean {
  return (x: T) => {
    for (const pred of predicates) {
      if (pred(x)) return true;
    }
    return false; // vacuous: no condition satisfied
  };
}

export { or as default };
