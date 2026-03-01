/**
 * if-then — Level 1 Primitive
 * Composable conditional execution
 */

export function ifThen<I, T, E = undefined>(
  predicate: (input: I) => boolean | unknown,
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

export function ifThenAsync<I, T, E = undefined>(
  predicate: (input: I) => boolean | unknown | Promise<boolean | unknown>,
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
