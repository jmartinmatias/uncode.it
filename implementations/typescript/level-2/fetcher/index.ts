/**
 * fetcher — Level 2 Primitive
 * Composable HTTP-like fetcher with built-in retry, timeout, and URL validation.
 * Returns Result instead of throwing, composes from L1 retry and timeout.
 */

import { retry, type RetryOptions } from '../../level-1/retry/index'
import { timeout as withTimeout, TimeoutError } from '../../level-1/timeout/index'
import { ok, err, type Result, map as mapResult } from '../result/index'

// ─── URL validation ──────────────────────────────────────────────────────────

/** Allowed URL protocols. Requests to other protocols are rejected. */
const ALLOWED_PROTOCOLS: ReadonlySet<string> = new Set(['http:', 'https:'])

/**
 * Validate that a URL uses an allowed protocol (http or https only).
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
    // Relative URLs are acceptable; reject absolute URLs with disallowed schemes.
    if (/^[a-z][a-z0-9+.-]*:/i.test(url) && !url.startsWith('http:') && !url.startsWith('https:')) {
      throw new FetcherError(`Disallowed or invalid URL: ${url}`)
    }
  }
}

// ─── Types ───────────────────────────────────────────────────────────────────

/** Configuration for a fetch request. */
export interface FetcherOptions {
  /** Retry configuration. */
  readonly retry?: Omit<RetryOptions, 'shouldRetry' | 'onRetry'> & {
    readonly shouldRetry?: (error: unknown, attempt: number) => boolean
    readonly onRetry?: (error: unknown, attempt: number) => void
  }
  /** Timeout in milliseconds. 0 or undefined = no timeout. */
  readonly timeout?: number
  /**
   * A limit in milliseconds on each attempt, on its own. An attempt that takes longer counts
   * as a failed attempt and the next one gets a fresh limit. `timeout` is the other kind: one
   * limit over the whole chain of attempts and pauses. Both may be set.
   */
  readonly attemptTimeout?: number
  /** Called with the last error when every attempt has failed. Its result is the answer. */
  readonly fallbackFn?: (error: FetcherError) => Promise<FetcherResponse> | FetcherResponse
  /** HTTP headers. */
  readonly headers?: Readonly<Record<string, string>>
  /** HTTP method. Default: 'GET'. */
  readonly method?: string
  /** Request body (will be serialized if object). */
  readonly body?: unknown
  /** Maximum response body size in bytes. 0 or undefined = no limit. */
  readonly maxResponseBytes?: number
}

/** Shape of a successful fetcher response. */
export interface FetcherResponse<T = unknown> {
  readonly status: number
  readonly headers: Record<string, string>
  readonly data: T
  readonly ok: boolean
}

/** Error type for fetcher failures. */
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
 * returning a `Promise<Result<FetcherResponse, FetcherError>>`.
 *
 * Uses a caller-supplied `requestFn` for the actual HTTP layer
 * (zero external dependencies).
 *
 * @example
 * const myFetcher = createFetcher(myHttpFn, { timeout: 5000 })
 * const result = await myFetcher('/api/users')
 */
