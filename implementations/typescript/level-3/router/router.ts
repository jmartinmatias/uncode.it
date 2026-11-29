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

/** A route or a mounted router: what it answers for an input, or null. */
type Entry<I, O> = (input: I) => { handler: Handler<I, O>; params: Params } | null

/** Checks a parameter must pass, by name: `{ id: (v) => /^\d+$/.test(v) }`. */
export type ParamChecks = Record<string, (value: string) => boolean>

function routeEntry<I, O>(route: RouteEntry<I, O>, checks: ParamChecks = {}): Entry<I, O> {
  return (input) => {
    const params = route.match(input)
    if (params === null) return null
    // A parameter that fails its check, or whose check throws, means the route does not fit;
    // the next one is tried.
    for (const [name, check] of Object.entries(checks)) {
      try { if (!(name in params) || check(params[name]) !== true) return null } catch { return null }
    }
    return { handler: route.handler, params }
  }
}

/** A router mounted at a prefix (added 29 Nov 2026; the spec lists it). */
function mountEntry<I, O>(prefix: string, sub: Router<I, O>): Entry<I, O> {
  const p = prefix.replace(/\/+$/, '')
  return (input) => {
    if (typeof input !== 'string' || (input !== p && !input.startsWith(p + '/'))) return null
    const r = sub.match((input.slice(p.length) || '/') as unknown as I)
    return r.kind === 'ok' ? r.value : null
  }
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
  // Until 29 Nov 2026 `*` was not escaped, and a name stopped at `_` (`:user_id` was the
  // parameter `user` then the text `_id`); names are now as in Python.
  const escaped = template.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const withParams = escaped.replace(/:([a-zA-Z_][a-zA-Z0-9_]*)/g, '(?<$1>[^/]+)')
  return new RegExp(`^${withParams}$`)
}

const HAS_PARAM = /:[a-zA-Z_]/

/** Which capturing groups of a regex are named, by position from 0. */
function namedGroups(source: string): Set<number> {
  const named = new Set<number>()
  let n = 0; let inClass = false
  for (let i = 0; i < source.length; i++) {
    const c = source[i]
    if (c === '\\') { i++; continue }
    if (inClass) { if (c === ']') inClass = false; continue }
    if (c === '[') { inClass = true; continue }
    if (c !== '(') continue
    if (source[i + 1] !== '?') { n++; continue }
    if (source[i + 2] === '<' && source[i + 3] !== '=' && source[i + 3] !== '!') { named.add(n); n++ }
  }
  return named
}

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
    const named = namedGroups(pattern.source)
    // Ensure no stale lastIndex for stateful regexes
    return {
      match(input: I): Params | null {
        if (typeof input !== 'string') return null
        pattern.lastIndex = 0
        const m = pattern.exec(input)
        if (!m) return null
        // Named groups by name, the others as _<position> (until 29 Nov 2026 a named group was
        // given twice, also as _<position>; Go gave only the named ones).
        const params: Params = {}
        for (const [k, v] of Object.entries(m.groups ?? {})) if (v !== undefined) params[k] = v
        m.slice(1).forEach((g, i) => {
          if (g !== undefined && !named.has(i)) params[`_${i}`] = g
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
    params?: ParamChecks,
  ): RouterBuilder<I, O>
  /** Mount a router at a prefix: an input under the prefix is given to it with the prefix taken
   * off (the prefix itself as '/'). What it answers, its fallback included, is the answer; when it
   * answers nothing the routes after it are tried. Returns a NEW builder. */
  mount(prefix: string, sub: Router<I, O> | RouterBuilder<I, O>): RouterBuilder<I, O>
  /** Set a fallback handler. Returns a NEW (immutable) builder. */
  fallback(handler: Handler<I, O>): RouterBuilder<I, O>
  /** Finalise and return a Router. */
  build(): Router<I, O>
}

function createBuilder<I, O>(
  routes: ReadonlyArray<Entry<I, O>>,
  fallbackHandler: Handler<I, O> | undefined,
): RouterBuilder<I, O> {
  return {
    route(
      pattern: string | RegExp | ((input: I) => boolean),
      handler: Handler<I, O>,
      params?: ParamChecks,
    ): RouterBuilder<I, O> {
      return createBuilder([...routes, routeEntry(compileRoute(pattern, handler), params)], fallbackHandler)
    },

    mount(prefix: string, sub: Router<I, O> | RouterBuilder<I, O>): RouterBuilder<I, O> {
      const built = 'build' in sub ? sub.build() : sub
      return createBuilder([...routes, mountEntry(prefix, built)], fallbackHandler)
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
            const found = entry(input)
            if (found !== null) return ok(found)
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
