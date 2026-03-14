/**
 * partial -- Level 0 Primitive
 *
 * Partial application. Fix some arguments of a function, return a new function
 * that takes the rest. The mechanism that makes all curried APIs possible.
 */

/**
 * Fix the leading arguments of a function, returning a new function for the rest.
 *
 * @remarks
 * TypeScript cannot express the exact relationship between `fixedArgs` and
 * `remainingArgs` in a fully type-safe way without variadic tuple manipulation
 * at the call site. The internal cast through `unknown` bridges the collected
 * args array to the original function's parameter tuple. Callers should
 * constrain the returned function's type at the call site when precision is
 * needed.
 *
 * @param fn - The function to partially apply
 * @param fixedArgs - The leading arguments to fix
 * @returns A function accepting the remaining arguments
 */
export function partial<T extends unknown[], R>(
  fn: (...args: T) => R,
  ...fixedArgs: T[number][]
): (...remainingArgs: unknown[]) => R {
  return (...remainingArgs: unknown[]): R => {
    const allArgs = [...fixedArgs, ...remainingArgs] as unknown as T;
    return fn(...allArgs);
  };
}

export { partial as default };
