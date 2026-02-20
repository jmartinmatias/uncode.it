/**
 * apply — Level 0 Axiom
 *
 * Function application. The most fundamental operation: give a value to a
 * function. Everything else is sugar on top of apply.
 *
 * Making application explicit enables metaprogramming:
 * compose(f, g)(x) = apply(g, apply(f, x))
 */

/**
 * apply(fn, value) → fn(value)
 *
 * The explicit bridge between data and computation.
 */
export function apply<A, B>(fn: (a: A) => B, value: A): B {
  return fn(value);
}

/**
 * applyTo(value)(fn) → fn(value)
 *
 * Flipped apply — value first, function second.
 * Useful for applying many functions to one value:
 *   [fn1, fn2, fn3].map(applyTo(5))
 */
export function applyTo<A>(value: A): <B>(fn: (a: A) => B) => B {
  return <B>(fn: (a: A) => B): B => fn(value);
}

/**
 * applyAll(fn, values) → fn(v1, v2, ..., vN)
 *
 * Spread application. Calls a multi-arg function with an array of arguments.
 */
export function applyAll<T, R>(fn: (...args: T[]) => R, values: T[]): R {
  return fn(...values);
}

/**
 * applyLater(fn, value) → () → fn(value)
 *
 * Deferred application. Returns a thunk that captures fn + value.
 * The computation doesn't happen until you call the returned function.
 */
export function applyLater<A, B>(fn: (a: A) => B, value: A): () => B {
  return () => fn(value);
}
