import { createServer, type IncomingMessage } from 'http'
import type { AddressInfo } from 'net'
import { createFetcher, fetcher as webFetcher, mapResponse, fallback, FetcherError, type FetcherResponse } from './index'
import { TimeoutError } from '../../level-1/timeout/index'
import { ok as okResult, err as errResult } from '../result/index'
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

  // Rules proved in Lean (fetcher section of proofs/lean/Uncode/Level2.lean, built on the level 1
  // retry and timeout proofs), about a model. This code is tested against them.
  const good: FetcherResponse = { status: 200, headers: {}, data: 'ok', ok: true }
  const wait = (ms: number) => new Promise<void>(r => setTimeout(r, ms))
  /** A fake network: attempt i (from 1) takes plan[i-1].ms and then gives plan[i-1].status. */
  const network = (plan: Array<{ ms?: number; status?: number; throws?: unknown }>) => {
    const log = { sent: 0 }
    const fn = async (): Promise<FetcherResponse> => {
      const step = plan[Math.min(log.sent, plan.length - 1)]
      log.sent++
      if (step.ms) await wait(step.ms)
      if (step.throws !== undefined) throw step.throws
      const status = step.status ?? 200
      return { status, headers: {}, data: `attempt ${log.sent}`, ok: status < 400 }
    }
    return { fn, log }
  }
  const quick = { maxAttempts: 4, delayMs: 1, backoff: 'fixed' } as any

  await test('rule: a first attempt that succeeds is the answer, and no other attempt is made', async () => {
    const n = network([{ status: 200 }, { status: 500 }])
    const r = await createFetcher(n.fn)('http://x', { retry: quick })
    return isOk(r) && unwrap(r).data === 'attempt 1' && n.log.sent === 1
  })

  await test('rule: never more attempts than the limit, and the error is the last attempt\'s own', async () => {
    const n = network([{ status: 500 }, { status: 502 }, { status: 503 }, { status: 504 }, { status: 200 }])
    const r = await createFetcher(n.fn)('http://x', { retry: quick })
    return isErr(r) && n.log.sent === 4 && unwrapErr(r).status === 504
  })

  await test('rule: without retry a fetch is its single attempt', async () => {
    const n = network([{ status: 500 }, { status: 200 }])
    const r = await createFetcher(n.fn)('http://x')
    return isErr(r) && n.log.sent === 1 && unwrapErr(r).status === 500
  })

  await test('rule: the fallback is not used on success; after failure it gets the last error and decides', async () => {
    let seen: FetcherError | null = null; let calls = 0
    const fallbackFn = (e: FetcherError) => { calls++; seen = e; return { ...good, data: 'from fallback' } }
    const fine = await createFetcher(network([{ status: 200 }]).fn)('http://x', { fallbackFn })
    const callsAfterSuccess = calls
    const rescued = await createFetcher(network([{ status: 500 }, { status: 503 }]).fn)('http://x', { retry: { ...quick, maxAttempts: 2 }, fallbackFn })
    const failedToo = await createFetcher(network([{ status: 500 }]).fn)('http://x', { fallbackFn: () => { throw new Error('also down') } })
    return isOk(fine) && callsAfterSuccess === 0
      && isOk(rescued) && unwrap(rescued).data === 'from fallback' && (seen as FetcherError | null)?.status === 503
      && isErr(failedToo)
  })

  await test('rule: fallback(first, second) does not start the second unless the first failed', async () => {
    let started = 0
    const second = async () => { started++; return okResult(2) }
    const a = await fallback(async () => okResult(1), second)
    const b = await fallback(async () => errResult('down') as any, second)
    return isOk(a) && unwrap(a) === 1 && isOk(b) && unwrap(b) === 2 && started === 1
  })

  await test('rule: one limit over the whole chain: slow first attempt then a good one still times out', async () => {
    const n = network([{ ms: 80, status: 500 }, { status: 200 }])
    const r = await createFetcher(n.fn)('http://x', { timeout: 30, retry: quick })
    const sentAtAnswer = n.log.sent
    await wait(120)
    return isErr(r) && unwrapErr(r).message === 'Request timed out' && sentAtAnswer === 1 && n.log.sent === 1
  })

  await test('rule: a chain that finishes inside the whole-chain limit gives what it would have given without it', async () => {
    const withLimit = await createFetcher(network([{ status: 500 }, { status: 200 }]).fn)('http://x', { timeout: 2000, retry: quick })
    const without = await createFetcher(network([{ status: 500 }, { status: 200 }]).fn)('http://x', { retry: quick })
    const failing = await createFetcher(network([{ status: 500 }]).fn)('http://x', { timeout: 2000, retry: { ...quick, maxAttempts: 2 } })
    return isOk(withLimit) && isOk(without) && unwrap(withLimit).data === unwrap(without).data
      && isErr(failing) && unwrapErr(failing).status === 500
  })

  await test('rule: a limit per attempt (scenario S10): slow first attempt, quick good second, the fetch succeeds', async () => {
    const n = network([{ ms: 200, status: 200 }, { status: 200 }])
    const r = await createFetcher(n.fn)('http://x', { attemptTimeout: 30, retry: quick })
    return isOk(r) && unwrap(r).data === 'attempt 2' && n.log.sent === 2
  })

  await test('rule: an error the request layer raised itself is not reported as this fetcher\'s limit', async () => {
    const own = new (TimeoutError as any)('upstream gateway timed out', 1)
    const r = await createFetcher(async () => { throw own })('http://x', { timeout: 5000 })
    return isErr(r) && unwrapErr(r).message === 'Fetch failed' && unwrapErr(r).cause === own
  })

  // Fault found on 25 Dec 2026 by scripts/fetcher_diff.py: with `attemptTimeout` set, a TimeoutError the
  // request raised itself came out as "Attempt timed out", although the attempt was in time
  await test('rule: a limit per attempt does not rename a TimeoutError of the request itself; a passed limit is still named', async () => {
    const own = new TimeoutError('upstream gateway timed out')
    const raised = await createFetcher(async () => { throw own })('http://x', { attemptTimeout: 5000 })
    const slowThenOwn = network([{ ms: 200 }, { throws: own }])
    const last = await createFetcher(slowThenOwn.fn)('http://x', { attemptTimeout: 30, retry: { ...quick, maxAttempts: 2 } })
    const slow = await createFetcher(network([{ ms: 200 }]).fn)('http://x', { attemptTimeout: 30 })
    return isErr(raised) && unwrapErr(raised).message === 'Fetch failed' && unwrapErr(raised).cause === own
      && isErr(last) && unwrapErr(last).message === 'Fetch failed' && unwrapErr(last).cause === own && slowThenOwn.log.sent === 2
      && isErr(slow) && unwrapErr(slow).message === 'Attempt timed out'
  })

  await test('rule: an error thrown by onRetry or shouldRetry after a cut attempt is not called a passed limit', async () => {
    const own = new Error('hook broke')
    const boom = () => { throw own }
    const told = await createFetcher(network([{ ms: 200 }]).fn)('http://x', { attemptTimeout: 30, retry: { ...quick, onRetry: boom } })
    const asked = await createFetcher(network([{ ms: 200 }]).fn)('http://x', { attemptTimeout: 30, retry: { ...quick, shouldRetry: boom } })
    return [told, asked].every((r) => isErr(r) && unwrapErr(r).message === 'Fetch failed' && unwrapErr(r).cause === own)
  })

  await test('a redirect to another host does not take an API key along, and a POST becomes a GET as in fetch (25 Dec 2026)', async () => {
    const got: Record<string, IncomingMessage> = {}
    const server = createServer((req, res) => {
      const { port } = server.address() as AddressInfo
      const to = ({ '/away': `http://localhost:${port}/collect`, '/moved': '/here' } as Record<string, string>)[req.url!]
      if (to) { res.writeHead(302, { location: to }); res.end(); return }
      got[req.url!] = req
      res.writeHead(200, { 'content-type': 'application/json' }); res.end('{"ok":true}')
    })
    await new Promise<void>((done) => server.listen(0, '127.0.0.1', done))
    try {
      const { port } = server.address() as AddressInfo
      const headers = { 'X-API-Key': 'my-key', Authorization: 'my-token', 'Content-Type': 'application/json' }
      for (const path of ['/away', '/moved']) {
        if (isErr(await webFetcher(`http://127.0.0.1:${port}${path}`, { method: 'POST', body: { a: 1 }, headers }))) return false
      }
      const away = got['/collect'], moved = got['/here']
      return away.headers['x-api-key'] === undefined && away.headers.authorization === undefined &&
        moved.headers['x-api-key'] === 'my-key' && moved.headers.authorization === 'my-token' &&
        moved.method === 'GET' && moved.headers['content-type'] === undefined
    } finally { server.closeAllConnections(); server.close() }
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`fetcher: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
