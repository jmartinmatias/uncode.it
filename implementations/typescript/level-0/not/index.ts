/**
 * not — Level 0 Axiom
 * 
 * Logical negation. Inverts a boolean value.
 * Building block for all conditional logic.
 */
export function not(value: boolean): boolean {
  return !value;
}

/**
 * notFn — Predicate inverter
 * 
 * Wraps a predicate to return the opposite result.
 * notFn(isEven) returns isOdd.
 */
export function notFn<T>(predicate: (x: T) => boolean): (x: T) => boolean {
  return (x: T) => !predicate(x);
}
