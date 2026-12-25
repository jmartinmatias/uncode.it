/**
 * api-client — Level 3 Primitive
 *
 * A composable, resilient HTTP client with retry, circuit breaker,
 * middleware, and authentication. Never throws -- all errors captured
 * as `Result<T, ApiError>`.
 *
 * Composes from:
 *   - Level-1 retry (retry logic with backoff)
 *   - Level-1 timeout (request timeout)
 *   - Level-2 result (Result type)
 *   - Level-2 circuit-breaker (fault tolerance)
 */

import { retry } from '../../level-1/retry/index'
import { timeout, TimeoutError } from '../../level-1/timeout/index'
import { type Result, ok, err } from '../../level-2/result/index'
import { carefulFetch } from '../../level-2/fetcher/index'
import {
  circuitBreaker as createCircuitBreaker,
  type CircuitBreakerHandle,
  CircuitBreakerOpenError,
} from '../../level-2/circuit-breaker/index'

export { ok, err }
export type { Result }

// ─── URL validation ──────────────────────────────────────────────────────────

const ALLOWED_PROTOCOLS: ReadonlySet<string> = new Set(['http:', 'https:'])

function validateUrl(url: string): void {
  try {
    const parsed = new URL(url)
    if (!ALLOWED_PROTOCOLS.has(parsed.protocol)) {
      throw new Error(`Disallowed protocol '${parsed.protocol}' — only http: and https: are permitted`)
    }
  } catch (e) {
    if (e instanceof Error && e.message.startsWith('Disallowed protocol')) throw e
    if (/^[a-z][a-z0-9+.-]*:/i.test(url) && !url.startsWith('http:') && !url.startsWith('https:')) {
      throw new Error(`Disallowed or invalid URL: ${url}`)
    }
  }
}

// ─── ApiError ─────────────────────────────────────────────────────────────────

/** Discriminated error codes for API failures. */
export type ApiErrorCode =
  | 'NETWORK_ERROR'
  | 'TIMEOUT'
  | 'HTTP_ERROR'
  | 'PARSE_ERROR'
  | 'CIRCUIT_OPEN'
  | 'UNKNOWN'

/** Structured API error. */
export interface ApiError {
  readonly code: ApiErrorCode
  readonly message: string
  readonly status?: number
  readonly body?: unknown
}

// ─── Auth ─────────────────────────────────────────────────────────────────────

/** Supported authentication strategies. */
export type Auth =
  | { readonly type: 'bearer'; readonly token: string }
  | { readonly type: 'basic'; readonly username: string; readonly password: string }
  | { readonly type: 'api-key'; readonly header: string; readonly key: string }

// ─── Circuit Breaker options ─────────────────────────────────────────────────

/** Configuration for the built-in circuit breaker. */
export interface CircuitBreakerOptions {
  readonly failureThreshold: number
  readonly resetTimeMs: number
}

// ─── Middleware ────────────────────────────────────────────────────────────────

/** Context object passed through request middleware. */
export interface RequestContext {
  url: string
  method: string
  headers: Record<string, string>
  body?: unknown
}

/** Context object passed through response middleware. */
export interface ResponseContext {
  status: number
  headers: Record<string, string>
  body: unknown
}

/** A request interceptor. */
export type RequestMiddleware = (ctx: RequestContext) => RequestContext | Promise<RequestContext>
/** A response interceptor. */
export type ResponseMiddleware = (ctx: ResponseContext) => ResponseContext | Promise<ResponseContext>

/** Middleware with optional request and response interceptors. */
export interface Middleware {
  readonly request?: RequestMiddleware
  readonly response?: ResponseMiddleware
}

// ─── Options ──────────────────────────────────────────────────────────────────

/** Configuration for an API client instance. */
export interface ApiClientOptions {
  readonly baseUrl?: string
  readonly headers?: Readonly<Record<string, string>>
  readonly auth?: Auth
  readonly timeoutMs?: number
  readonly retryOptions?: {
    readonly maxAttempts?: number
    readonly delayMs?: number
  }
  readonly circuitBreaker?: CircuitBreakerOptions
  /** Custom fetch implementation (for testing / non-browser environments). */
  readonly fetch?: (url: string, init?: RequestInit) => Promise<Response>
}

// ─── Internal helpers ─────────────────────────────────────────────────────────

function joinUrl(base: string | undefined, path: string): string {
  if (!base) return path
  // Every trailing and leading slash, as in Python and Go (until 29 Nov 2026 only one of each).
  return `${base.replace(/\/+$/, '')}/${path.replace(/^\/+/, '')}`
}

/** Every character but letters, digits and -._~ escaped, as Python and Go do (until 29 Nov 2026
 * `!'()*` were left as they were). */
const encodeQuery = (s: string): string =>
  encodeURIComponent(s).replace(/[!'()*]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`)

function buildUrl(url: string, params?: Record<string, unknown>): string {
  if (!params) return url
  const parts: string[] = []
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) {
      parts.push(`${encodeQuery(key)}=${encodeQuery(String(value))}`)
    }
  }
  return parts.length > 0 ? `${url}?${parts.join('&')}` : url
}

