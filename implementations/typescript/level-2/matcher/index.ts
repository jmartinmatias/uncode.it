/**
 * matcher — Level 2 Primitive
 * Readable pattern-matching via an immutable builder.
 * Supports value equality, predicate functions, and a default (otherwise) case.
 * First match wins; throws MatchError when no case matches and no default.
 */

// ─── Error ────────────────────────────────────────────────────────────────────

/** Thrown when no case matches and no default handler is registered. */
export class MatchError extends Error {
  constructor(value: unknown) {
    super(`No match found for value of type '${typeof value}'`)
    this.name = 'MatchError'
  }
}

// ─── Pattern matching ────────────────────────────────────────────────────────

type Pattern<T> = T | ((value: T) => boolean)

const matches = <T>(pattern: Pattern<T>, value: T): boolean => {
  if (typeof pattern === 'function') {
    return (pattern as (v: T) => boolean)(value)
  }
  return Object.is(pattern, value)
}

// ─── Builder ──────────────────────────────────────────────────────────────────

interface Case<T, R> {
  readonly pattern: Pattern<T>
  readonly handler: (value: T) => R
}

/** Immutable builder for pattern-matching expressions. */
export interface MatcherBuilder<T, R> {
  /** Add a case: if pattern matches, call handler(value) and return the result. */
  when(pattern: Pattern<T>, handler: (value: T) => R): MatcherBuilder<T, R>
  /** Add a default (catch-all) case. Returns a new (immutable) builder. */
  otherwise(handler: (value: T) => R): MatcherBuilder<T, R>
  /** Finalise the builder and return a matching function. */
  build(): (value: T) => R
}

function createBuilder<T, R>(
  cases: readonly Case<T, R>[],
  defaultHandler: ((value: T) => R) | undefined,
): MatcherBuilder<T, R> {
  return {
    when(pattern: Pattern<T>, handler: (value: T) => R): MatcherBuilder<T, R> {
      return createBuilder([...cases, { pattern, handler }], defaultHandler)
    },
    otherwise(handler: (value: T) => R): MatcherBuilder<T, R> {
      return createBuilder(cases, handler)
    },
    build(): (value: T) => R {
      const frozenCases = [...cases]
      const frozenDefault = defaultHandler
      return (value: T): R => {
        for (let i = 0; i < frozenCases.length; i++) {
          if (matches(frozenCases[i].pattern, value)) {
            return frozenCases[i].handler(value)
          }
        }
        if (frozenDefault !== undefined) {
          return frozenDefault(value)
        }
        throw new MatchError(value)
      }
    },
  }
}

/**
 * Start building a pattern-matching expression.
 *
 * @example
 * const m = matcher<number, string>()
 *   .when(x => x > 0, () => 'positive')
 *   .when(x => x < 0, () => 'negative')
 *   .otherwise(() => 'zero')
 *   .build()
 *
 * m(5)  // 'positive'
 * m(-1) // 'negative'
 * m(0)  // 'zero'
 */
export function matcher<T = unknown, R = unknown>(): MatcherBuilder<T, R> {
  return createBuilder<T, R>([], undefined)
}

export default { matcher, MatchError }
