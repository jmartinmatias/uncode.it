/**
 * matcher — Level 2 Primitive
 * Readable pattern-matching via an immutable builder.
 * Supports value equality, predicate functions, and a default (otherwise) case.
 * First match wins; throws MatchError when no case matches and no default.
 *
 * Design notes (performance):
 * - Each when()/otherwise() returns a NEW builder (immutable API). The cases
 *   array is copied per call via spread to maintain immutability. For typical
 *   matcher chains (< 50 patterns) this is negligible. The final build()
 *   snapshots once, so the match function itself has zero allocation overhead.
 */

// ─── Error ────────────────────────────────────────────────────────────────────

export class MatchError extends Error {
  constructor(value: unknown) {
    // Redact the actual value to avoid leaking sensitive data (passwords, tokens, PII)
    // in error messages / stack traces. Only the type is disclosed.
    super(`No match found for value of type '${typeof value}'`)
    this.name = 'MatchError'
  }
}

// ─── Pattern matching helpers ─────────────────────────────────────────────────

type Pattern<T> = T | ((value: T) => boolean)

function matches<T>(pattern: Pattern<T>, value: T): boolean {
  if (typeof pattern === 'function') {
    return (pattern as (v: T) => boolean)(value)
  }
  // Primitive / reference equality
  return Object.is(pattern, value)
}

// ─── Builder ──────────────────────────────────────────────────────────────────

type Case<T, R> = {
  pattern: Pattern<T>
  handler: (value: T) => R
}

export interface MatcherBuilder<T, R> {
  /** Add a case: if pattern matches, call handler(value) and return the result. */
  when(pattern: Pattern<T>, handler: (value: T) => R): MatcherBuilder<T, R>
  /**
   * Add a default (catch-all) case executed when nothing else matches.
   * Returns a new (immutable) builder; does NOT mutate the original.
   */
  otherwise(handler: (value: T) => R): MatcherBuilder<T, R>
  /**
   * Finalise the builder and return a matching function.
   * The returned function throws MatchError when no case matches and no
   * otherwise handler was registered.
   */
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
      return createBuilder([...cases], handler)
    },
    build(): (value: T) => R {
      // Snapshot cases + default at build time — immutable
      const frozenCases = [...cases]
      const frozenDefault = defaultHandler
      return (value: T): R => {
        for (const { pattern, handler } of frozenCases) {
          if (matches(pattern, value)) {
            return handler(value)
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
 * matcher<T, R>() → MatcherBuilder<T, R>
 *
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
