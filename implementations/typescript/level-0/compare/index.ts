/**
 * compare -- Ordering comparison
 *
 * Determines the relative order of two values.
 * Returns -1 if a < b, 0 if a === b, 1 if a > b.
 */

export type CompareResult = -1 | 0 | 1;
export type Comparator<T> = (a: T, b: T) => CompareResult;

/**
 * Compare two values using natural ordering.
 *
 * Works with comparable types that support the `<` and `>` operators,
 * primarily `string` (lexicographic) and `number` (numeric).
 *
 * NaN handling: NaN is not comparable to any number. When either operand
 * is NaN the result is `NaN` (as a number), signalling an undefined ordering.
 * This prevents NaN from silently comparing equal to anything.
 */
export function compare<T extends string | number>(a: T, b: T): CompareResult | number {
  // Guard: NaN is incomparable -- propagate NaN to signal undefined ordering
  if (typeof a === 'number' && typeof b === 'number') {
    if (Number.isNaN(a) || Number.isNaN(b)) {
      return NaN;
    }
  }
  if (a < b) return -1;
  if (a > b) return 1;
  return 0;
}

/**
 * Create a comparator that compares by a derived value.
 * compareBy(fn)(a, b) === compare(fn(a), fn(b))
 */
export function compareBy<T, U extends string | number>(fn: (x: T) => U): (a: T, b: T) => CompareResult | number {
  return (a: T, b: T) => compare(fn(a), fn(b));
}

/**
 * Reverse a comparator -- flip the ordering.
 * reverseCompare(cmp)(a, b) === cmp(b, a)
 */
export function reverseCompare<T>(cmp: Comparator<T>): Comparator<T> {
  return (a: T, b: T): CompareResult => cmp(b, a);
}

export default compare;
