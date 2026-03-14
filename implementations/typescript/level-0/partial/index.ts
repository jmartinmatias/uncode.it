/**
 * partial — Level 0 Primitive
 * Partial application. Fix some arguments of a function, return a new function
 * that takes the rest. The mechanism that makes all curried APIs possible.
 */

/**
 * Fix some arguments of a function, return a new function for remaining args.
 * If all args are provided, result is returned immediately.
 *
 * Note: The spread of fixed + remaining args cannot be fully typed without
 * variadic tuple manipulation. The cast through `unknown` bridges the gap
 * between the collected args array and the original function's parameter tuple.
 */
export function partial<T extends unknown[], R>(
  fn: (...args: T) => R,
  ...fixedArgs: Partial<T>
): (...remainingArgs: unknown[]) => R {
  return (...remainingArgs: unknown[]): R => {
    const allArgs = [...fixedArgs, ...remainingArgs] as unknown as T
    return fn(...allArgs)
  }
}

export default { partial }
