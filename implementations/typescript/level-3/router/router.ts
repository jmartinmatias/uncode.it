/**
 * router — Level 3 Primitive
 *
 * Routes inputs to handlers based on patterns (exact string, path params,
 * regex, predicate). Immutable builder pattern.
 *
 * Composes from:
 *   - Level-2 result (Result type)
 */

import { type Result, ok, err } from '../../level-2/result/index'

// ─── Types ────────────────────────────────────────────────────────────────────

/** Extracted route parameters. */
export type Params = Record<string, string>

/** A route handler function. */
export type Handler<I = unknown, O = unknown> = (
  input: I,
  params: Params,
) => O | Promise<O>

/** A compiled route entry. */
interface RouteEntry<I, O> {
  readonly match: (input: I) => Params | null
  readonly handler: Handler<I, O>
}

/** Error returned when no route matches. */
export type NoMatch = { readonly reason: 'NO_MATCH'; readonly input: unknown }

/** The built router handle. */
export interface Router<I = unknown, O = unknown> {
  /** Find the first matching route. Returns Ok({ handler, params }) or Err. */
  match(input: I): Result<{ handler: Handler<I, O>; params: Params }, NoMatch>
  /** Run match then call the handler. Returns Ok(output) or Err. */
  handle(input: I): Promise<Result<O, Error>>
}

// ─── Path-param helpers ──────────────────────────────────────────────────────

/** Convert "/users/:id/posts/:postId" to a regex with named groups. */
function pathToRegex(template: string): RegExp {
  const escaped = template.replace(/[.+?^${}()|[\]\\]/g, '\\$&')
  const withParams = escaped.replace(/:([a-zA-Z][a-zA-Z0-9]*)/g, '(?<$1>[^/]+)')
  return new RegExp(`^${withParams}$`)
}

const HAS_PARAM = /:([a-zA-Z])/

function extractPathParams(template: string, input: string): Params | null {
  const m = pathToRegex(template).exec(input)
  if (!m) return null
  return (m.groups ?? {}) as Params
}

// ─── Route compilation ────────────────────────────────────────────────────────

function compileRoute<I, O>(
  pattern: string | RegExp | ((input: I) => boolean),
  handler: Handler<I, O>,
): RouteEntry<I, O> {
  if (typeof pattern === 'string') {
    if (HAS_PARAM.test(pattern)) {
      return {
        match: (input: I) => typeof input === 'string' ? extractPathParams(pattern, input) : null,
        handler,
      }
    }
    return {
      match: (input: I) => (input === pattern ? {} : null),
      handler,
    }
  }

  if (pattern instanceof RegExp) {
    // Ensure no stale lastIndex for stateful regexes
    return {
      match(input: I): Params | null {
        if (typeof input !== 'string') return null
        pattern.lastIndex = 0
        const m = pattern.exec(input)
        if (!m) return null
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

  return {
    match(input: I): Params | null {
      try { return pattern(input) ? {} : null } catch { return null }
    },
    handler,
  }
}

// ─── Builder ──────────────────────────────────────────────────────────────────

/** Immutable router builder. */
export interface RouterBuilder<I = unknown, O = unknown> {
  /** Add a route. Returns a NEW (immutable) builder. */
  route(
    pattern: string | RegExp | ((input: I) => boolean),
    handler: Handler<I, O>,
  ): RouterBuilder<I, O>
  /** Set a fallback handler. Returns a NEW (immutable) builder. */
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
      return createBuilder([...routes, compileRoute(pattern, handler)], fallbackHandler)
    },

    fallback(handler: Handler<I, O>): RouterBuilder<I, O> {
      return createBuilder(routes, handler)
    },

    build(): Router<I, O> {
      const frozenRoutes = [...routes]
      const frozenFallback = fallbackHandler

      return {
        match(input: I): Result<{ handler: Handler<I, O>; params: Params }, NoMatch> {
          for (const entry of frozenRoutes) {
            const params = entry.match(input)
            if (params !== null) return ok({ handler: entry.handler, params })
          }
          if (frozenFallback) return ok({ handler: frozenFallback, params: {} })
          return err({ reason: 'NO_MATCH', input } as NoMatch)
        },

        async handle(input: I): Promise<Result<O, Error>> {
          const matchResult = this.match(input)
          if (matchResult.kind === 'err') {
            return err(new Error(`No route matched`))
          }
          const { handler, params } = matchResult.value
          try {
            return ok(await handler(input, params))
          } catch (e) {
            return err(e instanceof Error ? e : new Error(String(e)))
          }
        },
      }
    },
  }
}

/**
 * Start building a router.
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
