/**
 * curry -- Level 0 Axiom
 *
 * Transforms a multi-argument function into a chain of single-argument functions.
 * The structural version of partial -- where partial fixes specific arguments,
 * curry transforms the entire calling convention.
 */

/**
 * AnyFunction uses `any` for its parameter and return types deliberately.
 *
 * **Why `any` is required here (intentional trade-off):**
 * TypeScript's type system requires `any` in this position because curry must
 * accept functions with specific parameter types (e.g., `(a: number) => number`).
 * Using `unknown` would make those functions incompatible due to contravariance
 * of function parameter types -- a function expecting `number` cannot be assigned
 * to one expecting `unknown` in parameter position. Similarly, the return type
 * of a curried function is inherently recursive (it returns either the final
 * result or another curried function) which TypeScript cannot express precisely.
 *
 * This is the standard approach used by libraries like Ramda and lodash/fp.
 * Callers wanting type safety should cast the result to their expected signature.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type AnyFunction = (...args: any[]) => any;

/**
 * curry(fn) -> curriedFn
 *
 * Returns a new function that accepts arguments one at a time or in groups.
 * It collects arguments until the arity (number of expected arguments) of the
 * original function `fn` is met. Then, it calls the original function with
 * the collected arguments.
 *
 * **Zero-arity behaviour:** When `fn.length === 0`, the function is invoked
 * immediately and the result is returned. This matches the mathematical
 * convention: a nullary function is equivalent to its value.
 *
 * **Type safety note:** The return type uses `any` because TypeScript cannot
 * express the recursive curried type `(a: A) => (b: B) => ... => R` generically.
 * This is an inherent limitation of TypeScript's type system, not a design flaw.
 * Callers should cast the result to their expected curried signature.
 *
 * @param fn - The function to curry.
 * @returns A curried version of the function.
 *
 * @example
 * const add = curry((a: number, b: number) => a + b)
 * const add5 = add(5) as (b: number) => number
 * add5(3) // 8
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function curry<T extends AnyFunction>(fn: T): (...args: any[]) => any {
  const arity = fn.length;

  /** Zero-arg: invoke immediately (nullary function === its value). */
  if (arity === 0) {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return fn() as any;
  }

  /** Single-arg: no currying needed. */
  if (arity === 1) {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return fn as (...args: any[]) => any;
  }

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  function curried(...args: any[]): any {
    if (args.length >= arity) {
      return fn(...args.slice(0, arity));
    }
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return (...nextArgs: any[]) => curried(...args.concat(nextArgs));
  }

  return curried;
}
