/**
 * api-client — Level 3 Primitive
 *
 * A composable, resilient HTTP client built on L1 retry and timeout primitives.
 * Implements circuit breaker, Result type, and auth handling inline.
 * Never throws — all errors are captured in Result<T, ApiError>.
 */

import { retry } from '../../level-1/retry/index'
import { timeout, TimeoutError } from '../../level-1/timeout/index'

// ─── Result type ──────────────────────────────────────────────────────────────

export type Result<T, E = ApiError> = Ok<T> | Err<E>

export interface Ok<T> {
  readonly ok: true
  readonly value: T
}

export interface Err<E> {
  readonly ok: false
  readonly error: E
}

export function ok<T>(value: T): Ok<T> {
  return { ok: true, value }
}

export function err<E>(error: E): Err<E> {
  return { ok: false, error }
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

// ─── Circuit Breaker (inline) ─────────────────────────────────────────────────

interface CircuitBreakerState {
  failures: number
  openedAt: number | null   // timestamp when opened, null = closed
}

export interface CircuitBreakerOptions {
  failureThreshold: number  // open after this many consecutive failures
  resetTimeMs: number       // how long to stay open before going half-open
}

class CircuitBreaker {
  private state: CircuitBreakerState = { failures: 0, openedAt: null }

  constructor(private opts: CircuitBreakerOptions) {}

  isOpen(): boolean {
    const { openedAt } = this.state
    if (openedAt === null) return false
    // half-open: let one through after resetTimeMs
    if (Date.now() - openedAt >= this.opts.resetTimeMs) return false
    return true
  }

  recordSuccess(): void {
    this.state = { failures: 0, openedAt: null }
  }

  recordFailure(): void {
    const failures = this.state.failures + 1
    if (failures >= this.opts.failureThreshold) {
      this.state = { failures, openedAt: Date.now() }
    } else {
      this.state = { failures, openedAt: null }
    }
  }

  clone(): CircuitBreaker {
    const cb = new CircuitBreaker(this.opts)
    cb.state = { ...this.state }
    return cb
  }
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
  fetch?: typeof fetch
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
  const searchParams = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) {
      searchParams.append(key, String(value))
    }
  }
  const qs = searchParams.toString()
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
  use(middleware: Middleware): Client
  clone(overrides?: ApiClientOptions): Client
}

// ─── Factory ──────────────────────────────────────────────────────────────────

export function apiClient(baseUrl?: string, options: ApiClientOptions = {}): Client {
  const opts: ApiClientOptions = { baseUrl, ...options }
  if (baseUrl) opts.baseUrl = baseUrl

  const middlewares: Middleware[] = []
  const cb = opts.circuitBreaker ? new CircuitBreaker(opts.circuitBreaker) : null
  const fetchImpl = opts.fetch ?? fetch

  async function executeRequest<T>(
    method: string,
    path: string,
    reqOptions: RequestOptions = {}
  ): Promise<Result<T, ApiError>> {
    // Check circuit breaker
    if (cb && cb.isOpen()) {
      return err<ApiError>({
        code: 'CIRCUIT_OPEN',
        message: 'Circuit breaker is open — service unavailable',
      })
    }

    // Build URL
    const rawUrl = joinUrl(opts.baseUrl, path)
    const url = buildUrl(rawUrl, reqOptions.params)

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

    // Define the actual fetch operation
    const doFetch = async (): Promise<Result<T, ApiError>> => {
      let fetchResponse: Response

      try {
        const fetchBody = reqCtx.body !== undefined ? JSON.stringify(reqCtx.body) : undefined
        const fetchPromise = fetchImpl(reqCtx.url, {
          method: reqCtx.method,
          headers: reqCtx.headers,
          body: fetchBody,
        })

        if (opts.timeoutMs) {
          fetchResponse = await timeout(fetchPromise, opts.timeoutMs)
        } else {
          fetchResponse = await fetchPromise
        }
      } catch (e) {
        if (e instanceof TimeoutError) {
          return err<ApiError>({
            code: 'TIMEOUT',
            message: `Request timed out after ${opts.timeoutMs}ms`,
          })
        }
        return err<ApiError>({
          code: 'NETWORK_ERROR',
          message: e instanceof Error ? e.message : 'Network error',
        })
      }

      // Parse response body
      let body: unknown
      const contentType = fetchResponse.headers.get('content-type') ?? ''
      try {
        if (contentType.includes('application/json')) {
          body = await fetchResponse.json()
        } else {
          const text = await fetchResponse.text()
          // Try to parse as JSON anyway
          try {
            body = JSON.parse(text)
          } catch {
            body = text
          }
        }
      } catch (e) {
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

    // Determine retry behavior
    const maxAttempts = opts.retryOptions?.maxAttempts ?? 1
    const delayMs = opts.retryOptions?.delayMs ?? 100

    // Wrap with retry if configured
    let result: Result<T, ApiError>

    if (maxAttempts > 1) {
      try {
        result = await retry(
          async () => {
            const r = await doFetch()
            // Throw on transient errors to trigger retry
            if (!r.ok && r.error.code === 'HTTP_ERROR' && r.error.status !== undefined && isTransientError(r.error.status)) {
              throw new Error(`Transient HTTP error: ${r.error.status}`)
            }
            if (!r.ok && (r.error.code === 'NETWORK_ERROR')) {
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
        // If retry exhausted, return the last error
        result = err<ApiError>({
          code: 'NETWORK_ERROR',
          message: e instanceof Error ? e.message : 'Request failed after retries',
        })
      }
    } else {
      result = await doFetch()
    }

    // Update circuit breaker
    if (cb) {
      if (result.ok) {
        cb.recordSuccess()
      } else if (
        result.error.code === 'NETWORK_ERROR' ||
        result.error.code === 'TIMEOUT' ||
        (result.error.code === 'HTTP_ERROR' && result.error.status !== undefined && isTransientError(result.error.status))
      ) {
        cb.recordFailure()
      } else {
        // 4xx errors don't count as circuit breaker failures
        cb.recordSuccess()
      }
    }

    return result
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
      middlewares.push(middleware)
      return client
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
      const newClient = apiClient(mergedOptions.baseUrl, mergedOptions)
      // Copy middlewares to new client
      for (const mw of middlewares) {
        newClient.use(mw)
      }
      return newClient
    },
  }

  return client
}