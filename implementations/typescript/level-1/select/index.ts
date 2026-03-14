/**
 * select — Level 1 Primitive
 *
 * Pattern matching: maps input to first matching branch.
 * Predicate (`when`) must return `boolean` for type safety.
 */

export interface SelectCase<I, R> {
  when: (input: I) => boolean
  then: (input: I) => R
}

/**
 * With a `defaultCase`, the return type is `R` (never undefined).
 */
export function select<I, R>(
  cases: SelectCase<I, R>[],
  defaultCase: (input: I) => R
): (input: I) => R

/**
 * Without a `defaultCase`, the return type includes `undefined`.
 */
export function select<I, R>(
  cases: SelectCase<I, R>[]
): (input: I) => R | undefined

export function select<I, R>(
  cases: SelectCase<I, R>[],
  defaultCase?: (input: I) => R
): (input: I) => R | undefined {
  return (input: I): R | undefined => {
    for (const c of cases) {
      if (c.when(input)) {
        return c.then(input)
      }
    }
    if (defaultCase !== undefined) {
      return defaultCase(input)
    }
    return undefined
  }
}

export interface SelectCaseAsync<I, R> {
  when: (input: I) => boolean | Promise<boolean>
  then: (input: I) => R | Promise<R>
}

/**
 * Async variant of `select`.
 */
export function selectAsync<I, R>(
  cases: SelectCaseAsync<I, R>[],
  defaultCase: (input: I) => R | Promise<R>
): (input: I) => Promise<R>

export function selectAsync<I, R>(
  cases: SelectCaseAsync<I, R>[]
): (input: I) => Promise<R | undefined>

export function selectAsync<I, R>(
  cases: SelectCaseAsync<I, R>[],
  defaultCase?: (input: I) => R | Promise<R>
): (input: I) => Promise<R | undefined> {
  return async (input: I): Promise<R | undefined> => {
    for (const c of cases) {
      const matched = await c.when(input)
      if (matched) {
        return c.then(input)
      }
    }
    if (defaultCase !== undefined) {
      return defaultCase(input)
    }
    return undefined
  }
}

export default { select, selectAsync }
