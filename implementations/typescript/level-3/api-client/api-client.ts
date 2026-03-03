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
  const qs = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null)
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
    .join('&')
  return qs ? `${url}?${qs}` : url
}

function buildAuthHeader(auth: Auth): Record<string, string> {
  switch (auth.type) {
    case 'bearer':
      return { Authorization: `Bearer ${auth.token}` }
    case 'basic': {
      const creds = btoa(`${auth.username}:${auth.password}`)
      return { Authorization: `Basic ${creds}` }
    }
    case 'api-key':
      return { [auth.header]: auth.key }
  }
}

// ─── ApiClient ────────────────────────────────────────────────────────────────

export class ApiClient {
  private readonly opts: Required<
    Omit<ApiClientOptions, 'auth' | 'baseUrl' | 'circuitBreaker' | 'fetch'>
  > & Pick<ApiClientOptions, 'auth' | 'baseUrl' | 'circuitBreaker' | 'fetch'>
  private readonly middleware: Middleware[]
  private readonly cb: CircuitBreaker | null

  private constructor(
    opts: ApiClientOptions,
    middleware: Middleware[],
    cb: CircuitBreaker | null,
  ) {
    this.opts = {
      baseUrl: opts.baseUrl,
      headers: opts.headers ?? {},
      auth: opts.auth,
      timeoutMs: opts.timeoutMs ?? 30_000,
      retryOptions: opts.retryOptions ?? {},
      circuitBreaker: opts.circuitBreaker,
      fetch: opts.fetch,
    }
    this.middleware = middleware
    this.cb = cb
  }

  static create(opts: ApiClientOptions = {}): ApiClient {
    const cb = opts.circuitBreaker
      ? new CircuitBreaker(opts.circuitBreaker)
      : null
    return new ApiClient(opts, [], cb)
  }

  /** Return a new client with additional middleware. */
  use(mw: Middleware): ApiClient {
    return new ApiClient(this.opts, [...this.middleware, mw], this.cb?.clone() ?? null)
  }

  /** Return a new client with merged options. */
  clone(overrides: ApiClientOptions = {}): ApiClient {
    const merged: ApiClientOptions = {
      ...this.opts,
      ...overrides,
      headers: { ...this.opts.headers, ...(overrides.headers ?? {}) },
    }
    return new ApiClient(merged, [...this.middleware], this.cb?.clone() ?? null)
  }

  // ─── Public request methods ──────────────────────────────────────────────

  get<T>(path: string, params?: Record<string, unknown>, reqOpts?: Partial<ApiClientOptions>): Promise<Result<T>> {
    return this.request<T>('GET', path, undefined, params, reqOpts)
  }

  post<T>(path: string, body?: unknown, reqOpts?: Partial<ApiClientOptions>): Promise<Result<T>> {
    return this.request<T>('POST', path, body, undefined, reqOpts)
  }

  put<T>(path: string, body?: unknown, reqOpts?: Partial<ApiClientOptions>): Promise<Result<T>> {
    return this.request<T>('PUT', path, body, undefined, reqOpts)
  }

  delete<T>(path: string, reqOpts?: Partial<ApiClientOptions>): Promise<Result<T>> {
    return this.request<T>('DELETE', path, undefined, undefined, reqOpts)
  }

  async request<T>(
    method: string,
    path: string,
    body?: unknown,
    params?: Record<string, unknown>,
    _reqOpts?: Partial<ApiClientOptions>,
  ): Promise<Result<T>> {
    // Circuit breaker check
    if (this.cb?.isOpen()) {
      return err({ code: 'CIRCUIT_OPEN', message: 'Circuit breaker is open' })
    }

    // Build initial request context
    const rawUrl = buildUrl(joinUrl(this.opts.baseUrl, path), params)
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      ...this.opts.headers,
    }
    if (this.opts.auth) {
      Object.assign(headers, buildAuthHeader(this.opts.auth))
    }

    let reqCtx: RequestContext = { url: rawUrl, method, headers, body }

    // Run request middleware
    for (const mw of this.middleware) {
      if (mw.request) {
        reqCtx = await mw.request(reqCtx)
      }
    }

    const fetchImpl = this.opts.fetch ?? globalThis.fetch

    const attempt = async (): Promise<Result<T>> => {
      try {
        const fetchOpts: RequestInit = {
          method: reqCtx.method,
          headers: reqCtx.headers,
        }
        if (reqCtx.body !== undefined) {
          fetchOpts.body = JSON.stringify(reqCtx.body)
        }

        const rawResponse = await timeout(
          () => fetchImpl(reqCtx.url, fetchOpts),
          this.opts.timeoutMs,
        )

        let resCtx: ResponseContext = {
          status: rawResponse.status,
          headers: Object.fromEntries(rawResponse.headers.entries()),
          body: undefined,
        }

        // Parse response body
        const contentType = rawResponse.headers.get('content-type') ?? ''
        let parsedBody: unknown
        try {
          const text = await rawResponse.text()
          parsedBody = text.length > 0 && contentType.includes('json')
            ? JSON.parse(text)
            : text
        } catch {
          return err<ApiError>({ code: 'PARSE_ERROR', message: 'Failed to parse response body' })
        }

        resCtx = { ...resCtx, body: parsedBody }

        // Run response middleware
        for (const mw of this.middleware) {
          if (mw.response) {
            resCtx = await mw.response(resCtx)
          }
        }

        if (!rawResponse.ok) {
          // 4xx — no retry
          const e: ApiError = {
            code: 'HTTP_ERROR',
            message: `HTTP ${resCtx.status}`,
            status: resCtx.status,
            body: resCtx.body,
          }
          // 4xx errors don't trip the circuit breaker
          if (resCtx.status >= 400 && resCtx.status < 500) {
            return err(e)
          }
          // 5xx — throw so retry picks it up
          throw Object.assign(new Error(`HTTP ${resCtx.status}`), { apiError: e, status: resCtx.status })
        }

        this.cb?.recordSuccess()
        return ok(resCtx.body as T)
      } catch (e: unknown) {
        if (e instanceof TimeoutError) {
          throw Object.assign(new Error('Request timed out'), { apiError: { code: 'TIMEOUT', message: 'Request timed out' } })
        }
        throw e
      }
    }

    // Retry only on 5xx / network errors, not on 4xx
    const { maxAttempts = 3, delayMs = 200 } = this.opts.retryOptions ?? {}

    try {
      const result = await retry(attempt, {
        maxAttempts,
        delayMs,
        backoff: 'exponential',
        shouldRetry: (error: unknown) => {
          // Do not retry if it's a 4xx or a Result (already handled)
          if (error && typeof error === 'object' && 'ok' in error) return false
          const status = (error as { status?: number }).status
          if (status !== undefined && status >= 400 && status < 500) return false
          return true
        },
      })
      return result
    } catch (error: unknown) {
      this.cb?.recordFailure()

      // Check if the error carries an embedded Result
      if (error && typeof error === 'object' && 'apiError' in error) {
        return err((error as { apiError: ApiError }).apiError)
      }

      const message = error instanceof Error ? error.message : String(error)
      return err({ code: 'NETWORK_ERROR', message })
    }
  }
}

// ─── Factory ──────────────────────────────────────────────────────────────────

export function createApiClient(opts?: ApiClientOptions): ApiClient {
  return ApiClient.create(opts ?? {})
}

export default { createApiClient, ApiClient, ok, err }
