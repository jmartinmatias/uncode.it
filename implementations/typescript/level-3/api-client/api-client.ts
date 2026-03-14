/**
 * api-client — Level 3 Primitive
 *
 * A composable, resilient HTTP client built on L1 retry and timeout primitives.
 * Never throws — all errors are captured in Result<T, ApiError>.
 *
 * Composes from:
 *   - Level-1 retry (retry logic)
 *   - Level-1 timeout (request timeout)
 *   - Level-2 result (Result type)
 *   - Level-2 circuit-breaker (fault tolerance)
 */

import { retry } from '../../level-1/retry/index'
import { timeout, TimeoutError } from '../../level-1/timeout/index'
import { type Result, ok, err } from '../../level-2/result/index'

export { ok, err }
export type { Result }
import { circuitBreaker as createCircuitBreaker, type CircuitBreakerHandle, CircuitBreakerOpenError } from '../../level-2/circuit-breaker/index'

// ─── URL validation ──────────────────────────────────────────────────────────

const ALLOWED_PROTOCOLS = new Set(['http:', 'https:'])

function validateUrl(url: string): void {
  try {
    const parsed = new URL(url)
    if (!ALLOWED_PROTOCOLS.has(parsed.protocol)) {
      throw new Error(`Disallowed protocol '${parsed.protocol}' — only http: and https: are permitted`)
    }
  } catch (e) {
    if (e instanceof Error && e.message.startsWith('Disallowed protocol')) throw e
    // Relative URLs are acceptable — only reject absolute URLs with bad schemes
    if (/^[a-z][a-z0-9+.-]*:/i.test(url) && !url.startsWith('http:') && !url.startsWith('https:')) {
      throw new Error(`Disallowed or invalid URL: ${url}`)
    }
  }
}

// ─── ApiError ─────────────────────────────────────────────────────────────────

export type ApiErrorCode =
  | 'NETWORK_ERROR'
  | 'TIMEOUT'
  | 'HTTP_ERROR'
  | 'PARSE_ERROR'
  | 'CIRCUIT_OPEN'
  | 'UNKNOWN'

export interface ApiError {
  code: ApiErrorCode
  message: string
  status?: number
  body?: unknown
}

// ─── Auth ─────────────────────────────────────────────────────────────────────

export type Auth =
  | { type: 'bearer'; token: string }
  | { type: 'basic'; username: string; password: string }
  | { type: 'api-key'; header: string; key: string }

// ─── Circuit Breaker options ─────────────────────────────────────────────────

export interface CircuitBreakerOptions {
  failureThreshold: number  // open after this many consecutive failures
  resetTimeMs: number       // how long to stay open before going half-open
}

// ─── Middleware ────────────────────────────────────────────────────────────────

export interface RequestContext {
  url: string
  method: string
  headers: Record<string, string>
  body?: unknown
}

export interface ResponseContext {
  status: number
  headers: Record<string, string>
  body: unknown
}

export type RequestMiddleware = (ctx: RequestContext) => RequestContext | Promise<RequestContext>
export type ResponseMiddleware = (ctx: ResponseContext) => ResponseContext | Promise<ResponseContext>

export interface Middleware {
  request?: RequestMiddleware
  response?: ResponseMiddleware
}

// ─── Options ──────────────────────────────────────────────────────────────────

export interface ApiClientOptions {
  baseUrl?: string
  headers?: Record<string, string>
  auth?: Auth
  timeoutMs?: number
  retryOptions?: {
    maxAttempts?: number
    delayMs?: number
  }
  circuitBreaker?: CircuitBreakerOptions
  /** Custom fetch implementation (for testing) */
  fetch?: (url: string, init?: RequestInit) => Promise<Response>
}

// ─── Internal helpers ─────────────────────────────────────────────────────────

