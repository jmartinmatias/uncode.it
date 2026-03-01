/**
 * flip — Reverse argument order
 * 
 * Reverses the argument order of a two-argument function.
 * Essential for composability when argument order is wrong.
 * 
 * @param fn - A function taking (a, b)
 * @returns A function taking (b, a) that calls fn(a, b)
 */
export function flip<A, B, R>(
  fn: (a: A, b: B) => R
): (b: B, a: A) => R {
  return (b: B, a: A) => fn(a, b);
}

export default flip;
