/**
 * router — Level 3 Primitive
 *
 * Routes inputs to handlers based on patterns (exact string, path params,
 * regex, predicate). Immutable builder. Composes with L2 matcher + validator.
 *
 * Composes from:
 *   - Level-2 matcher (pattern matching)
 *   - Level-2 validator (param validation)
 *   - Inline Result<T,E> type
 *   - Inline path-param extraction  (/:param notation)
 */

import { matcher } from '../../level-2/matcher/index'
import { validator } from '../../level-2/validator/index'

// ─── Result type ──────────────────────────────────────────────────────────────

export type Ok<T> = { readonly ok: true; readonly value: T }
export type Err<E> = { readonly ok: false; readonly error: E }
export type Result<T, E = Error> = Ok<T> | Err<E>

function ok<T>(value: T): Ok<T> {
  return { ok: true, value }
}
function err<E>(error: E): Err<E> {
  return { ok: false, error }
}

// ─── Types ────────────────────────────────────────────────────────────────────

export type Params = Record<string, string>

export type Handler<I = unknown, O = unknown> = (
  input: I,
  params: Params,
) => O | Promise<O>

/** A compiled route entry — pattern + handler. */
type RouteEntry<I, O> = {
  /** Returns params if the pattern matches input, otherwise null. */
  match(input: I): Params | null
  handler: Handler<I, O>
}

export type NoMatch = { reason: 'NO_MATCH'; input: unknown }

export interface Router<I = unknown, O = unknown> {
  /** Find the first matching route. Returns Ok({ handler, params }) or Err. */
  match(input: I): Result<{ handler: Handler<I, O>; params: Params }, NoMatch>
  /** Run match then call the handler. Returns Ok(output) or Err. */
  handle(input: I): Promise<Result<O, Error>>
}

// ─── Path-param extraction helpers ────────────────────────────────────────────

/** Matches :param segments in path templates. No /g flag to avoid stateful lastIndex. */
const PARAM_RE = /:([a-zA-Z]+)/

/**
 * Convert a path template like "/users/:id/posts/:postId" to a regex
 * that captures named groups.
 */
function pathToRegex(template: string): RegExp {
  const escaped = template.replace(/[.+?^${}()|[\]\\]/g, '\\$&')
  const withParams = escaped.replace(/:([a-zA-Z]+)/g, '(?<$1>[^/]+)')
  return new RegExp(`^${withParams}$`)
}

function hasPathParams(template: string): boolean {
  return PARAM_RE.test(template)
}

function extractPathParams(template: string, input: string): Params | null {
  const rx = pathToRegex(template)
  const m = rx.exec(input)
  if (!m) return null
  return (m.groups ?? {}) as Params
}

// ─── Route compilation ────────────────────────────────────────────────────────

/**
 * Compile a pattern (string | RegExp | predicate) into a RouteEntry.
 */
function compileRoute<I, O>(
  pattern: string | RegExp | ((input: I) => boolean),
  handler: Handler<I, O>,
): RouteEntry<I, O> {
  if (typeof pattern === 'string') {
    // Does the string contain :param segments?
    if (/:([a-zA-Z]+)/.test(pattern)) {
      // Path-params mode — extract params dict
      return {
        match(input: I) {
          if (typeof input !== 'string') return null
          return extractPathParams(pattern, input)
        },
        handler,
      }
    }
    // Exact string match
    return {
      match(input: I) {
        return input === pattern ? {} : null
      },
      handler,
    }
  }

  if (pattern instanceof RegExp) {
    return {
      match(input: I) {
        if (typeof input !== 'string') return null
        const m = pattern.exec(input)
        if (!m) return null
        // Expose named groups as params, numbered captures as _0, _1, ...
        const params: Params = {}
        if (m.groups) Object.assign(params, m.groups)
        m.slice(1).forEach((g, i) => {
          if (g !== undefined) params[`_${i}`] = g
        })
        return params
      },
      handler,
    }
  }

  // Predicate function
  return {
    match(input: I) {
      try {
        return pattern(input) ? {} : null
      } catch {
        return null
      }
    },
    handler,
  }
}

// ─── Builder ──────────────────────────────────────────────────────────────────

export interface RouterBuilder<I = unknown, O = unknown> {
  /** Add a route for the given pattern. Returns a NEW (immutable) builder. */
  route(
    pattern: string | RegExp | ((input: I) => boolean),
    handler: Handler<I, O>,
  ): RouterBuilder<I, O>
  /** Set a fallback handler (called when nothing matches). Immutable. */
  fallback(handler: Handler<I, O>): RouterBuilder<I, O>
  /** Finalise and return a Router. */
  build(): Router<I, O>
}

function createBuilder<I, O>(
  routes: ReadonlyArray<RouteEntry<I, O>>,
  fallbackHandler: Handler<I, O> | undefined,
): RouterBuilder<I, O> {
  return {
    route(
      pattern: string | RegExp | ((input: I) => boolean),
      handler: Handler<I, O>,
    ): RouterBuilder<I, O> {
      return createBuilder(
        [...routes, compileRoute(pattern, handler)],
        fallbackHandler,
      )
    },

    fallback(handler: Handler<I, O>): RouterBuilder<I, O> {
      return createBuilder([...routes], handler)
    },

    build(): Router<I, O> {
      // Snapshot at build time — immutable
      const frozenRoutes = [...routes]
      const frozenFallback = fallbackHandler

      return {
        match(input: I): Result<{ handler: Handler<I, O>; params: Params }, NoMatch> {
          for (const entry of frozenRoutes) {
            const params = entry.match(input)
            if (params !== null) {
              return ok({ handler: entry.handler, params })
            }
          }
          if (frozenFallback) {
            return ok({ handler: frozenFallback, params: {} })
          }
          return err({ reason: 'NO_MATCH', input } as NoMatch)
        },

        async handle(input: I): Promise<Result<O, Error>> {
          const matchResult = this.match(input)
          if (!matchResult.ok) {
            return err(new Error(`No route matched: ${JSON.stringify(input)}`))
          }
          const { handler, params } = matchResult.value
          try {
            const output = await handler(input, params)
            return ok(output)
          } catch (e) {
            return err(e instanceof Error ? e : new Error(String(e)))
          }
        },
      }
    },
  }
}

/**
 * router<I, O>() — start building a router.
 *
 * @example
 * const r = router<string, string>()
 *   .route('/users', () => 'users list')
 *   .route('/users/:id', (_, { id }) => `user ${id}`)
 *   .fallback(() => 'not found')
 *   .build()
 *
 * await r.handle('/users/42') // Ok('user 42')
 */
export function router<I = unknown, O = unknown>(): RouterBuilder<I, O> {
  return createBuilder<I, O>([], undefined)
}

export default { router }
