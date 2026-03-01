/**
 * partial — Level 0 Primitive
 * Partial application. Fix some arguments of a function,
 * return a new function that takes the rest.
 */

/**
 * Partially applies a function with fixed leading arguments.
 * partial(fn, a, b)(c) === fn(a, b, c)
 * partial(fn, a, b) with all args === fn(a, b) immediately
 */
export function partial<T>(
  fn: (...args: any[]) => T,
  ...fixedArgs: any[]
): any {
  // If all required args are supplied, call immediately
  if (fixedArgs.length >= fn.length) {
    return fn(...fixedArgs);
  }
  return (...remainingArgs: any[]): T => fn(...fixedArgs, ...remainingArgs);
}

/**
 * Auto-currying. Returns a function that accumulates arguments until
 * the original function's arity is satisfied.
 * curry(fn)(a)(b) === fn(a, b)
 * curry(fn)(a, b) also works
 */
export function curry<T>(fn: (...args: any[]) => T): any {
  const arity = fn.length;
  
  function curried(...args: any[]): any {
    if (args.length >= arity) {
      return fn(...args);
    }
    return (...moreArgs: any[]) => curried(...args, ...moreArgs);
  }
  
  return curried;
}

export default { partial, curry };
