/**
 * api-gateway --- Level 4 test suite
 */

import { apiGateway, RateLimiter, type GatewayRequest, type GatewayResponse, type Gateway } from './api-gateway'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      console.log(`  \u2713 ${name}`)
      passed++
    } else {
      console.error(`  \u2717 ${name} --- returned false`)
      failed++
    }
  } catch (e) {
    console.error(`  \u2717 ${name} --- threw: ${e}`)
    failed++
  }
}

function makeReq(overrides: Partial<GatewayRequest> = {}): GatewayRequest {
  return {
    method: 'GET',
    path: '/',
    headers: {},
    ...overrides,
  }
}

async function run() {
  console.log('\napi-gateway --- Level 4\n')

  // ---- Lifecycle ----

  await test('starts and stops without error', async () => {
    const gw = apiGateway()
    await gw.start()
    const s = gw.status()
    await gw.stop()
    return s.state === 'running'
  })

  await test('status reflects running state after start', async () => {
    const gw = apiGateway()
    await gw.start()
    const s = gw.status()
    await gw.stop()
    return s.state === 'running' && s.uptime >= 0 && s.requests === 0
  })

  await test('status reflects stopped state after stop', async () => {
    const gw = apiGateway()
    await gw.start()
    await gw.stop()
    const s = gw.status()
    return s.state === 'stopped'
  })

  // ---- Routing ----

  await test('routes GET request to registered handler', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/users', handler: () => ({ status: 200, headers: {}, body: ['alice', 'bob'] }) },
      ],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ method: 'GET', path: '/users' }))
    await gw.stop()
    return resp.status === 200 && Array.isArray(resp.body)
  })

  await test('routes POST request', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'POST', path: '/users', handler: (req) => ({ status: 201, headers: {}, body: { created: true, data: req.body } }) },
      ],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ method: 'POST', path: '/users', body: { name: 'alice' } }))
    await gw.stop()
    return resp.status === 201 && (resp.body as any).created === true
  })

  await test('returns 404 for unmatched route', async () => {
    const gw = apiGateway()
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/nonexistent' }))
    await gw.stop()
    return resp.status === 404
  })

  await test('path params extracted and passed to handler', async () => {
    let capturedParams: Record<string, string> = {}
    const gw = apiGateway({
      routes: [
        {
          method: 'GET',
          path: '/users/:id',
          handler: (req) => {
            capturedParams = req.params || {}
            return { status: 200, headers: {}, body: { id: capturedParams['id'] } }
          },
        },
      ],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/users/42' }))
    await gw.stop()
    return resp.status === 200 && capturedParams['id'] === '42'
  })

  await test('route() adds routes dynamically', async () => {
    const gw = apiGateway()
    gw.route('GET', '/dynamic', () => ({ status: 200, headers: {}, body: 'dynamic' }))
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/dynamic' }))
    await gw.stop()
    return resp.status === 200 && resp.body === 'dynamic'
  })

  // ---- Health endpoint ----

  await test('/health returns gateway status', async () => {
    const gw = apiGateway()
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/health' }))
    await gw.stop()
    return resp.status === 200 && (resp.body as any).status === 'ok' && typeof (resp.body as any).uptime === 'number'
  })

  // ---- CORS ----

  await test('CORS headers added for allowed origins', async () => {
    const gw = apiGateway({
      cors: { allowOrigins: ['http://example.com'], allowMethods: ['GET', 'POST'], allowHeaders: ['Content-Type'] },
      routes: [{ method: 'GET', path: '/data', handler: () => ({ status: 200, headers: {}, body: 'ok' }) }],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/data', headers: { origin: 'http://example.com' } }))
    await gw.stop()
    return resp.headers['Access-Control-Allow-Origin'] === 'http://example.com'
      && resp.headers['Access-Control-Allow-Methods'] === 'GET, POST'
  })

  await test('CORS wildcard origin', async () => {
    const gw = apiGateway({
      cors: { allowOrigins: ['*'] },
      routes: [{ method: 'GET', path: '/data', handler: () => ({ status: 200, headers: {}, body: 'ok' }) }],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/data', headers: { origin: 'http://any.com' } }))
    await gw.stop()
    return resp.headers['Access-Control-Allow-Origin'] === '*'
  })

  await test('OPTIONS preflight returns 204', async () => {
    const gw = apiGateway({
      cors: { allowOrigins: ['*'], allowMethods: ['GET', 'POST'] },
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ method: 'OPTIONS', path: '/anything', headers: { origin: 'http://x.com' } }))
    await gw.stop()
    return resp.status === 204
  })

  // ---- Auth ----

  await test('auth middleware rejects unauthenticated requests', async () => {
    const gw = apiGateway({
      auth: { validate: (req) => req.headers['authorization'] === 'Bearer secret' },
      routes: [{ method: 'GET', path: '/protected', handler: () => ({ status: 200, headers: {}, body: 'secret data' }) }],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/protected' }))
    await gw.stop()
    return resp.status === 401
  })

  await test('auth middleware allows authenticated requests', async () => {
    const gw = apiGateway({
      auth: { validate: (req) => req.headers['authorization'] === 'Bearer secret' },
      routes: [{ method: 'GET', path: '/protected', handler: () => ({ status: 200, headers: {}, body: 'secret data' }) }],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/protected', headers: { authorization: 'Bearer secret' } }))
    await gw.stop()
    return resp.status === 200 && resp.body === 'secret data'
  })

  await test('auth skipped for /health endpoint', async () => {
    const gw = apiGateway({
      auth: { validate: () => false }, // always reject
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/health' }))
    await gw.stop()
    return resp.status === 200
  })

  // ---- Rate limiting ----

  await test('rate limiter returns 429 when exceeded', async () => {
    const gw = apiGateway({
      rateLimit: { windowMs: 10000, max: 3 },
      routes: [{ method: 'GET', path: '/api', handler: () => ({ status: 200, headers: {}, body: 'ok' }) }],
    })
    await gw.start()

    const req = makeReq({ path: '/api', clientId: 'client-1' })
    await gw.handleRequest(req) // 1
    await gw.handleRequest(req) // 2
    await gw.handleRequest(req) // 3
    const resp = await gw.handleRequest(req) // 4 -- should be limited
    await gw.stop()
    return resp.status === 429
  })

  // Decision 7, 30 Nov 2026: who is asking is what the host says, not what the request says.
  await test('a request cannot choose its own rate limit bucket', async () => {
    const gw = apiGateway({
      rateLimit: { windowMs: 10000, max: 2 },
      routes: [{ method: 'GET', path: '/api', handler: () => ({ status: 200, headers: {}, body: 'ok' }) }],
    })
    await gw.start()
    const codes: number[] = []
    for (let i = 0; i < 4; i++) {
      const req = makeReq({ path: '/api', headers: { 'x-client-id': `made-up-${i}` } })
      delete (req as { clientId?: string }).clientId
      codes.push((await gw.handleRequest(req)).status)
    }
    await gw.stop()
    return codes.join() === '200,200,429,429'
  })

  // 6 Dec 2026 (Lean: gateway_refused_logins_are_limited): the limiter came after auth, so a client
  // could try credentials at any rate.
  await test('refused credentials are rate limited', async () => {
    let tried = 0
    const gw = apiGateway({
      rateLimit: { windowMs: 10000, max: 3 },
      auth: { validate: () => { tried++; return false } },
      routes: [{ method: 'GET', path: '/api', handler: () => ({ status: 200, headers: {}, body: 'ok' }) }],
    } as any)
    await gw.start()
    const codes: number[] = []
    for (let i = 0; i < 8; i++) codes.push((await gw.handleRequest(makeReq({ path: '/api', clientId: 'c1', headers: { authorization: `guess-${i}` } }))).status)
    await gw.stop()
    return codes.join() === '401,401,401,429,429,429,429,429' && tried === 3
  })

  await test('rate limiter isolates clients', async () => {
    const gw = apiGateway({
      rateLimit: { windowMs: 10000, max: 2 },
      routes: [{ method: 'GET', path: '/api', handler: () => ({ status: 200, headers: {}, body: 'ok' }) }],
    })
    await gw.start()

    // Client 1 uses both requests
    await gw.handleRequest(makeReq({ path: '/api', clientId: 'c1' }))
    await gw.handleRequest(makeReq({ path: '/api', clientId: 'c1' }))

    // Client 2 should still be able to request
    const resp = await gw.handleRequest(makeReq({ path: '/api', clientId: 'c2' }))
    await gw.stop()
    return resp.status === 200
  })

  // ---- Response caching ----

  await test('GET responses cached by path', async () => {
    let callCount = 0
    const gw = apiGateway({
      cacheTtlMs: 5000,
      routes: [
        {
          method: 'GET',
          path: '/cached',
          handler: () => {
            callCount++
            return { status: 200, headers: {}, body: { count: callCount } }
          },
        },
      ],
    })
    await gw.start()
    const resp1 = await gw.handleRequest(makeReq({ path: '/cached' }))
    const resp2 = await gw.handleRequest(makeReq({ path: '/cached' }))
    await gw.stop()
    return resp1.status === 200 && resp2.status === 200 && callCount === 1
      && (resp1.body as any).count === 1 && (resp2.body as any).count === 1
  })

  // 6 Dec 2026: only the authorization and cookie headers told callers apart, so a caller named by an
  // x-api-key header was served the first caller's answer and its cookie.
  await test('the cache never gives one caller\'s answer to another', async () => {
    const gw = apiGateway({
      cacheTtlMs: 60000,
      routes: [
        { method: 'GET', path: '/me', handler: (r) => ({ status: 200, headers: {}, body: r.headers['x-api-key'] }) },
        { method: 'GET', path: '/login', handler: (r) => ({ status: 200, headers: { 'Set-Cookie': 'sid=' + r.headers['x-api-key'] }, body: 'in' }) },
      ],
    })
    await gw.start()
    const get = (path: string, key: string, extra: Record<string, string> = {}) =>
      gw.handleRequest(makeReq({ path, headers: { 'x-api-key': key, ...extra } }))
    const alice = await get('/me', 'alice'), bob = await get('/me', 'bob'), aliceAgain = await get('/me', 'alice')
    await get('/login', 'alice')
    const login2 = await get('/login', 'alice')
    await gw.stop()
    return alice.body === 'alice' && bob.body === 'bob' && aliceAgain.headers['X-Cache'] === 'HIT' && login2.headers['X-Cache'] !== 'HIT'
  })

  await test('cacheVaryHeaders narrows what tells callers apart', async () => {
    const gw = apiGateway({
      cacheTtlMs: 60000, cacheVaryHeaders: ['x-api-key'],
      routes: [{ method: 'GET', path: '/me', handler: (r) => ({ status: 200, headers: {}, body: r.headers['x-api-key'] }) }],
    })
    await gw.start()
    const a = await gw.handleRequest(makeReq({ path: '/me', headers: { 'x-api-key': 'alice', 'user-agent': 'one' } }))
    const b = await gw.handleRequest(makeReq({ path: '/me', headers: { 'x-api-key': 'alice', 'user-agent': 'two' } }))
    const c = await gw.handleRequest(makeReq({ path: '/me', headers: { 'x-api-key': 'bob', 'user-agent': 'one' } }))
    await gw.stop()
    return a.body === 'alice' && b.headers['X-Cache'] === 'HIT' && c.body === 'bob'
  })

  await test('POST requests not cached', async () => {
    let callCount = 0
    const gw = apiGateway({
      cacheTtlMs: 5000,
      routes: [
        {
          method: 'POST',
          path: '/submit',
          handler: () => {
            callCount++
            return { status: 200, headers: {}, body: { count: callCount } }
          },
        },
      ],
    })
    await gw.start()
    await gw.handleRequest(makeReq({ method: 'POST', path: '/submit' }))
    await gw.handleRequest(makeReq({ method: 'POST', path: '/submit' }))
    await gw.stop()
    return callCount === 2
  })

  // ---- Error handling ----

  await test('handler error returns 500 with safe message', async () => {
    const gw = apiGateway({
      routes: [
        {
          method: 'GET',
          path: '/boom',
          handler: () => { throw new Error('database exploded') },
        },
      ],
    })
    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/boom' }))
    await gw.stop()
    return resp.status === 500 && (resp.body as any).error === 'Internal server error'
  })

  await test('error count incremented on handler error', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/boom', handler: () => { throw new Error('fail') } },
      ],
    })
    await gw.start()
    await gw.handleRequest(makeReq({ path: '/boom' }))
    const s = gw.status()
    await gw.stop()
    return s.errors === 1
  })

  // ---- Events ----

  await test('emits request and response events', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/test', handler: () => ({ status: 200, headers: {}, body: 'ok' }) },
      ],
    })

    let requestReceived = false
    let responseReceived = false

    gw.on('request', () => { requestReceived = true })
    gw.on('response', (data) => { responseReceived = data.durationMs >= 0 })

    await gw.start()
    await gw.handleRequest(makeReq({ path: '/test' }))
    await gw.stop()

    return requestReceived && responseReceived
  })

  await test('emits error event on handler failure', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/fail', handler: () => { throw new Error('oops') } },
      ],
    })

    let errorCaught = false
    gw.on('error', (data) => { errorCaught = data.error.message === 'oops' })

    await gw.start()
    await gw.handleRequest(makeReq({ path: '/fail' }))
    await gw.stop()

    return errorCaught
  })

  await test('emits start and stop events', async () => {
    const gw = apiGateway()
    let started = false
    let stopped = false
    gw.on('start', () => { started = true })
    gw.on('stop', () => { stopped = true })
    await gw.start()
    await gw.stop()
    return started && stopped
  })

  // ---- Custom middleware ----

  await test('custom middleware via use()', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/mw', handler: () => ({ status: 200, headers: {}, body: 'ok' }) },
      ],
    })

    gw.use(async (input, next) => {
      const resp = await next(input)
      return { ...resp, headers: { ...resp.headers, 'X-Custom': 'added' } }
    })

    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/mw' }))
    await gw.stop()

    return resp.headers['X-Custom'] === 'added'
  })

  await test('custom middleware can short-circuit', async () => {
    let handlerCalled = false
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/blocked', handler: () => { handlerCalled = true; return { status: 200, headers: {}, body: 'ok' } } },
      ],
    })

    gw.use(async (_input, _next) => {
      return { status: 403, headers: {}, body: 'blocked by middleware' }
    })

    await gw.start()
    const resp = await gw.handleRequest(makeReq({ path: '/blocked' }))
    await gw.stop()

    return resp.status === 403 && !handlerCalled
  })

  // ---- Service unavailable when not running ----

  await test('returns 503 when gateway not started', async () => {
    const gw = apiGateway({
      routes: [{ method: 'GET', path: '/test', handler: () => ({ status: 200, headers: {}, body: 'ok' }) }],
    })
    const resp = await gw.handleRequest(makeReq({ path: '/test' }))
    return resp.status === 503
  })

  // ---- Request counter ----

  await test('request counter increments', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/count', handler: () => ({ status: 200, headers: {}, body: 'ok' }) },
      ],
    })
    await gw.start()
    await gw.handleRequest(makeReq({ path: '/count' }))
    await gw.handleRequest(makeReq({ path: '/count' }))
    await gw.handleRequest(makeReq({ path: '/count' }))
    const s = gw.status()
    await gw.stop()
    return s.requests === 3
  })

  // ---- Multiple methods on same path ----

  await test('different methods on same path route independently', async () => {
    const gw = apiGateway({
      routes: [
        { method: 'GET', path: '/items', handler: () => ({ status: 200, headers: {}, body: 'list' }) },
        { method: 'POST', path: '/items', handler: () => ({ status: 201, headers: {}, body: 'created' }) },
      ],
    })
    await gw.start()
    const getResp = await gw.handleRequest(makeReq({ method: 'GET', path: '/items' }))
    const postResp = await gw.handleRequest(makeReq({ method: 'POST', path: '/items' }))
    await gw.stop()
    return getResp.status === 200 && getResp.body === 'list'
      && postResp.status === 201 && postResp.body === 'created'
  })

  // ---- Summary ----
  // Found while writing the gateway's rules (29 Nov 2026, BUGS rows 276-283).
  await test('a cached page goes only to the same user, and an error is not cached', async () => {
    const g = apiGateway({ cacheTtlMs: 60000, auth: { validate: (r: GatewayRequest) => Boolean(r.headers.authorization) } })
    let n = 0
    g.route('GET', '/me', async (r) => ({ status: 200, headers: {}, body: r.headers.authorization }))
    g.route('GET', '/flaky', async () => { n++; return n === 1 ? { status: 503, headers: {}, body: 'down' } : { status: 200, headers: {}, body: 'up' } })
    await g.start()
    const a = await g.handleRequest({ method: 'GET', path: '/me', headers: { authorization: 'alice' } })
    const b = await g.handleRequest({ method: 'GET', path: '/me', headers: { authorization: 'bob' } })
    await g.handleRequest({ method: 'GET', path: '/flaky', headers: { authorization: 'alice' } })
    const f = await g.handleRequest({ method: 'GET', path: '/flaky', headers: { authorization: 'alice' } })
    await g.stop()
    return a.body === 'alice' && b.body === 'bob' && f.status === 200
  })

  // Added 29 Nov 2026: a client was kept for ever once seen, so a stream of new clients grew the
  // rate limiter without end.
  await test('rate limiter: clients with nothing left in the window are dropped', () => {
    let now = 0
    const rl = new RateLimiter({ windowMs: 1000, max: 5 }, () => now)
    for (let i = 0; i < 5000; i++) rl.check(`client-${i}`)
    now = 5000
    for (let i = 0; i < 1100; i++) rl.check('steady')
    const size = (rl as unknown as { clients: Map<string, unknown> }).clients.size
    return size <= 2
  })

  console.log(`\n  ${passed} passed, ${failed} failed\n`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch((e) => {
  console.error('Fatal:', e)
  process.exit(1)
})
