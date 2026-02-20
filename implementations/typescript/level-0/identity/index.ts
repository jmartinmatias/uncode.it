/**
 * identity — Level 0 Axiom
 * 
 * The simplest possible function. Returns its input unchanged.
 * The zero element of function composition.
 */
export function identity<T>(x: T): T {
  return x;
}
