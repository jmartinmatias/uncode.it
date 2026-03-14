/**
 * if-then — Level 1 Primitive
 *
 * Composable conditional execution. Predicate must return `boolean`
 * for type safety — use explicit `Boolean(x)` coercion if needed.
 */

/**
 * Conditional execution: if `predicate` returns true, run `thenBranch`;
 * otherwise run `elseBranch` (if provided).
 *
 * When `elseBranch` is provided, the return type is `T | E`.
 * When omitted, it defaults to returning `undefined`.
 */
export function ifThen<I, T, E>(
  predicate: (input: I) => boolean,
  thenBranch: (input: I) => T,
  elseBranch: (input: I) => E
): (input: I) => T | E
export function ifThen<I, T>(
  predicate: (input: I) => boolean,
  thenBranch: (input: I) => T
): (input: I) => T | undefined
export function ifThen<I, T, E>(
  predicate: (input: I) => boolean,
  thenBranch: (input: I) => T,
  elseBranch?: (input: I) => E
): (input: I) => T | E | undefined {
  return (input: I): T | E | undefined => {
    if (predicate(input)) {
      return thenBranch(input)
    }
    if (elseBranch !== undefined) {
      return elseBranch(input)
    }
    return undefined
  }
}

/**
 * Async variant of `ifThen`.
 */
export function ifThenAsync<I, T, E>(
  predicate: (input: I) => boolean | Promise<boolean>,
  thenBranch: (input: I) => T | Promise<T>,
  elseBranch: (input: I) => E | Promise<E>
): (input: I) => Promise<T | E>
export function ifThenAsync<I, T>(
  predicate: (input: I) => boolean | Promise<boolean>,
  thenBranch: (input: I) => T | Promise<T>
): (input: I) => Promise<T | undefined>
export function ifThenAsync<I, T, E>(
  predicate: (input: I) => boolean | Promise<boolean>,
  thenBranch: (input: I) => T | Promise<T>,
  elseBranch?: (input: I) => E | Promise<E>
): (input: I) => Promise<T | E | undefined> {
  return async (input: I): Promise<T | E | undefined> => {
    const result = await predicate(input)
    if (result) {
      return thenBranch(input)
    }
    if (elseBranch !== undefined) {
      return elseBranch(input)
    }
    return undefined
  }
}

export default { ifThen, ifThenAsync }
