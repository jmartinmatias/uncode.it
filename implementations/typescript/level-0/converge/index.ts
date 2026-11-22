/**
 * converge — one input, two functions, one combined answer
 *
 * converge(combine, f, g)(x) = combine(f(x), g(x)). With identity and constant it is the
 * third of the I, K, S combinators: converge(combine, identity, g) is S.
 *
 * @param combine - Joins the two answers
 * @param f - First view of the input
 * @param g - Second view of the input
 * @returns A function that gives its input to f and g and combines the results
 */
export function converge<A, B, C, D>(
  combine: (b: B, c: C) => D,
  f: (a: A) => B,
  g: (a: A) => C,
): (a: A) => D {
  return (a: A) => combine(f(a), g(a));
}

export default converge;
