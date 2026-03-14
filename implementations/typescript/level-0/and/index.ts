/**
 * and -- Level 0 Primitive
 *
 * Logical conjunction with short-circuit evaluation.
 */

/** A thunk that defers boolean evaluation for short-circuit semantics. */
type BoolThunk = () => boolean;

/**
 * Direct conjunction with short-circuit evaluation.
 *
 * The second argument `b` may be a thunk `() => boolean` to enable
 * short-circuit semantics: when `a` is false, the thunk is never called,
 * avoiding potentially expensive computation. This mirrors how `&&` works
 * in JavaScript but makes the deferred evaluation explicit in the type.
 */
export function and(a: boolean, b: boolean | BoolThunk): boolean {
  if (!a) return false;
  return typeof b === 'function' ? (b as BoolThunk)() : b;
}

/**
 * Predicate combiner: both predicates must return true.
 */
export function andFn<T>(
  pred1: (x: T) => boolean,
  pred2: (x: T) => boolean,
): (x: T) => boolean {
  return (x: T) => pred1(x) && pred2(x);
}

/**
 * N-ary: all predicates must be true (short-circuits at first false).
 */
export function andAll<T>(
  ...predicates: Array<(x: T) => boolean>
): (x: T) => boolean {
  return (x: T) => {
    for (const pred of predicates) {
      if (!pred(x)) return false;
    }
    return true; // vacuous truth if empty
  };
}

export { and as default };
