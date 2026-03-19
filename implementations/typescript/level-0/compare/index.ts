/**
 * compare -- Level 0 Primitive
 *
 * Ordering comparison. Determines the relative order of two values.
 * Returns -1 if a < b, 0 if a equals b, 1 if a > b.
 */

/** Tri-state ordering result. */
export type CompareResult = -1 | 0 | 1;

/** A comparator function for values of type T. */
export type Comparator<T> = (a: T, b: T) => CompareResult;

/**
 * Compare two values using natural ordering.
 *
 * Numbers use numeric ordering; strings use lexicographic ordering.
 * NaN is treated as equal to NaN and greater than all finite numbers,
 * providing a total order that is safe for sorting.
 *
 * @param a - First value
 * @param b - Second value
 * @returns -1, 0, or 1
 */
export function compare<T extends string | number>(a: T, b: T): CompareResult {
  if (typeof a === 'number' && typeof b === 'number') {
    const aNaN = Number.isNaN(a);
    const bNaN = Number.isNaN(b);
    if (aNaN && bNaN) return 0;
    if (aNaN) return 1;
    if (bNaN) return -1;
  }
  if (a < b) return -1;
  if (a > b) return 1;
  return 0;
}

/**
 * Create a comparator that orders by a derived value.
 *
 * @param fn - Projection function to extract the comparable key
 * @returns A comparator for the source type
 */
export function compareBy<T, U extends string | number>(fn: (x: T) => U): Comparator<T> {
  return (a: T, b: T) => compare(fn(a), fn(b));
}

/**
 * Reverse a comparator -- flip the ordering.
 *
 * @param cmp - The comparator to reverse
 * @returns A comparator with the opposite ordering
 */
export function reverseCompare<T>(cmp: Comparator<T>): Comparator<T> {
  return (a: T, b: T) => cmp(b, a);
}

export default compare;
