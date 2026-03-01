/**
 * partial — Level 0 Primitive
 * Partial application. Fix some arguments of a function, return a new function
 * that takes the rest. The mechanism that makes all curried APIs possible.
 */

/**
 * Fix some arguments of a function, return a new function for remaining args.
 * If all args are provided, result is returned immediately.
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

/**
 * Auto-curry a function. Returns a curried version that can be called one
 * argument at a time, or with multiple arguments at once.
 */
export function curry<T extends unknown[], R>(
  fn: (...args: T) => R
): unknown {
  const arity = fn.length

  function curried(...args: unknown[]): unknown {
    if (args.length >= arity) {
      return fn(...(args as unknown as T))
    }
    return (...moreArgs: unknown[]) => curried(...args, ...moreArgs)
  }

  return curried
}

export default { partial, curry }
