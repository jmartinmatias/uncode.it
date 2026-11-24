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

// ─── Shapes: a pattern for a value made of parts ──────────────────────────────

/**
 * One part of a shape: a test, a nested shape (a plain object or an array), or a plain value.
 */
export type Part = unknown

const fitsPart = (part: Part, value: unknown): boolean => {
  if (typeof part === 'function') return Boolean((part as (v: unknown) => unknown)(value))
  if (Array.isArray(part)) {
    // A list shape: a list of the same length whose items fit one by one.
    if (!Array.isArray(value) || value.length !== part.length) return false
    for (let i = 0; i < part.length; i++) if (!fitsPart(part[i], value[i])) return false
    return true
  }
  if (part !== null && typeof part === 'object' && Object.getPrototypeOf(part) === Object.prototype) {
    // A record shape: every named field must fit. Fields it does not name are not looked at.
    if (value === null || typeof value !== 'object') return false
    for (const key of Object.keys(part)) {
      if (!fitsPart((part as Record<string, unknown>)[key], (value as Record<string, unknown>)[key])) return false
    }
    return true
  }
  return Object.is(part, value)
}

/**
 * A pattern that takes a value apart: it fits when every named part fits.
 *
 * @example
 * matcher<unknown, string>()
 *   .when(shape({ kind: 'circle', r: (r: unknown) => typeof r === 'number' }), () => 'a circle')
 *   .when(shape(['pair', (x: unknown) => typeof x === 'string']), () => 'a labelled pair')
 *   .otherwise(() => 'something else')
 *   .build()
 *
 * A record shape `{ a: ..., b: ... }` fits any object whose `a` and `b` fit; other fields are
 * ignored. A list shape `[p, q]` fits a list of exactly two items that fit `p` and `q`. A part
 * can be a test, a plain value (compared like a value pattern), or another shape. The handler
 * gets the whole value; a shape checks the parts, it does not hand them out one by one.
 */
export function shape<T = unknown>(parts: Part): (value: T) => boolean {
  return (value: T) => fitsPart(parts, value)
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

export default { matcher, shape, MatchError }