export function createFetcher(
  requestFn: (url: string, init: { method: string; headers: Record<string, string>; body?: string }) => Promise<FetcherResponse>,
  defaults: FetcherOptions = {},
) {
  return async function fetcher<T = unknown>(
    url: string,
    overrides: FetcherOptions = {},
  ): Promise<Result<FetcherResponse<T>, FetcherError>> {
    try {
      validateUrl(url)
    } catch (e) {
      return err(e instanceof FetcherError ? e : new FetcherError('Invalid URL', e))
    }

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

    // Once the whole-chain limit has passed the caller has its answer. No new attempt is
    // started after that. (The attempt already in flight is not stopped.)
    let abandoned = false
    const NOT_SET = Symbol('not set')
    let chainError: unknown = NOT_SET
    let attemptCut = false // whether the last attempt was cut at its own limit

    const request = (): Promise<FetcherResponse> => {
      attemptCut = false
      const attemptLimit = opts.attemptTimeout
      const sent = () => requestFn(url, { method, headers, body: bodyStr })
      return attemptLimit && attemptLimit > 0 ? withTimeout(sent, attemptLimit, { onTimeout: () => { attemptCut = true } }) : sent()
    }

    const operation = async (): Promise<FetcherResponse<T>> => {
      if (abandoned) throw new FetcherError('Not sent: the limit over the whole chain had passed')
      const res = await request()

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

    const retried = opts.retry
      ? () => retry(operation, {
          maxAttempts: opts.retry?.maxAttempts,
          delayMs: opts.retry?.delayMs,
          backoff: opts.retry?.backoff,
          shouldRetry: (error: unknown, attempt: number) =>
            !abandoned && (opts.retry?.shouldRetry ? opts.retry.shouldRetry(error, attempt) : true),
          onRetry: opts.retry?.onRetry,
        })
      : operation

    // The chain's own failure is remembered, so that an error the request layer raised
    // itself is never mistaken for this fetcher's limit, even if it is a TimeoutError.
    const tracked = (): Promise<FetcherResponse<T>> =>
      Promise.resolve().then(retried).catch((e) => { chainError = e; throw e })

    const bounded = opts.timeout && opts.timeout > 0
      ? () => withTimeout(tracked, opts.timeout!)
      : tracked

    const failure = (e: unknown): FetcherError => {
      if (e instanceof FetcherError) return e
      if (e instanceof TimeoutError && e !== chainError) {
        abandoned = true
        return new FetcherError('Request timed out', e)
      }
      if (attemptCut && e instanceof TimeoutError) { // not from the kind of error alone: the request may raise a TimeoutError too
        return new FetcherError('Attempt timed out', e)
      }
      return new FetcherError('Fetch failed', e)
    }

    let failed: FetcherError
    try {
      return ok(await bounded())
    } catch (e) {
      failed = failure(e)
    }
    if (!opts.fallbackFn) return err(failed)
    try {
      return ok((await opts.fallbackFn(failed)) as FetcherResponse<T>)
    } catch (e) {
      return err(e instanceof FetcherError ? e : new FetcherError('Fallback failed', e))
    }
  }
}

// ─── Redirects ───────────────────────────────────────────────────────────────

/** The headers that may follow a redirect to another place; every other may carry a credential. */
const GO_ANYWHERE: ReadonlySet<string> = new Set(['accept', 'accept-language', 'content-type', 'user-agent'])
/** fetch itself takes these off when a redirect leaves the origin. */
const TAKEN_OFF_BY_FETCH: ReadonlySet<string> = new Set(['authorization', 'cookie', 'proxy-authorization'])

/** The same origin; or the same host, from http to https on their usual ports. */
const samePlace = (a: URL, b: URL): boolean => a.origin === b.origin ||
  (a.hostname === b.hostname && a.protocol === 'http:' && b.protocol === 'https:' && a.port === '' && b.port === '')

/**
 * fetch, but when a redirect goes to another place the caller's headers do not go along. fetch
 * itself takes off Authorization and Cookie there and leaves every other header on: until
 * 25 Dec 2026 an API key in a header of its own went to whatever host the answer named.
 */
export async function carefulFetch(
  fetchImpl: (url: string, init?: RequestInit) => Promise<Response>,
  url: string,
  init: RequestInit & { headers: Record<string, string> },
): Promise<Response> {
  const risky = Object.keys(init.headers).map((n) => n.toLowerCase()).some((n) => !GO_ANYWHERE.has(n) && !TAKEN_OFF_BY_FETCH.has(n))
  if (!risky) return fetchImpl(url, init)
  let at = url
  let sent = { ...init, redirect: 'manual' as const }
  for (let hops = 0; ; hops++) {
    const res = await fetchImpl(at, sent)
    if (res.type === 'opaqueredirect') {
      // A browser does not say where a redirect goes, so it is not followed with the header on.
      throw new Error('Redirected, and not followed: the request carries a header that must not go to another place')
    }
    const to = [301, 302, 303, 307, 308].includes(res.status) ? res.headers.get('location') : null
    if (to === null) return res
    if (hops === 20) throw new Error('More than 20 redirects')
    const next = new URL(to, res.url || at)
    validateUrl(next.href)
    await res.body?.cancel()
    let headers = sent.headers
    if (!samePlace(new URL(res.url || at), next)) {
      headers = Object.fromEntries(Object.entries(headers).filter(([n]) => GO_ANYWHERE.has(n.toLowerCase())))
    }
    const method = (sent.method ?? 'GET').toUpperCase()
    const becomesGet = (res.status === 303 && method !== 'HEAD') || ((res.status === 301 || res.status === 302) && method === 'POST')
    if (becomesGet) { // no body goes along, so its type does not either, as fetch does
      headers = Object.fromEntries(Object.entries(headers).filter(([n]) => n.toLowerCase() !== 'content-type'))
      sent = { ...sent, headers, method: 'GET', body: undefined }
    } else {
      sent = { ...sent, headers }
    }
    at = next.href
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
  const res = await carefulFetch(globalThis.fetch, url, {
    method: init.method,
    headers: init.headers,
    body: init.body,
  })
  const headerMap: Record<string, string> = {}
  res.headers.forEach((v, k) => { headerMap[k] = v })
  const ct = res.headers.get('content-type') ?? ''
  const data: unknown = ct.includes('application/json')
    ? await res.json()
    : await res.text()
  return { status: res.status, headers: headerMap, data, ok: res.ok }
}

/**
 * Resilient data fetcher with retry, timeout, and URL validation.
 *
 * @example
 * const result = await fetcher('/api/users/1', { timeout: 5000, retry: { maxAttempts: 3 } })
 * if (result.kind === 'ok') console.log(result.value.data)
 */
export const fetcher = createFetcher(defaultRequestFn)

/**
 * Transform the response data within a successful Result.
 *
 * @example
 * mapResponse(result, data => data.name.toUpperCase())
 */
export function mapResponse<T, U>(
  result: Result<FetcherResponse<T>, FetcherError>,
  fn: (data: T) => U,
): Result<FetcherResponse<U>, FetcherError> {
  return mapResult(result, (res) => ({ ...res, data: fn(res.data) }))
}

/**
 * Try the first; if it fails, the second decides. The second is not started unless the
 * first has failed. Neither may throw: a fetcher never does.
 */
export async function fallback<T, E>(
  primary: () => Promise<Result<T, E>>,
  secondary: () => Promise<Result<T, E>>,
): Promise<Result<T, E>> {
  const first = await primary()
  return first.kind === 'ok' ? first : secondary()
}

export default { fetcher, createFetcher, mapResponse, fallback, FetcherError }