function joinUrl(base: string | undefined, path: string): string {
  if (!base) return path
  const b = base.replace(/\/$/, '')
  const p = path.replace(/^\//, '')
  return p ? `${b}/${p}` : b
}

function buildUrl(url: string, params?: Record<string, unknown>): string {
  if (!params || Object.keys(params).length === 0) return url
  const parts: string[] = []
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) {
      parts.push(`${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    }
  }
  const qs = parts.join('&')
  return qs ? `${url}?${qs}` : url
}

function applyAuth(headers: Record<string, string>, auth?: Auth): Record<string, string> {
  if (!auth) return headers
  const result = { ...headers }
  if (auth.type === 'bearer') {
    result['Authorization'] = `Bearer ${auth.token}`
  } else if (auth.type === 'basic') {
    const encoded = btoa(`${auth.username}:${auth.password}`)
    result['Authorization'] = `Basic ${encoded}`
  } else if (auth.type === 'api-key') {
    result[auth.header] = auth.key
  }
  return result
}

function isTransientError(status: number): boolean {
  return status >= 500
}

// ─── Client interface ─────────────────────────────────────────────────────────

export interface RequestOptions {
  params?: Record<string, unknown>
  headers?: Record<string, string>
  body?: unknown
}

export interface Client {
  get<T>(path: string, params?: Record<string, unknown>): Promise<Result<T, ApiError>>
  post<T>(path: string, body?: unknown): Promise<Result<T, ApiError>>
  put<T>(path: string, body?: unknown): Promise<Result<T, ApiError>>
  delete<T>(path: string): Promise<Result<T, ApiError>>
  request<T>(method: string, path: string, options?: RequestOptions): Promise<Result<T, ApiError>>
  /** Returns a NEW client with the middleware added (immutable). */
  use(middleware: Middleware): Client
  clone(overrides?: ApiClientOptions): Client
}

// ─── Factory ──────────────────────────────────────────────────────────────────

/**
 * Create a composable, resilient HTTP client with retry, circuit breaker,
 * middleware, and authentication support.
 */
export function apiClient(
  baseUrl?: string,
  options: ApiClientOptions = {},
  existingMiddlewares: readonly Middleware[] = [],
): Client {
  const opts: ApiClientOptions = { baseUrl, ...options }
  if (baseUrl) opts.baseUrl = baseUrl

  const middlewares: readonly Middleware[] = [...existingMiddlewares]
  const fetchImpl = opts.fetch ?? fetch

  // L2 circuit breaker: wraps the actual fetch execution.
  // The wrapped function throws on transient (5xx) responses so the CB
  // counts them as failures. The original Response is preserved in the error.
  class TransientHttpError extends Error {
    constructor(public readonly response: Response) {
      super(`Transient HTTP ${response.status}`)
      this.name = 'TransientHttpError'
    }
  }

  type FetchFn = (url: string, init: RequestInit) => Promise<Response>
  const cbHandle: CircuitBreakerHandle<FetchFn> | null = opts.circuitBreaker
    ? createCircuitBreaker<FetchFn>(
        async (url: string, init?: RequestInit): Promise<Response> => {
          const res = await fetchImpl(url, init)
          // Throw on server errors so the circuit breaker counts them as failures
          if (res.status >= 500) {
            throw new TransientHttpError(res)
          }
          return res
        },
        {
          failureThreshold: opts.circuitBreaker.failureThreshold,
          successThreshold: 1,
          timeout: opts.circuitBreaker.resetTimeMs,
        },
      )
    : null

  async function executeRequest<T>(
    method: string,
    path: string,
    reqOptions: RequestOptions = {}
  ): Promise<Result<T, ApiError>> {
    // Build URL
    const rawUrl = joinUrl(opts.baseUrl, path)
    const url = buildUrl(rawUrl, reqOptions.params)

    // Validate URL
    try {
      validateUrl(url)
    } catch (e) {
      return err<ApiError>({
        code: 'NETWORK_ERROR',
        message: e instanceof Error ? e.message : 'Invalid URL',
      })
    }

    // Build headers
    let headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...opts.headers,
      ...reqOptions.headers,
    }
    headers = applyAuth(headers, opts.auth)

    // Build request context
    let reqCtx: RequestContext = {
      url,
      method: method.toUpperCase(),
      headers,
      body: reqOptions.body,
    }

    // Apply request middleware
    for (const mw of middlewares) {
      if (mw.request) {
        reqCtx = await mw.request(reqCtx)
      }
    }

    // The core fetch call — this is what the circuit breaker wraps
    const doSingleFetch = async (): Promise<Result<T, ApiError>> => {
      let fetchResponse: Response

      try {
        const fetchBody = reqCtx.body !== undefined ? JSON.stringify(reqCtx.body) : undefined
        const fetchInit: RequestInit = {
          method: reqCtx.method,
          headers: reqCtx.headers,
          body: fetchBody,
        }

        // Route through circuit breaker if configured
        const doFetchCall = cbHandle
          ? () => cbHandle.call(reqCtx.url, fetchInit)
          : () => fetchImpl(reqCtx.url, fetchInit)

        if (opts.timeoutMs) {
          fetchResponse = await timeout(doFetchCall, opts.timeoutMs)
        } else {
          fetchResponse = await doFetchCall()
        }
      } catch (e) {
        // CB throws TransientHttpError for 5xx — recover the Response
        if (e instanceof TransientHttpError) {
          fetchResponse = e.response
        } else if (e instanceof CircuitBreakerOpenError) {
          return err<ApiError>({
            code: 'CIRCUIT_OPEN',
            message: 'Circuit breaker is open — service unavailable',
          })
        } else if (e instanceof TimeoutError) {
          return err<ApiError>({
            code: 'TIMEOUT',
            message: `Request timed out after ${opts.timeoutMs}ms`,
          })
        } else {
          return err<ApiError>({
            code: 'NETWORK_ERROR',
            message: e instanceof Error ? e.message : 'Network error',
          })
        }
      }

      // Parse response body
      let body: unknown
      const contentType = fetchResponse.headers.get('content-type') ?? ''
      try {
        if (contentType.includes('application/json')) {
          body = await fetchResponse.json()
        } else {
          const text = await fetchResponse.text()
          try {
            body = JSON.parse(text)
          } catch {
            body = text
          }
        }
      } catch {
        return err<ApiError>({
          code: 'PARSE_ERROR',
          message: 'Failed to parse response body',
        })
      }

      // Build response headers map
      const responseHeaders: Record<string, string> = {}
      fetchResponse.headers.forEach((value, key) => {
        responseHeaders[key] = value
      })

      // Build response context
      let resCtx: ResponseContext = {
        status: fetchResponse.status,
        headers: responseHeaders,
        body,
      }

      // Apply response middleware
      for (const mw of middlewares) {
        if (mw.response) {
          resCtx = await mw.response(resCtx)
        }
      }

      // Handle HTTP errors
      if (!fetchResponse.ok) {
        return err<ApiError>({
          code: 'HTTP_ERROR',
          message: `HTTP ${resCtx.status}`,
          status: resCtx.status,
          body: resCtx.body,
        })
      }

      return ok<T>(resCtx.body as T)
    }

    // Wrap with retry if configured
    const maxAttempts = opts.retryOptions?.maxAttempts ?? 1
    const delayMs = opts.retryOptions?.delayMs ?? 100

    if (maxAttempts > 1) {
      try {
        return await retry(
          async () => {
            const r = await doSingleFetch()
            // Throw on transient errors to trigger retry
            if (r.kind === 'err' && r.error.code === 'HTTP_ERROR' && r.error.status !== undefined && isTransientError(r.error.status)) {
              throw new Error(`Transient HTTP error: ${r.error.status}`)
            }
            if (r.kind === 'err' && r.error.code === 'NETWORK_ERROR') {
              throw new Error(r.error.message)
            }
            return r
          },
          {
            maxAttempts,
            delayMs,
            shouldRetry: (e: unknown) => {
              if (e instanceof Error) {
                return e.message.startsWith('Transient HTTP error:') || !e.message.startsWith('HTTP 4')
              }
              return true
            },
          }
        )
      } catch (e) {
        return err<ApiError>({
          code: 'NETWORK_ERROR',
          message: e instanceof Error ? e.message : 'Request failed after retries',
        })
      }
    }

    return doSingleFetch()
  }

  const client: Client = {
    get<T>(path: string, params?: Record<string, unknown>): Promise<Result<T, ApiError>> {
      return executeRequest<T>('GET', path, { params })
    },

    post<T>(path: string, body?: unknown): Promise<Result<T, ApiError>> {
      return executeRequest<T>('POST', path, { body })
    },

    put<T>(path: string, body?: unknown): Promise<Result<T, ApiError>> {
      return executeRequest<T>('PUT', path, { body })
    },

    delete<T>(path: string): Promise<Result<T, ApiError>> {
      return executeRequest<T>('DELETE', path)
    },

    request<T>(method: string, path: string, reqOptions?: RequestOptions): Promise<Result<T, ApiError>> {
      return executeRequest<T>(method, path, reqOptions)
    },

    use(middleware: Middleware): Client {
      // Immutable: return a new client with the middleware appended
      return apiClient(opts.baseUrl, opts, [...middlewares, middleware])
    },

    clone(overrides: ApiClientOptions = {}): Client {
      const mergedOptions: ApiClientOptions = {
        ...opts,
        ...overrides,
        headers: {
          ...opts.headers,
          ...overrides.headers,
        },
      }
      return apiClient(mergedOptions.baseUrl, mergedOptions, [...middlewares])
    },
  }

  return client
}

/** Alias: create an api client from options only. */
export function createApiClient(options: ApiClientOptions = {}): Client {
  return apiClient(options.baseUrl, options)
}

export type ApiClient = Client
