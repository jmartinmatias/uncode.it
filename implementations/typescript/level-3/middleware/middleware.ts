/**
 * middleware — Level 3 Primitive
 * Composable request/response interceptor chain ("onion" pattern).
 *
 * Each middleware wraps the next: m1 is outermost, last is innermost.
 * Calling next() delegates to the next middleware in the chain.
 * Not calling next() short-circuits remaining middleware.
 *
 * Composes from:
 *   - Level-2 result (Result type)
 */

import { type Result, type Ok, type Err, ok, err, isOk } from '../../level-2/result/index'

export type { Result, Ok, Err }
export { ok as okResult, err as errResult }

// ─── Types ────────────────────────────────────────────────────────────────────

/** The `next` function passed to each middleware handler. */
export type NextFn<I, O> = (input?: I) => Promise<O>

/** A middleware handler function. */
export type MiddlewareFn<I, O> = (input: I, next: NextFn<I, O>) => Promise<O>

/** A composable middleware chain. */
export interface Middleware<I = unknown, O = unknown> {
  /** Append a handler, returning a NEW middleware chain (immutable). */
  use(fn: MiddlewareFn<I, O>): Middleware<I, O>
  /** Compose this chain with additional middlewares (this is outermost). */
  compose(...others: Array<Middleware<I, O>>): Middleware<I, O>
  /** Run the chain with input, capturing any thrown error as Err. */
  run(input: I): Promise<Result<O, Error>>
}

// ─── Internal ────────────────────────────────────────────────────────────────

/** Symbol-keyed property to expose handlers for compose without polluting the public API. */
const HANDLERS = Symbol('middleware.handlers')

interface MiddlewareInternal<I, O> extends Middleware<I, O> {
  [HANDLERS]: ReadonlyArray<MiddlewareFn<I, O>>
}

/**
 * Dispatch through the handler chain starting at `index`.
 * Each handler's `next` calls dispatch(index + 1, ...).
 */
const dispatch = async <I, O>(
  handlers: ReadonlyArray<MiddlewareFn<I, O>>,
  input: I,
  index: number,
): Promise<O> => {
  if (index >= handlers.length) {
    return input as unknown as O
  }
  const next: NextFn<I, O> = (nextInput?: I) =>
    dispatch(handlers, nextInput !== undefined ? nextInput : input, index + 1)
  return handlers[index](input, next)
}

function createMiddleware<I, O>(handlers: ReadonlyArray<MiddlewareFn<I, O>>): Middleware<I, O> {
  const mw: MiddlewareInternal<I, O> = {
    use(fn: MiddlewareFn<I, O>): Middleware<I, O> {
      return createMiddleware<I, O>([...handlers, fn])
    },

    compose(...others: Array<Middleware<I, O>>): Middleware<I, O> {
      const allHandlers: MiddlewareFn<I, O>[] = [...handlers]
      for (const other of others) {
        allHandlers.push(...(other as MiddlewareInternal<I, O>)[HANDLERS])
      }
      return createMiddleware<I, O>(allHandlers)
    },

    async run(input: I): Promise<Result<O, Error>> {
      try {
        return ok(await dispatch(handlers, input, 0))
      } catch (e) {
        return err(e instanceof Error ? e : new Error(String(e)))
      }
    },

    [HANDLERS]: handlers,
  }
  return mw
}

// ─── Factory ──────────────────────────────────────────────────────────────────

/**
 * Create a single-handler middleware.
 *
 * @example
 * const logger = middleware(async (input, next) => {
 *   console.log('before', input)
 *   const out = await next()
 *   console.log('after', out)
 *   return out
 * })
 */
export function middleware<I = unknown, O = unknown>(fn: MiddlewareFn<I, O>): Middleware<I, O> {
  return createMiddleware<I, O>([fn])
}

/**
 * Compose multiple middlewares: m1 is outermost, last is innermost.
 *
 * @example
 * const chain = composeMiddleware(auth, logger, handler)
 * const result = await chain.run(request)
 */
export function composeMiddleware<I, O>(...middlewares: Array<Middleware<I, O>>): Middleware<I, O> {
  const allHandlers: MiddlewareFn<I, O>[] = []
  for (const m of middlewares) {
    allHandlers.push(...(m as MiddlewareInternal<I, O>)[HANDLERS])
  }
  return createMiddleware<I, O>(allHandlers)
}

export default { middleware, composeMiddleware, okResult: ok, errResult: err }
