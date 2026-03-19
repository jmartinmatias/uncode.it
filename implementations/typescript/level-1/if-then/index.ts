/**
 * if-then -- Level 1 Primitive
 *
 * Composable conditional execution. Pure, generic, pipe-friendly.
 */

/**
 * Create a conditional function: if `predicate(input)` is true, run `thenBranch`;
 * otherwise run `elseBranch` (returning `undefined` when omitted).
 *
 * @param predicate - Condition to evaluate
 * @param thenBranch - Executed when predicate returns true
 * @param elseBranch - Executed when predicate returns false (optional)
 * @returns A composable function `(input) => T | E | undefined`
 */
export function ifThen<I, T, E>(
  predicate: (input: I) => boolean,
  thenBranch: (input: I) => T,
  elseBranch: (input: I) => E,
): (input: I) => T | E

export function ifThen<I, T>(
  predicate: (input: I) => boolean,
  thenBranch: (input: I) => T,
): (input: I) => T | undefined

export function ifThen<I, T, E>(
  predicate: (input: I) => boolean,
  thenBranch: (input: I) => T,
  elseBranch?: (input: I) => E,
): (input: I) => T | E | undefined {
  return (input) =>
    predicate(input)
      ? thenBranch(input)
      : elseBranch !== undefined
        ? elseBranch(input)
        : undefined
}

/**
 * Async variant of `ifThen`. Awaits the predicate and the chosen branch.
 *
 * @param predicate - Async condition to evaluate
 * @param thenBranch - Executed when predicate resolves to true
 * @param elseBranch - Executed when predicate resolves to false (optional)
 * @returns A composable async function
 */
export function ifThenAsync<I, T, E>(
  predicate: (input: I) => boolean | Promise<boolean>,
  thenBranch: (input: I) => T | Promise<T>,
  elseBranch: (input: I) => E | Promise<E>,
): (input: I) => Promise<T | E>

export function ifThenAsync<I, T>(
  predicate: (input: I) => boolean | Promise<boolean>,
  thenBranch: (input: I) => T | Promise<T>,
): (input: I) => Promise<T | undefined>

export function ifThenAsync<I, T, E>(
  predicate: (input: I) => boolean | Promise<boolean>,
  thenBranch: (input: I) => T | Promise<T>,
  elseBranch?: (input: I) => E | Promise<E>,
): (input: I) => Promise<T | E | undefined> {
  return async (input) =>
    (await predicate(input))
      ? thenBranch(input)
      : elseBranch !== undefined
        ? elseBranch(input)
        : undefined
}

export default { ifThen, ifThenAsync }
