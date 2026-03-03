/**
 * middleware — Level 3 Primitive
 * Composable request/response interceptor chain. "Onion" pattern.
 *
 * Each middleware wraps the next: m1 is outermost, last is innermost.
 * Calling next() delegates to the next middleware in the chain.
 * Not calling next() short-circuits remaining middleware.
 *
 * Composes from:
 *   - Level-2 transformer (optional — pipeline utilities)
 *   - Inline Result<T,E> type
 */

// ─── Result type ──────────────────────────────────────────────────────────────

export type Ok<T> = { readonly ok: true; readonly value: T }
export type Err<E> = { readonly ok: false; readonly error: E }
export type Result<T, E = Error> = Ok<T> | Err<E>

export function okResult<T>(value: T): Ok<T> {
  return { ok: true, value }
}
export function errResult<E>(error: E): Err<E> {
  return { ok: false, error }
}

// ─── Types ────────────────────────────────────────────────────────────────────

export type NextFn<I, O> = (input?: I) => Promise<O>
export type MiddlewareFn<I, O> = (input: I, next: NextFn<I, O>) => Promise<O>

export interface Middleware<I = unknown, O = unknown> {
  /** Append a handler, returning a NEW middleware chain (immutable). */
  use(fn: MiddlewareFn<I, O>): Middleware<I, O>
  /** Compose this chain with additional middlewares (this is outermost). */
  compose(...others: Array<Middleware<I, O>>): Middleware<I, O>
  /** Run the chain with input, capturing any thrown error as Err. */
  run(input: I): Promise<Result<O>>
}

// ─── Implementation ───────────────────────────────────────────────────────────

function createMiddleware<I, O>(handlers: ReadonlyArray<MiddlewareFn<I, O>>): Middleware<I, O> {
  return {
    use(fn: MiddlewareFn<I, O>): Middleware<I, O> {
      // Immutable: return a new chain with fn appended
      return createMiddleware<I, O>([...handlers, fn])
    },

    compose(...others: Array<Middleware<I, O>>): Middleware<I, O> {
      // Collect all handlers from other middlewares and append to this chain
      const allHandlers = [...handlers]
      for (const other of others) {
        // Access the internal handlers via the symbol
        const otherHandlers = (other as MiddlewareInternal<I, O>)._handlers
        allHandlers.push(...otherHandlers)
      }
      return createMiddleware<I, O>(allHandlers)
    },

    async run(input: I): Promise<Result<O>> {
      try {
        const result = await dispatch(handlers, input, 0)
        return okResult(result)
      } catch (e) {
        return errResult(e instanceof Error ? e : new Error(String(e)))
      }
    },

    // Internal: expose handlers for compose()
    _handlers: handlers,
  } as MiddlewareInternal<I, O>
}

// Internal interface to expose handlers for compose
interface MiddlewareInternal<I, O> extends Middleware<I, O> {
  _handlers: ReadonlyArray<MiddlewareFn<I, O>>
}

/**
 * Dispatch through the handler chain starting at `index`.
 * The `next` function passed to each handler calls `dispatch(index + 1, ...)`.
 */
async function dispatch<I, O>(
  handlers: ReadonlyArray<MiddlewareFn<I, O>>,
  input: I,
  index: number,
): Promise<O> {
  if (index >= handlers.length) {
    // No more handlers — return input cast as O (terminal case)
    return input as unknown as O
  }

  const handler = handlers[index]

  const next: NextFn<I, O> = async (nextInput?: I): Promise<O> => {
    return dispatch(handlers, nextInput !== undefined ? nextInput : input, index + 1)
  }

  return handler(input, next)
}

// ─── Factory ──────────────────────────────────────────────────────────────────

/**
 * middleware(fn) → Middleware
 *
 * Create a single-handler middleware.
 *
 * @example
 * const logger = middleware(async (input, next) => {
 *   console.log('before', input)
 *   const out = await next()
 *   console.log('after', out)
 *   return out
 * })
 *
 * const result = await logger.run('hello')
 * // result: { ok: true, value: 'hello' }
 */
export function middleware<I = unknown, O = unknown>(fn: MiddlewareFn<I, O>): Middleware<I, O> {
  return createMiddleware<I, O>([fn])
}

/**
 * composeMiddleware(m1, m2, ...) → Middleware
 *
 * Compose multiple middlewares: m1 is outermost, last is innermost.
 */
export function composeMiddleware<I, O>(...middlewares: Array<Middleware<I, O>>): Middleware<I, O> {
  const allHandlers: MiddlewareFn<I, O>[] = []
  for (const m of middlewares) {
    allHandlers.push(...(m as MiddlewareInternal<I, O>)._handlers)
  }
  return createMiddleware<I, O>(allHandlers)
}

export default { middleware, composeMiddleware, okResult, errResult }
