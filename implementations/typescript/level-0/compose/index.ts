/**
 * compose — Level 0 Axiom
 *
 * Function composition. The most fundamental combinator.
 * compose(f, g)(x) = g(f(x)) — left-to-right.
 */
export function compose<A, B, C>(
  f: (a: A) => B,
  g: (b: B) => C
): (a: A) => C {
  return (x: A) => g(f(x));
}

/**
 * composeRight — Right-to-left composition (mathematical convention)
 * composeRight(f, g)(x) = f(g(x))
 */
export function composeRight<A, B, C>(
  f: (b: B) => C,
  g: (a: A) => B
): (a: A) => C {
  return (x: A) => f(g(x));
}

/**
 * composeAll — N-ary left-to-right composition
 * composeAll(f, g, h)(x) = h(g(f(x)))
 * composeAll() = identity
 *
 * Note: `any` is used here because TypeScript cannot track the intermediate
 * types through a variadic chain of arbitrarily-typed functions. Each function's
 * output type must match the next function's input type, but this constraint
 * can only be enforced at the call site, not in the generic signature.
 */
export function composeAll(
  ...fns: Array<(x: any) => any>
): (x: any) => any {
  if (fns.length === 0) return (x: any) => x;
  if (fns.length === 1) return fns[0];
  return fns.reduce(
    (acc, fn) => (x: unknown) => fn(acc(x))
  );
}