function applyAuth(headers: Record<string, string>, auth?: Auth): Record<string, string> {
  if (!auth) return headers
  const result = { ...headers }
  switch (auth.type) {
    case 'bearer':
      result['Authorization'] = `Bearer ${auth.token}`
      break
    case 'basic':
      result['Authorization'] = `Basic ${btoa(`${auth.username}:${auth.password}`)}`
      break
    case 'api-key':
      result[auth.header] = auth.key
      break
  }
  return result
}

const isTransientError = (status: number): boolean => status >= 500

// ─── Client interface ─────────────────────────────────────────────────────────

/** Per-request options. */
export interface RequestOptions {
  readonly params?: Record<string, unknown>
  readonly headers?: Record<string, string>
  readonly body?: unknown
}

/** The API client handle. */
export interface Client {
  /** GET request. */
  get<T>(path: string, params?: Record<string, unknown>): Promise<Result<T, ApiError>>
  /** POST request. */
  post<T>(path: string, body?: unknown): Promise<Result<T, ApiError>>
  /** PUT request. */
  put<T>(path: string, body?: unknown): Promise<Result<T, ApiError>>
  /** DELETE request. */
  delete<T>(path: string): Promise<Result<T, ApiError>>
  /** Generic request. */
  request<T>(method: string, path: string, options?: RequestOptions): Promise<Result<T, ApiError>>
  /** Returns a NEW client with the middleware added (immutable). */
  use(middleware: Middleware): Client
  /** Returns a NEW client with merged options (immutable). */
  clone(overrides?: ApiClientOptions): Client
}

// ─── Factory ──────────────────────────────────────────────────────────────────

const isTransientResult = (r: Result<unknown, ApiError>): boolean =>
  r.kind === 'err' && (r.error.code === 'NETWORK_ERROR' || r.error.code === 'TIMEOUT' ||
    (r.error.code === 'HTTP_ERROR' && r.error.status !== undefined && isTransientError(r.error.status)))

class TransientResult extends Error {
  constructor(public readonly result: Result<unknown, ApiError>) {
    super('transient')
    this.name = 'TransientResult'
  }
}

/** An answer read to its end: the time limit covers the body too. */
interface Answer {
  readonly response: Response
  readonly body: unknown
  readonly unreadable: boolean
}

async function readWhole(response: Response): Promise<Answer> {
  const contentType = response.headers.get('content-type') ?? ''
  try {
    if (contentType.includes('application/json')) return { response, body: await response.json(), unreadable: false }
    const text = await response.text()
    let body: unknown = text
    try { body = JSON.parse(text) } catch { /* not JSON: the text itself */ }
    return { response, body, unreadable: false }
  } catch {
    return { response, body: undefined, unreadable: true }
  }
}

class TransientHttpError extends Error {
  constructor(public readonly answer: Answer) {
    super(`Transient HTTP ${answer.response.status}`)
    this.name = 'TransientHttpError'
  }
}

/**
 * Create a composable, resilient HTTP client.
 *
 * @example
 * const client = apiClient('https://api.example.com', {
 *   auth: { type: 'bearer', token: 'xxx' },
 *   timeoutMs: 5000,
 *   retryOptions: { maxAttempts: 3 },
 * })
 * const result = await client.get<User>('/users/1')
 */
