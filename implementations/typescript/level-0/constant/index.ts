/**
 * constant — The factory of fixed values
 * 
 * Creates a function that always returns the same value, ignoring its input.
 * 
 * @param value - The value to always return
 * @returns A function that returns the value regardless of input
 */
export function constant<T>(value: T): (...args: unknown[]) => T {
  return () => value;
}

export default constant;
