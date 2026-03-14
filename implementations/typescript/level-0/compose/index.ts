/**
 * compose -- Level 0 Axiom
 *
 * Function composition. The most fundamental combinator.
 * compose(f, g)(x) = g(f(x)) -- left-to-right.
 */
export function compose<A, B, C>(
  f: (a: A) => B,
  g: (b: B) => C
): (a: A) => C {
  return (x: A) => g(f(x));
}

/**
 * composeRight -- Right-to-left composition (mathematical convention)
 * composeRight(f, g)(x) = f(g(x))
 */
export function composeRight<A, B, C>(
  f: (b: B) => C,
  g: (a: A) => B
): (a: A) => C {
  return (x: A) => f(g(x));
}

/**
 * composeAll -- N-ary left-to-right composition
 * composeAll(f, g, h)(x) = h(g(f(x)))
 * composeAll() = identity
 *
 * @remarks
 * **Intentional use of `any`:** TypeScript cannot track intermediate types
 * through a variadic chain of arbitrarily-typed functions. Using `unknown`
 * would prevent passing concrete functions like `(x: number) => number`
 * due to contravariance of function parameter types. The `any` here is a
 * deliberate type-system escape hatch -- the same approach used by Ramda,
 * lodash/fp, and similar libraries. Callers should cast the result to their
 * expected signature at the call site for type safety.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function composeAll(
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  ...fns: Array<(x: any) => any>
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): (x: any) => any {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  if (fns.length === 0) return (x: any) => x;
  if (fns.length === 1) return fns[0];
  return fns.reduce(
    (acc, fn) => (x: unknown) => fn(acc(x))
  );
}
