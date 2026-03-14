import { createFetcher, mapResponse, FetcherError, type FetcherResponse } from './index'
import { isOk, isErr, unwrap, unwrapErr } from '../result/index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else     { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

// Helper to create mock request functions
function mockRequestFn(response: FetcherResponse): (url: string, init: any) => Promise<FetcherResponse> {
  return async (_url: string, _init: any) => response
}

function failingRequestFn(error: unknown): (url: string, init: any) => Promise<FetcherResponse> {
  return async () => { throw error }
}

async function run() {
  // S1: Successful GET request returns Ok result
  await test('S1: successful request returns Ok', async () => {
    const fetcher = createFetcher(mockRequestFn({ status: 200, headers: {}, data: { id: 1 }, ok: true }))
    const result = await fetcher('/api/users/1')
    return isOk(result) && unwrap(result).status === 200 && (unwrap(result).data as any).id === 1
  })

  // S2: Non-ok response returns Err with FetcherError
  await test('S2: non-ok response returns Err', async () => {
    const fetcher = createFetcher(mockRequestFn({ status: 404, headers: {}, data: 'Not Found', ok: false }))
    const result = await fetcher('/api/missing')
    return isErr(result) && unwrapErr(result) instanceof FetcherError && unwrapErr(result).status === 404
  })

  // S3: Request function that throws returns Err
  await test('S3: request fn throwing returns Err', async () => {
    const fetcher = createFetcher(failingRequestFn(new Error('network error')))
    const result = await fetcher('/api/fail')
    return isErr(result) && unwrapErr(result) instanceof FetcherError
  })

  // S4: Custom headers are passed through
  await test('S4: custom headers passed to requestFn', async () => {
    let capturedHeaders: Record<string, string> = {}
    const fetcher = createFetcher(
      async (_url, init) => { capturedHeaders = init.headers; return { status: 200, headers: {}, data: null, ok: true } },
      { headers: { 'Authorization': 'Bearer token' } },
    )
    await fetcher('/api/data')
    return capturedHeaders['Authorization'] === 'Bearer token'
  })

  // S5: Per-request overrides merge with defaults
  await test('S5: per-request headers merge with defaults', async () => {
    let capturedHeaders: Record<string, string> = {}
    const fetcher = createFetcher(
      async (_url, init) => { capturedHeaders = init.headers; return { status: 200, headers: {}, data: null, ok: true } },
      { headers: { 'X-Default': 'yes' } },
    )
    await fetcher('/api/data', { headers: { 'X-Custom': 'override' } })
    return capturedHeaders['X-Default'] === 'yes' && capturedHeaders['X-Custom'] === 'override'
  })

  // S6: Method defaults to GET
  await test('S6: method defaults to GET', async () => {
    let capturedMethod = ''
    const fetcher = createFetcher(
      async (_url, init) => { capturedMethod = init.method; return { status: 200, headers: {}, data: null, ok: true } },
    )
    await fetcher('/api/data')
    return capturedMethod === 'GET'
  })

  // S7: Custom method override
  await test('S7: custom method override', async () => {
    let capturedMethod = ''
    const fetcher = createFetcher(
      async (_url, init) => { capturedMethod = init.method; return { status: 200, headers: {}, data: null, ok: true } },
    )
    await fetcher('/api/data', { method: 'POST' })
    return capturedMethod === 'POST'
  })

  // S8: Object body is JSON-serialized
  await test('S8: object body is JSON-serialized', async () => {
    let capturedBody = ''
    const fetcher = createFetcher(
      async (_url, init) => { capturedBody = init.body ?? ''; return { status: 200, headers: {}, data: null, ok: true } },
    )
    await fetcher('/api/data', { method: 'POST', body: { name: 'test' } })
    return capturedBody === '{"name":"test"}'
  })

  // S9: String body is passed as-is
  await test('S9: string body passed as-is', async () => {
    let capturedBody = ''
    const fetcher = createFetcher(
      async (_url, init) => { capturedBody = init.body ?? ''; return { status: 200, headers: {}, data: null, ok: true } },
    )
    await fetcher('/api/data', { method: 'POST', body: 'raw text' })
    return capturedBody === 'raw text'
  })

  // S10: Retry on failure then succeeds
  await test('S10: retry on failure then succeeds', async () => {
    let attempt = 0
    const fetcher = createFetcher(async () => {
      attempt++
      if (attempt < 3) throw new Error('fail')
      return { status: 200, headers: {}, data: 'ok', ok: true }
    })
    const result = await fetcher('/api/retry', { retry: { maxAttempts: 3, delayMs: 10 } })
    return isOk(result) && unwrap(result).data === 'ok' && attempt === 3
  })

  // S11: All retries exhausted returns Err
  await test('S11: all retries exhausted returns Err', async () => {
    const fetcher = createFetcher(failingRequestFn(new Error('always fails')))
    const result = await fetcher('/api/fail', { retry: { maxAttempts: 2, delayMs: 10 } })
    return isErr(result) && unwrapErr(result) instanceof FetcherError
  })

  // S12: Timeout causes Err
  await test('S12: timeout causes Err', async () => {
    const fetcher = createFetcher(async () => {
      await new Promise(r => setTimeout(r, 500))
      return { status: 200, headers: {}, data: null, ok: true }
    })
    const result = await fetcher('/api/slow', { timeout: 50 })
    return isErr(result) && unwrapErr(result).message === 'Request timed out'
  })

  // S13: mapResponse transforms data in Ok result
  await test('S13: mapResponse transforms Ok data', async () => {
    const fetcher = createFetcher(mockRequestFn({ status: 200, headers: {}, data: 5, ok: true }))
    const result = await fetcher<number>('/api/num')
    const mapped = mapResponse(result, (n) => n * 2)
    return isOk(mapped) && unwrap(mapped).data === 10
  })

  // S14: mapResponse passes through Err unchanged
  await test('S14: mapResponse passes through Err', async () => {
    const fetcher = createFetcher(failingRequestFn(new Error('fail')))
    const result = await fetcher<number>('/api/fail')
    const mapped = mapResponse(result, (n) => n * 2)
    return isErr(mapped)
  })

  // S15: No body means body is undefined in request
  await test('S15: no body means undefined in request', async () => {
    let capturedBody: string | undefined = 'should-be-undefined'
    const fetcher = createFetcher(
      async (_url, init) => { capturedBody = init.body; return { status: 200, headers: {}, data: null, ok: true } },
    )
    await fetcher('/api/data')
    return capturedBody === undefined
  })

  // S16: FetcherError has correct properties
  await test('S16: FetcherError properties', () => {
    const e = new FetcherError('test error', 'cause', 500)
    return e.name === 'FetcherError' && e.message === 'test error' && e.cause === 'cause' && e.status === 500
  })

  // S17: onRetry callback is invoked
  await test('S17: onRetry callback invoked', async () => {
    const retryAttempts: number[] = []
    let attempt = 0
    const fetcher = createFetcher(async () => {
      attempt++
      if (attempt < 3) throw new Error('fail')
      return { status: 200, headers: {}, data: 'ok', ok: true }
    })
    await fetcher('/api/retry', {
      retry: { maxAttempts: 3, delayMs: 10, onRetry: (_e, n) => retryAttempts.push(n) },
    })
    return retryAttempts.length === 2
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`fetcher: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
