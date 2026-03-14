/**
 * curry — Level 0 Axiom
 *
 * Transforms a multi-argument function into a chain of single-argument functions.
 * The structural version of partial — where partial fixes specific arguments,
 * curry transforms the entire calling convention.
 */

/**
 * AnyFunction uses `any` for its parameter types deliberately.
 * TypeScript's type system requires `any` here because curry must accept
 * functions with specific parameter types (e.g., `(a: number) => number`).
 * Using `unknown` would make those functions incompatible due to contravariance
 * of function parameter types — a function expecting `number` cannot be assigned
 * to one expecting `unknown` in parameter position.
 */
type AnyFunction = (...args: any[]) => any;

/**
 * curry(fn) -> curriedFn
 *
 * Returns a new function that accepts arguments one at a time or in groups.
 * It collects arguments until the arity (number of expected arguments) of the
 * original function `fn` is met. Then, it calls the original function with
 * the collected arguments.
 *
 * Note: The return type is not fully expressible in TypeScript's type system
 * because curried functions have a recursive structure that depends on the
 * number of remaining arguments. Callers should cast the result as needed.
 *
 * @param fn The function to curry.
 * @returns A curried version of the function.
 */
export function curry<T extends AnyFunction>(fn: T): (...args: any[]) => any {
  const arity = fn.length;

  // If the function takes 0 or 1 argument, no currying is needed or possible.
  if (arity === 0) {
    return fn() as any;
  } else if (arity === 1) {
    return fn as (...args: any[]) => any;
  }

  function curried(...args: any[]): any {
    // If enough arguments are collected, call the original function
    if (args.length >= arity) {
      return fn(...args.slice(0, arity));
    }

    // Otherwise, return a new function that collects more arguments
    return (...nextArgs: any[]) => {
      return curried(...args.concat(nextArgs));
    };
  }

  return curried;
}
