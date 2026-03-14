/**
 * fetcher — Level 2 Primitive
 * Composable HTTP-like fetcher with built-in retry + timeout.
 * Returns Result instead of throwing, composes from L1 retry and timeout.
 */

import { retry, type RetryOptions } from '../../level-1/retry/index'
import { timeout as withTimeout, TimeoutError } from '../../level-1/timeout/index'
import { ok, err, type Result, map as mapResult } from '../result/index'

// ─── Types ───────────────────────────────────────────────────────────────────

/** Allowed URL protocols. Requests to other protocols (file://, ftp://, etc.) are rejected. */
const ALLOWED_PROTOCOLS = new Set(['http:', 'https:'])

/**
 * Validates that a URL uses an allowed protocol (http or https only).
 * Throws FetcherError for invalid or dangerous URLs.
 */
function validateUrl(url: string): void {
  try {
    const parsed = new URL(url)
    if (!ALLOWED_PROTOCOLS.has(parsed.protocol)) {
      throw new FetcherError(
        `Disallowed protocol '${parsed.protocol}' — only http: and https: are permitted`,
      )
    }
  } catch (e) {
    if (e instanceof FetcherError) throw e
    // If URL constructor fails, it may be a relative URL which is acceptable
    // (the browser/runtime will resolve it against the page origin).
    // Only reject if it looks like an absolute URL with a bad scheme.
    if (/^[a-z][a-z0-9+.-]*:/i.test(url) && !url.startsWith('http:') && !url.startsWith('https:')) {
      throw new FetcherError(`Disallowed or invalid URL: ${url}`)
    }
  }
}

export interface FetcherOptions {
  /** Retry configuration. */
  retry?: Omit<RetryOptions, 'shouldRetry' | 'onRetry'> & {
    shouldRetry?: (error: unknown, attempt: number) => boolean
    onRetry?: (error: unknown, attempt: number) => void
  }
  /** Timeout in milliseconds. 0 or undefined = no timeout. */
  timeout?: number
  /** HTTP headers. */
  headers?: Record<string, string>
  /** HTTP method. Default: 'GET'. */
  method?: string
  /** Request body (will be serialized if object). */
  body?: unknown
  /** Maximum response body size in bytes. 0 or undefined = no limit. */
  maxResponseBytes?: number
}

export interface FetcherResponse<T = unknown> {
  status: number
  headers: Record<string, string>
  data: T
  ok: boolean
}

export class FetcherError extends Error {
  constructor(
    message: string,
    public readonly cause?: unknown,
    public readonly status?: number,
  ) {
    super(message)
    this.name = 'FetcherError'
  }
}

// ─── Core ────────────────────────────────────────────────────────────────────

/**
 * Create a fetcher function with given defaults.
 * The returned function accepts a URL and optional per-request overrides,
 * and returns a Promise<Result<FetcherResponse, FetcherError>>.
 *
 * Uses a caller-supplied `requestFn` for the actual HTTP layer
 * (so this module has zero external dependencies).
 */
export function createFetcher(
  requestFn: (url: string, init: { method: string; headers: Record<string, string>; body?: string }) => Promise<FetcherResponse>,
  defaults: FetcherOptions = {},
) {
  return async function fetcher<T = unknown>(
    url: string,
    overrides: FetcherOptions = {},
  ): Promise<Result<FetcherResponse<T>, FetcherError>> {
    // Validate URL protocol before making any request
    try {
      validateUrl(url)
    } catch (e) {
      return err(e instanceof FetcherError ? e : new FetcherError('Invalid URL', e))
    }

    // Deep-merge retry options so that per-request overrides don't clobber
    // default retry fields (e.g., setting `retry: { maxAttempts: 5 }` per-request
    // preserves the default `delayMs` / `backoff` from `defaults.retry`).
    const mergedRetry = defaults.retry || overrides.retry
      ? { ...defaults.retry, ...overrides.retry }
      : undefined
    const opts: FetcherOptions = { ...defaults, ...overrides, retry: mergedRetry }
    const method = opts.method ?? 'GET'
    const headers = { ...defaults.headers, ...overrides.headers }
    const bodyStr = opts.body != null
      ? (typeof opts.body === 'string' ? opts.body : JSON.stringify(opts.body))
      : undefined
    const maxBytes = opts.maxResponseBytes ?? defaults.maxResponseBytes ?? 0

    const operation = async (): Promise<FetcherResponse<T>> => {
      const res = await requestFn(url, { method, headers, body: bodyStr })
      // Enforce response body size limit if configured
      if (maxBytes > 0 && res.data != null) {
        const serialized = typeof res.data === 'string' ? res.data : JSON.stringify(res.data)
        const byteLength = new TextEncoder().encode(serialized).length
        if (byteLength > maxBytes) {
          throw new FetcherError(
            `Response body exceeds maximum size (${byteLength} bytes > ${maxBytes} byte limit)`,
          )
        }
      }
      if (!res.ok) {
        throw new FetcherError(`HTTP ${res.status}`, undefined, res.status)
      }
      return res as FetcherResponse<T>
    }

    // Wrap with retry
    const retried = opts.retry
      ? () => retry(operation, {
          maxAttempts: opts.retry?.maxAttempts,
          delayMs: opts.retry?.delayMs,
          backoff: opts.retry?.backoff,
          shouldRetry: opts.retry?.shouldRetry,
          onRetry: opts.retry?.onRetry,
        })
      : operation

    // Wrap with timeout
    const bounded = opts.timeout && opts.timeout > 0
      ? () => withTimeout(retried, opts.timeout!)
      : retried

    try {
      const result = await bounded()
      return ok(result)
    } catch (e) {
      if (e instanceof FetcherError) return err(e)
      if (e instanceof TimeoutError) return err(new FetcherError('Request timed out', e))
      return err(new FetcherError('Fetch failed', e))
    }
  }
}

// ─── Standalone fetcher (uses globalThis.fetch when available) ───────────────

async function defaultRequestFn(
  url: string,
  init: { method: string; headers: Record<string, string>; body?: string },
): Promise<FetcherResponse> {
  if (typeof globalThis.fetch !== 'function') {
    throw new FetcherError('No fetch implementation available')
  }
  const res = await globalThis.fetch(url, {
    method: init.method,
    headers: init.headers,
    body: init.body,
  })
  const headerMap: Record<string, string> = {}
  res.headers.forEach((v, k) => { headerMap[k] = v })
  let data: unknown
  const ct = res.headers.get('content-type') ?? ''
  if (ct.includes('application/json')) {
    data = await res.json()
  } else {
    data = await res.text()
  }
  return { status: res.status, headers: headerMap, data, ok: res.ok }
}

/**
 * fetcher — resilient data fetching.
 *
 * @example
 * const result = await fetcher('/api/users/1', { timeout: 5000, retry: { maxAttempts: 3 } })
 * if (isOk(result)) console.log(result.value.data)
 */
export const fetcher = createFetcher(defaultRequestFn)

/** Transform the response data within a successful Result. */
export function mapResponse<T, U>(
  result: Result<FetcherResponse<T>, FetcherError>,
  fn: (data: T) => U,
): Result<FetcherResponse<U>, FetcherError> {
  return mapResult(result, (res) => ({ ...res, data: fn(res.data) }))
}

export default { fetcher, createFetcher, mapResponse, FetcherError }
