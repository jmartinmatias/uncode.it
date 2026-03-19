/**
 * compose -- Level 0 Axiom
 *
 * Function composition. The most fundamental combinator.
 * compose(f, g)(x) = g(f(x)) -- left-to-right (pipe order).
 */

/**
 * Left-to-right composition of two functions.
 * compose(f, g)(x) applies f first, then g to the result.
 *
 * @param f - First function (applied first)
 * @param g - Second function (applied to f's result)
 * @returns A new function that is the composition of f and g
 */
export function compose<A, B, C>(
  f: (a: A) => B,
  g: (b: B) => C,
): (a: A) => C {
  return (x: A) => g(f(x));
}

/**
 * Right-to-left composition (mathematical convention).
 * composeRight(f, g)(x) applies g first, then f to the result.
 *
 * @param f - Outer function (applied second)
 * @param g - Inner function (applied first)
 * @returns A new function that is the right-to-left composition
 */
export function composeRight<A, B, C>(
  f: (b: B) => C,
  g: (a: A) => B,
): (a: A) => C {
  return (x: A) => f(g(x));
}

/**
 * N-ary left-to-right composition.
 * composeAll(f, g, h)(x) = h(g(f(x)))
 * composeAll() with no functions returns identity.
 *
 * Uses `any` deliberately: TypeScript cannot track intermediate types through
 * a variadic chain of arbitrarily-typed functions. This is the standard
 * approach used by Ramda, lodash/fp, and similar libraries. Cast the result
 * at the call site for type safety.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Fn = (x: any) => any;

export function composeAll(...fns: Fn[]): Fn {
  if (fns.length === 0) return <T>(x: T): T => x;
  if (fns.length === 1) return fns[0];
  return (x: unknown) => {
    let result = x;
    for (const fn of fns) {
      result = fn(result);
    }
    return result;
  };
}
