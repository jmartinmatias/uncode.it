/**
 * api-client tests — Level 3
 * Uses a simple mock fetch so no real network calls are made.
 */

import { createServer, type IncomingHttpHeaders } from 'http'
import type { AddressInfo } from 'net'
import { apiClient, createApiClient, ok, err, ApiClient } from './api-client'

// ─── Test harness ─────────────────────────────────────────────────────────────

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      passed++
      console.log(`✅ ${name}`)
    } else {
      failed++
      console.log(`❌ ${name}`)
    }
  } catch (e) {
    failed++
    console.log(`❌ ${name} — threw: ${e}`)
  }
}

// ─── Mock fetch helpers ───────────────────────────────────────────────────────

interface MockResponseInit {
  status?: number
  headers?: Record<string, string>
  body?: unknown
}

function makeMockFetch(handler: (url: string, init?: RequestInit) => MockResponseInit) {
  return async (url: string, init?: RequestInit): Promise<Response> => {
    const { status = 200, headers = {}, body = null } = handler(url, init)
    const bodyStr = body !== null ? JSON.stringify(body) : ''
    const responseHeaders = new Headers({
      'content-type': 'application/json',
      ...headers,
    })
    return new Response(bodyStr, { status, headers: responseHeaders })
  }
}

function makeSingleMockFetch(response: MockResponseInit) {
  return makeMockFetch(() => response)
}

function makeSequentialFetch(responses: MockResponseInit[]) {
  let call = 0
  return async (url: string, init?: RequestInit): Promise<Response> => {
    const r = responses[Math.min(call++, responses.length - 1)]
    const { status = 200, headers = {}, body = null } = r
    const bodyStr = body !== null ? JSON.stringify(body) : ''
    return new Response(bodyStr, {
      status,
      headers: new Headers({ 'content-type': 'application/json', ...headers }),
    })
  }
}

// ─── Tests ────────────────────────────────────────────────────────────────────

