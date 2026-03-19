/**
 * curry -- Level 0 Axiom
 *
 * Transforms a multi-argument function into a chain of single-argument
 * functions. Supports partial application at each step:
 * curry(f)(a, b) === curry(f)(a)(b).
 *
 * Uses `any` deliberately for parameter/return types because TypeScript
 * cannot express the recursive curried type generically. This is the
 * standard approach used by Ramda and lodash/fp. Cast the result at the
 * call site for type safety.
 */

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyFn = (...args: any[]) => any;

/**
 * Curry a function.
 *
 * - Zero-arity: invoked immediately (nullary function is its value)
 * - Unary: returned as-is (already single-argument)
 * - N-ary: returns a function collecting args one at a time or in groups,
 *   calling the original when enough args are gathered
 *
 * Extra arguments beyond fn.length are ignored.
 * The curried function preserves remaining arity via `.length`.
 *
 * @param fn - The function to curry
 * @returns A curried version of fn
 *
 * @example
 * const add = curry((a: number, b: number) => a + b);
 * add(1)(2); // 3
 * add(1, 2); // 3
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function curry<T extends AnyFn>(fn: T): any {
  const arity = fn.length;

  if (arity === 0) return fn();
  if (arity === 1) return fn;

  const curried = (...collected: unknown[]): unknown => {
    if (collected.length >= arity) {
      return fn(...collected.slice(0, arity));
    }
    const next = (...more: unknown[]): unknown => curried(...collected, ...more);
    Object.defineProperty(next, 'length', { value: arity - collected.length });
    return next;
  };

  Object.defineProperty(curried, 'length', { value: arity });
  return curried;
}