export function apiClient(
  baseUrl?: string,
  options: ApiClientOptions = {},
  existingMiddlewares: readonly Middleware[] = [],
): Client {
  const opts: ApiClientOptions = { ...options, baseUrl: baseUrl ?? options.baseUrl }
  const middlewares = [...existingMiddlewares]
  // A redirect to another place does not take the API key along (25 Dec 2026).
  const fetchImpl = (url: string, init?: RequestInit): Promise<Response> =>
    carefulFetch(opts.fetch ?? globalThis.fetch, url, init as RequestInit & { headers: Record<string, string> })

  // One request within the time limit, its body read. Until 25 Dec 2026 the limit ended when the
  // headers came: a service that then sent its body slowly, or stopped, held the call for as long as it
  // liked. On a timeout the request itself is ended too.
  const send = async (url: string, init?: RequestInit): Promise<Answer> => {
    if (!opts.timeoutMs) return readWhole(await fetchImpl(url, init))
    const stop = new AbortController()
    try {
      return await timeout(async () => readWhole(await fetchImpl(url, { ...init, signal: stop.signal })), opts.timeoutMs)
    } catch (e) {
      stop.abort()
      throw e
    }
  }

  type FetchFn = (url: string, init: RequestInit) => Promise<Answer>
  const cbHandle: CircuitBreakerHandle<FetchFn> | null = opts.circuitBreaker
    ? createCircuitBreaker<FetchFn>(
        async (url: string, init?: RequestInit): Promise<Answer> => {
          // The time limit is inside the breaker, so a timeout counts as a failure (until
          // 29 Nov 2026 it was outside, and the breaker never saw it).
          const answer = await send(url, init)
          if (answer.response.status >= 500) throw new TransientHttpError(answer)
          return answer
        },
        {
          failureThreshold: opts.circuitBreaker.failureThreshold,
          successThreshold: 1,
          timeout: opts.circuitBreaker.resetTimeMs,
        },
      )
    : null

  const executeRequest = async <T>(
    method: string,
    path: string,
    reqOptions: RequestOptions = {},
  ): Promise<Result<T, ApiError>> => {
    const rawUrl = joinUrl(opts.baseUrl, path)
    const url = buildUrl(rawUrl, reqOptions.params)

    try {
      validateUrl(url)
    } catch (e) {
      return err<ApiError>({
        code: 'NETWORK_ERROR',
        message: e instanceof Error ? e.message : 'Invalid URL',
      })
    }

    let headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...opts.headers,
      ...reqOptions.headers,
    }
    headers = applyAuth(headers, opts.auth)

    let reqCtx: RequestContext = {
      url,
      method: method.toUpperCase(),
      headers,
      body: reqOptions.body,
    }

    for (const mw of middlewares) {
      if (mw.request) reqCtx = await mw.request(reqCtx)
    }

    const doSingleFetch = async (): Promise<Result<T, ApiError>> => {
      let answer: Answer

      try {
        const fetchBody = reqCtx.body !== undefined ? JSON.stringify(reqCtx.body) : undefined
        const fetchInit: RequestInit = {
          method: reqCtx.method,
          headers: reqCtx.headers,
          body: fetchBody,
        }

        answer = await (cbHandle ? cbHandle.call(reqCtx.url, fetchInit) : send(reqCtx.url, fetchInit))
      } catch (e) {
        if (e instanceof TransientHttpError) {
          answer = e.answer
        } else if (e instanceof CircuitBreakerOpenError) {
          return err<ApiError>({ code: 'CIRCUIT_OPEN', message: 'Circuit breaker is open — service unavailable' })
        } else if (e instanceof TimeoutError) {
          return err<ApiError>({ code: 'TIMEOUT', message: `Request timed out after ${opts.timeoutMs}ms` })
        } else {
          return err<ApiError>({ code: 'NETWORK_ERROR', message: e instanceof Error ? e.message : 'Network error' })
        }
      }

      const { response: fetchResponse, body } = answer
      if (answer.unreadable) {
        return err<ApiError>({ code: 'PARSE_ERROR', message: 'Failed to parse response body' })
      }

      const responseHeaders: Record<string, string> = {}
      fetchResponse.headers.forEach((value, key) => { responseHeaders[key] = value })

      let resCtx: ResponseContext = { status: fetchResponse.status, headers: responseHeaders, body }

      for (const mw of middlewares) {
        if (mw.response) resCtx = await mw.response(resCtx)
      }

      if (!fetchResponse.ok) {
        return err<ApiError>({ code: 'HTTP_ERROR', message: `HTTP ${resCtx.status}`, status: resCtx.status, body: resCtx.body })
      }

      return ok<T>(resCtx.body as T)
    }

    const maxAttempts = opts.retryOptions?.maxAttempts ?? 1
    const delayMs = opts.retryOptions?.delayMs ?? 100

    // A 5xx, a network error or a timeout is tried again; when the tries run out the last
    // answer is the result. Until 29 Nov 2026 a timeout was not tried again, and the result after
    // the last try was a NETWORK_ERROR without the status and body of the 5xx that caused it.
    if (maxAttempts > 1) {
      try {
        return await retry(
          async () => {
            const r = await doSingleFetch()
            if (isTransientResult(r)) throw new TransientResult(r)
            return r
          },
          { maxAttempts, delayMs, shouldRetry: (e: unknown) => e instanceof TransientResult },
        )
      } catch (e) {
        if (e instanceof TransientResult) return e.result as Result<T, ApiError>
        return err<ApiError>({ code: 'NETWORK_ERROR', message: e instanceof Error ? e.message : 'Request failed after retries' })
      }
    }

    return doSingleFetch()
  }

  return {
    get: <T>(path: string, params?: Record<string, unknown>) =>
      executeRequest<T>('GET', path, { params }),

    post: <T>(path: string, body?: unknown) =>
      executeRequest<T>('POST', path, { body }),

    put: <T>(path: string, body?: unknown) =>
      executeRequest<T>('PUT', path, { body }),

    delete: <T>(path: string) =>
      executeRequest<T>('DELETE', path),

    request: <T>(method: string, path: string, reqOptions?: RequestOptions) =>
      executeRequest<T>(method, path, reqOptions),

    use(mw: Middleware): Client {
      return apiClient(opts.baseUrl, opts, [...middlewares, mw])
    },

    clone(overrides: ApiClientOptions = {}): Client {
      return apiClient(
        overrides.baseUrl ?? opts.baseUrl,
        { ...opts, ...overrides, headers: { ...opts.headers, ...overrides.headers } },
        [...middlewares],
      )
    },
  }
}

/** Convenience: create an api client from options only. */
export const createApiClient = (options: ApiClientOptions = {}): Client =>
  apiClient(options.baseUrl, options)

/** Type alias for the Client interface. */
export type ApiClient = Client