async function run() {
  // S1: Basic GET returns Ok with parsed JSON
  await test('S1: basic GET returns Ok with parsed JSON body', async () => {
    const client = createApiClient({
      fetch: makeSingleMockFetch({ status: 200, body: { id: 1, name: 'Alice' } }),
      retryOptions: { maxAttempts: 1 },
    })
    const result = await client.get<{ id: number; name: string }>('/users/1')
    return result.kind === 'ok' && result.value.id === 1 && result.value.name === 'Alice'
  })

  // S2: POST with body serializes to JSON
  await test('S2: POST sends JSON body and returns Ok', async () => {
    let capturedBody: string | null = null
    const mockFetch = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedBody = init?.body as string
      return new Response(JSON.stringify({ created: true }), {
        status: 201,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({ fetch: mockFetch, retryOptions: { maxAttempts: 1 } })
    const result = await client.post<{ created: boolean }>('/users', { name: 'Bob' })
    const body = JSON.parse(capturedBody ?? '{}')
    return result.kind === 'ok' && body.name === 'Bob' && result.value.created === true
  })

  // S3: Bearer auth adds Authorization header
  await test('S3: bearer auth adds Authorization header', async () => {
    let capturedHeaders: Record<string, string> = {}
    const mockFetch = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedHeaders = Object.fromEntries(new Headers(init?.headers).entries())
      return new Response('{}', {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({
      fetch: mockFetch,
      auth: { type: 'bearer', token: 'my-token' },
      retryOptions: { maxAttempts: 1 },
    })
    await client.get('/me')
    return capturedHeaders['authorization'] === 'Bearer my-token'
  })

  // S4: Basic auth adds Authorization header with base64
  await test('S4: basic auth adds base64 Authorization header', async () => {
    let capturedHeaders: Record<string, string> = {}
    const mockFetch = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedHeaders = Object.fromEntries(new Headers(init?.headers).entries())
      return new Response('{}', {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({
      fetch: mockFetch,
      auth: { type: 'basic', username: 'user', password: 'pass' },
      retryOptions: { maxAttempts: 1 },
    })
    await client.get('/me')
    const expected = `Basic ${btoa('user:pass')}`
    return capturedHeaders['authorization'] === expected
  })

  // S5: Api-key auth adds custom header
  await test('S5: api-key auth adds custom header', async () => {
    let capturedHeaders: Record<string, string> = {}
    const mockFetch = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedHeaders = Object.fromEntries(new Headers(init?.headers).entries())
      return new Response('{}', {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({
      fetch: mockFetch,
      auth: { type: 'api-key', header: 'X-Api-Key', key: 'secret' },
      retryOptions: { maxAttempts: 1 },
    })
    await client.get('/data')
    return capturedHeaders['x-api-key'] === 'secret'
  })

  // S6: URL joining handles base URL + path
  await test('S6: URL joining concatenates baseUrl and path correctly', async () => {
    let capturedUrl = ''
    const mockFetch = async (url: string): Promise<Response> => {
      capturedUrl = url
      return new Response('{}', {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({
      baseUrl: 'https://api.example.com/v1/',
      fetch: mockFetch,
      retryOptions: { maxAttempts: 1 },
    })
    await client.get('/users')
    return capturedUrl === 'https://api.example.com/v1/users'
  })

  // S7: Query params are encoded in the URL
  await test('S7: query params are encoded and appended to URL', async () => {
    let capturedUrl = ''
    const mockFetch = async (url: string): Promise<Response> => {
      capturedUrl = url
      return new Response('{}', {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({ fetch: mockFetch, retryOptions: { maxAttempts: 1 } })
    await client.get('/search', { q: 'hello world', page: 2 })
    return capturedUrl.includes('q=hello%20world') && capturedUrl.includes('page=2')
  })

  // S8: 4xx returns Err result (no retry)
  await test('S8: 4xx response returns Err without retrying', async () => {
    let callCount = 0
    const mockFetch = async (): Promise<Response> => {
      callCount++
      return new Response(JSON.stringify({ message: 'Not found' }), {
        status: 404,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({
      fetch: mockFetch,
      retryOptions: { maxAttempts: 3, delayMs: 0 },
    })
    const result = await client.get('/missing')
    return result.kind === 'err' && result.error.status === 404 && callCount === 1
  })

  // S9: 5xx triggers retries
  await test('S9: 5xx response is retried (eventually returns Ok on recovery)', async () => {
    let callCount = 0
    const mockFetch = async (): Promise<Response> => {
      callCount++
      if (callCount < 3) {
        return new Response(JSON.stringify({ error: 'server error' }), {
          status: 500,
          headers: new Headers({ 'content-type': 'application/json' }),
        })
      }
      return new Response(JSON.stringify({ data: 'ok' }), {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({
      fetch: mockFetch,
      retryOptions: { maxAttempts: 3, delayMs: 0 },
    })
    const result = await client.get('/flaky')
    return result.kind === 'ok' && callCount === 3
  })

  // S10: Circuit breaker opens after failureThreshold failures
  await test('S10: circuit breaker opens after consecutive failures', async () => {
    let callCount = 0
    const mockFetch = async (): Promise<Response> => {
      callCount++
      return new Response('{}', {
        status: 500,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({
      fetch: mockFetch,
      circuitBreaker: { failureThreshold: 2, resetTimeMs: 60_000 },
      retryOptions: { maxAttempts: 1, delayMs: 0 },
    })
    // First two requests fail and trip the breaker
    await client.get('/a')
    await client.get('/b')
    // Third request should be rejected immediately by circuit breaker
    const result = await client.get('/c')
    return result.kind === 'err' && result.error.code === 'CIRCUIT_OPEN'
  })

  // S11: clone() inherits options from parent
  await test('S11: clone() inherits baseUrl and auth from parent', async () => {
    let capturedUrl = ''
    let capturedHeaders: Record<string, string> = {}
    const mockFetch = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedUrl = url
      capturedHeaders = Object.fromEntries(new Headers(init?.headers).entries())
      return new Response('{}', {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const parent = createApiClient({
      baseUrl: 'https://api.example.com',
      auth: { type: 'bearer', token: 'tok' },
      fetch: mockFetch,
      retryOptions: { maxAttempts: 1 },
    })
    const child = parent.clone({ headers: { 'X-Tenant': 'acme' } })
    await child.get('/resource')
    return (
      capturedUrl === 'https://api.example.com/resource' &&
      capturedHeaders['authorization'] === 'Bearer tok' &&
      capturedHeaders['x-tenant'] === 'acme'
    )
  })

  // S12: use() adds request middleware
  await test('S12: use() adds request middleware that modifies headers', async () => {
    let capturedHeaders: Record<string, string> = {}
    const mockFetch = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedHeaders = Object.fromEntries(new Headers(init?.headers).entries())
      return new Response('{}', {
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
      })
    }
    const client = createApiClient({ fetch: mockFetch, retryOptions: { maxAttempts: 1 } })
    const clientWithMw = client.use({
      request: (ctx) => ({ ...ctx, headers: { ...ctx.headers, 'X-Request-Id': 'req-123' } }),
    })
    await clientWithMw.get('/data')
    return capturedHeaders['x-request-id'] === 'req-123'
  })

  // S13: use() adds response middleware
  await test('S13: use() adds response middleware (mutation tracking)', async () => {
    const log: number[] = []
    const mockFetch = async (): Promise<Response> =>
      new Response('{"x":1}', { status: 200, headers: new Headers({ 'content-type': 'application/json' }) })
    const client = createApiClient({ fetch: mockFetch, retryOptions: { maxAttempts: 1 } })
    const withMw = client.use({
      response: (ctx) => {
        log.push(ctx.status)
        return ctx
      },
    })
    await withMw.get('/x')
    return log.length === 1 && log[0] === 200
  })

  // S14: use() returns a NEW client (immutability)
  await test('S14: use() returns new client — original is unchanged', async () => {
    const log: string[] = []
    const mockFetch = async (): Promise<Response> =>
      new Response('{}', { status: 200, headers: new Headers({ 'content-type': 'application/json' }) })
    const base = createApiClient({ fetch: mockFetch, retryOptions: { maxAttempts: 1 } })
    const withMw = base.use({ request: (ctx) => { log.push('mw'); return ctx } })
    await base.get('/x')   // base should NOT run middleware
    await withMw.get('/x') // withMw should run middleware
    return log.length === 1 && log[0] === 'mw'
  })

  // S15: DELETE method works
  await test('S15: delete() sends DELETE method', async () => {
    let capturedMethod = ''
    const mockFetch = async (url: string, init?: RequestInit): Promise<Response> => {
      capturedMethod = init?.method ?? ''
      return new Response('null', { status: 204, headers: new Headers({ 'content-type': 'application/json' }) })
    }
    const client = createApiClient({ fetch: mockFetch, retryOptions: { maxAttempts: 1 } })
    await client.delete('/items/42')
    return capturedMethod === 'DELETE'
  })

  // Found while writing the api-client's rules (29 Nov 2026, BUGS rows 236-243).
  const serving = (answers: string[]) => {
    const seen: string[] = []
    const fetch = async (u: string): Promise<Response> => {
      seen.push(u)
      const a = answers.shift() ?? 'o'
      if (a === 'n') throw new TypeError('fetch failed')
      if (a === 't') return new Promise<Response>(() => {})
      const status = { o: 200, c: 404, s: 503 }[a as 'o' | 'c' | 's']
      return new Response(JSON.stringify({ v: 1 }), { status, headers: { 'content-type': 'application/json' } })
    }
    return { fetch, seen }
  }

  await test('after the last try a 5xx is still an HTTP_ERROR with its status', async () => {
    const { fetch } = serving(['s', 's'])
    const r = await apiClient('http://svc', { fetch, retryOptions: { maxAttempts: 2, delayMs: 0 } }).get('/x')
    return r.kind === 'err' && r.error.code === 'HTTP_ERROR' && r.error.status === 503
  })

  await test('a timeout is tried again, and counts for the breaker', async () => {
    const a = serving(['t', 'o'])
    const r = await apiClient('http://svc', { fetch: a.fetch, timeoutMs: 5, retryOptions: { maxAttempts: 2, delayMs: 0 } }).get('/x')
    const b = serving(['t', 'o'])
    const c = apiClient('http://svc', { fetch: b.fetch, timeoutMs: 5, circuitBreaker: { failureThreshold: 1, resetTimeMs: 1e9 } })
    await c.get('/x')
    const after = await c.get('/x')
    return r.kind === 'ok' && a.seen.length === 2 && after.kind === 'err' && after.error.code === 'CIRCUIT_OPEN'
  })

  await test('slashes and query characters as in Python and Go', async () => {
    const { fetch, seen } = serving(['o'])
    await apiClient('http://svc//', { fetch }).get('//x', { q: "a b!'()*" })
    return seen[0] === 'http://svc/x?q=a%20b%21%27%28%29%2A'
  })

  await test('a redirect to another host does not take the API key along (25 Dec 2026)', async () => {
    const got: Record<string, IncomingHttpHeaders> = {}
    const server = createServer((req, res) => {
      const { port } = server.address() as AddressInfo
      const to = ({ '/away': `http://localhost:${port}/collect`, '/moved': '/here' } as Record<string, string>)[req.url!]
      if (to) { res.writeHead(302, { location: to }); res.end(); return }
      got[req.url!] = req.headers
      res.writeHead(200, { 'content-type': 'application/json' }); res.end('{"ok":true}')
    })
    await new Promise<void>((done) => server.listen(0, '127.0.0.1', done))
    try {
      const { port } = server.address() as AddressInfo
      const client = apiClient(`http://127.0.0.1:${port}`, { auth: { type: 'api-key', header: 'X-API-Key', key: 'my-key' } })
      const away = await client.get('/away')
      const moved = await client.get('/moved')
      return away.kind === 'ok' && moved.kind === 'ok' &&
        got['/collect']['x-api-key'] === undefined && got['/here']['x-api-key'] === 'my-key'
    } finally { server.closeAllConnections(); server.close() }
  })

  await test('the time limit covers the body too, with and without a breaker (25 Dec 2026)', async () => {
    let ended = 0
    const fetch = async (_u: string, init?: RequestInit): Promise<Response> => {
      init?.signal?.addEventListener('abort', () => { ended++ })
      return new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode('{"a":')) } }), // and then nothing
        { status: 200, headers: { 'content-type': 'application/json' } })
    }
    const late = new Promise<'still waiting'>((done) => setTimeout(() => done('still waiting'), 500))
    const plain = await Promise.race([apiClient('http://svc', { fetch, timeoutMs: 20 }).get('/x'), late])
    const guarded = apiClient('http://svc', { fetch, timeoutMs: 20, circuitBreaker: { failureThreshold: 1, resetTimeMs: 1e9 } })
    const first = await Promise.race([guarded.get('/x'), late])
    if (plain === 'still waiting' || first === 'still waiting') return false
    const second = await guarded.get('/x')
    return plain.kind === 'err' && plain.error.code === 'TIMEOUT' && first.kind === 'err' && first.error.code === 'TIMEOUT' &&
      second.kind === 'err' && second.error.code === 'CIRCUIT_OPEN' && ended === 2
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`api-client: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
