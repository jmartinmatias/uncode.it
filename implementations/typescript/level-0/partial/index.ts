/**
 * partial -- Level 0 Primitive
 *
 * Partial application. Fix some leading arguments of a function, returning
 * a new function that accepts the rest. The mechanism that makes curried
 * APIs possible.
 */

/**
 * Fix the leading arguments of a function.
 *
 * partial(fn, a, b)(c, d) === fn(a, b, c, d)
 *
 * The returned function's `.length` reflects the remaining arity, making
 * it composable with curry and other arity-aware combinators.
 *
 * @param fn - The function to partially apply
 * @param fixedArgs - The leading arguments to fix
 * @returns A function accepting the remaining arguments
 *
 * @example
 * const add5 = partial((a, b) => a + b, 5);
 * add5(3); // 8
 */
export function partial<T extends unknown[], R>(
  fn: (...args: T) => R,
  ...fixedArgs: Partial<T>
): (...remainingArgs: unknown[]) => R {
  const result = (...remainingArgs: unknown[]): R => {
    const allArgs = [...fixedArgs, ...remainingArgs] as unknown as T;
    return fn(...allArgs);
  };

  // Expose remaining arity for composability with curry and other combinators
  const remaining = Math.max(0, fn.length - fixedArgs.length);
  Object.defineProperty(result, 'length', { value: remaining });

  return result;
}

export { partial as default };
