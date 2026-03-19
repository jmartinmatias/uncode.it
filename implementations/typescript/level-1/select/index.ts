/**
 * select -- Level 1 Primitive
 *
 * Pattern matching: maps input to the first matching branch.
 * Composable, pipe-friendly, and short-circuiting.
 */

/** A single case: a predicate (`when`) and a result producer (`then`). */
export interface SelectCase<I, R> {
  readonly when: (input: I) => boolean
  readonly then: (input: I) => R
}

/**
 * With a `defaultCase`, the return type is guaranteed `R`.
 */
export function select<I, R>(
  cases: readonly SelectCase<I, R>[],
  defaultCase: (input: I) => R,
): (input: I) => R

/**
 * Without a `defaultCase`, `undefined` is possible when nothing matches.
 */
export function select<I, R>(
  cases: readonly SelectCase<I, R>[],
): (input: I) => R | undefined

export function select<I, R>(
  cases: readonly SelectCase<I, R>[],
  defaultCase?: (input: I) => R,
): (input: I) => R | undefined {
  return (input) => {
    for (const { when, then } of cases) {
      if (when(input)) return then(input)
    }
    return defaultCase?.(input)
  }
}

/** Async variant of a select case. */
export interface SelectCaseAsync<I, R> {
  readonly when: (input: I) => boolean | Promise<boolean>
  readonly then: (input: I) => R | Promise<R>
}

/**
 * Async variant of `select`. Awaits predicates and branches.
 */
export function selectAsync<I, R>(
  cases: readonly SelectCaseAsync<I, R>[],
  defaultCase: (input: I) => R | Promise<R>,
): (input: I) => Promise<R>

export function selectAsync<I, R>(
  cases: readonly SelectCaseAsync<I, R>[],
): (input: I) => Promise<R | undefined>

export function selectAsync<I, R>(
  cases: readonly SelectCaseAsync<I, R>[],
  defaultCase?: (input: I) => R | Promise<R>,
): (input: I) => Promise<R | undefined> {
  return async (input) => {
    for (const { when, then } of cases) {
      if (await when(input)) return then(input)
    }
    return defaultCase?.(input)
  }
}

export default { select, selectAsync }
