/**
 * web-service --- Level 5 test suite
 */

import { webService, type WebService, type WebServiceConfig } from './web-service'
import type { GatewayRequest, GatewayResponse } from '../../level-4/api-gateway/api-gateway'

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

function minimalConfig(overrides: Partial<WebServiceConfig> = {}): WebServiceConfig {
  return {
    name: 'test-service',
    ...overrides,
  }
}

async function run() {
  console.log('\nweb-service --- Level 5\n')

  // ---- Startup / Shutdown ----

  await test('starts and stops without error', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    const s = svc.status()
    await svc.stop()
    return s.state === 'running' && s.name === 'test-service'
  })

  await test('status reflects stopped state before start', () => {
    const svc = webService(minimalConfig())
    return svc.status().state === 'stopped'
  })

  await test('status reflects running state after start', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    const s = svc.status()
    await svc.stop()
    return s.state === 'running' && s.uptime >= 0
  })

  await test('status reflects stopped state after stop', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    await svc.stop()
    return svc.status().state === 'stopped'
  })

  await test('double start is safe', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    await svc.start()
    const s = svc.status()
    await svc.stop()
    return s.state === 'running'
  })

  await test('double stop is safe', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    await svc.stop()
    await svc.stop()
    return svc.status().state === 'stopped'
  })

  // ---- Routing ----

  await test('routes custom endpoints', async () => {
    const svc = webService(minimalConfig({
      routes: [
        {
          method: 'GET', path: '/api/items',
          handler: () => ({ status: 200, headers: {}, body: { items: [1, 2, 3] } }),
        },
      ],
    }))
    await svc.start()
    const res = await svc.gateway.handleRequest(makeReq({ method: 'GET', path: '/api/items' }))
    await svc.stop()
    return res.status === 200 && Array.isArray((res.body as any).items)
  })

  await test('returns 404 for unknown routes', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    const res = await svc.gateway.handleRequest(makeReq({ path: '/unknown' }))
    await svc.stop()
    return res.status === 404
  })

  // ---- Auth integration ----

  await test('auth-protected routes reject unauthenticated requests', async () => {
    const svc = webService(minimalConfig({
      auth: {
        providers: {
          jwt: {
            type: 'jwt',
            secret: 'test-secret-key-12345',
            ttlMs: 60000,
            validateCredentials: (u, p) => u === 'admin' && p === 'pass' ? { userId: 'u1', roles: ['admin'] } : null,
          },
        },
      },
      routes: [
        {
          method: 'GET', path: '/protected',
          handler: () => ({ status: 200, headers: {}, body: { secret: 'data' } }),
          auth: true,
        },
      ],
    }))
    await svc.start()
    // Request without auth header should be rejected by the gateway auth
    const res = await svc.gateway.handleRequest(makeReq({ path: '/protected' }))
    await svc.stop()
    return res.status === 401
  })

  await test('auth-protected routes allow authenticated requests', async () => {
    const svc = webService(minimalConfig({
      auth: {
        providers: {
          jwt: {
            type: 'jwt',
            secret: 'test-secret-key-12345',
            ttlMs: 60000,
            validateCredentials: (u, p) => u === 'admin' && p === 'pass' ? { userId: 'u1', roles: ['admin'] } : null,
          },
        },
      },
      routes: [
        {
          method: 'GET', path: '/protected',
          handler: () => ({ status: 200, headers: {}, body: { secret: 'data' } }),
          auth: true,
        },
      ],
    }))
    await svc.start()
    // Authenticate first
    const authResult = await svc.auth!.authenticate({ provider: 'jwt', username: 'admin', password: 'pass' })
    if (authResult.kind !== 'ok') return false
    const token = authResult.value.token
    const res = await svc.gateway.handleRequest(makeReq({
      path: '/protected',
      headers: { authorization: `Bearer ${token}` },
    }))
    await svc.stop()
    return res.status === 200
  })

  // ---- Health checks ----

  await test('health returns healthy when all organs are up', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    const h = svc.health()
    await svc.stop()
    return h.status === 'healthy' && h.organs.length > 0
  })

  await test('health endpoint responds via gateway', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    const res = await svc.gateway.handleRequest(makeReq({ path: '/health' }))
    await svc.stop()
    return res.status === 200
  })

  await test('status endpoint responds via gateway', async () => {
    const svc = webService(minimalConfig())
    await svc.start()
    const res = await svc.gateway.handleRequest(makeReq({ path: '/status' }))
    await svc.stop()
    return res.status === 200 && (res.body as any).name === 'test-service'
  })

  await test('health reports all organ names', async () => {
    const svc = webService(minimalConfig({
      auth: {
        providers: {
          jwt: {
            type: 'jwt', secret: 's', ttlMs: 60000,
            validateCredentials: () => null,
          },
        },
      },
      notifications: {
        channels: { console: { send: async () => ({ status: 'sent' as const }) } },
        templates: {},
        defaults: { channel: 'console', priority: 'normal' },
      },
    }))
    await svc.start()
    const h = svc.health()
    await svc.stop()
    const names = h.organs.map(o => o.name)
    return names.includes('api-gateway')
      && names.includes('auth-system')
      && names.includes('event-bus')
      && names.includes('task-engine')
      && names.includes('notification-system')
  })

  // ---- Event bus integration ----

  await test('events flow through bus on requests', async () => {
    let eventSeen = false
    const svc = webService(minimalConfig({
      routes: [
        {
          method: 'GET', path: '/ping',
          handler: () => ({ status: 200, headers: {}, body: 'pong' }),
        },
      ],
    }))
    svc.bus.subscribe('http:request', () => { eventSeen = true })
    await svc.start()
    await svc.gateway.handleRequest(makeReq({ path: '/ping' }))
    // Allow async delivery
    await new Promise(r => setTimeout(r, 50))
    await svc.stop()
    return eventSeen
  })

  // ---- Workflow integration ----

  await test('registers and runs workflows via task engine', async () => {
    const svc = webService(minimalConfig({
      workflows: [
        {
          name: 'greet',
          steps: [
            { name: 'build', fn: (input) => `Hello, ${input.name}!` },
          ],
        },
      ],
    }))
    await svc.start()
    const result = await svc.engine.run('greet', { name: 'World' })
    await svc.stop()
    return result.kind === 'ok' && result.value === 'Hello, World!'
  })

  // ---- Pipeline integration ----

  await test('pipelines start and stop with the service', async () => {
    const processed: unknown[] = []
    let extractCount = 0
    const svc = webService(minimalConfig({
      pipelines: [
        {
          name: 'test-pipeline',
          pipeline: {
            sources: {
              main: {
                extract: () => {
                  extractCount++
                  return extractCount <= 1 ? [{ id: 1 }, { id: 2 }] : []
                },
              },
            },
            stages: [
              { name: 'transform', transform: (r: any) => ({ ...r, transformed: true }) },
            ],
            destinations: {
              out: { load: (records: any[]) => { processed.push(...records) } },
            },
            errorPolicy: 'skip',
          },
        },
      ],
    }))
    await svc.start()
    // Wait for pipeline to process
    await new Promise(r => setTimeout(r, 100))
    await svc.stop()
    return svc.status().pipelines === 1
  })

  // ---- Graceful shutdown ----

  await test('graceful shutdown completes without error', async () => {
    const svc = webService(minimalConfig({
      routes: [
        {
          method: 'GET', path: '/data',
          handler: () => ({ status: 200, headers: {}, body: { ok: true } }),
        },
      ],
    }))
    await svc.start()
    // Make a request to populate some state
    await svc.gateway.handleRequest(makeReq({ path: '/data' }))
    await svc.stop()
    return svc.status().state === 'stopped'
  })

  // ---- Found while writing the service's lifecycle rules (29 Nov 2026) ----

  await test('a gateway that failed to start can be started again', async () => {
    const svc = webService({ name: 's' })
    const real = svc.gateway.start.bind(svc.gateway)
    let first = true
    ;(svc.gateway as any).start = async () => { if (first) { first = false; throw new Error('port taken') } return real() }
    let threw = false
    try { await svc.start() } catch { threw = true }
    const after = svc.status().state
    await svc.start()
    const ok = threw && after === 'stopped' && svc.status().state === 'running'
    await svc.stop()
    return ok
  })

  await test('a stopped service says stopped', async () => {
    const svc = webService({ name: 's' })
    return svc.health().status === 'stopped'
  })

  // ---- Summary ----
  // Added 29 Nov 2026 (TypeScript mutation sweep): no test sent a signed-in user who lacks the
  // route's role, so the role check could be turned around unseen.
  await test('route roles: a signed-in user without the role gets 403, with it 200', async () => {
    const mk = (roles: string[]) => webService(minimalConfig({
      auth: { providers: { jwt: { type: 'jwt', secret: 'test-secret-key-12345', ttlMs: 60000,
        validateCredentials: (u, p) => u === 'bob' && p === 'pass' ? { userId: 'u2', roles } : null } } },
      routes: [{ method: 'GET', path: '/admin', roles: ['admin'], auth: true,
        handler: () => ({ status: 200, headers: {}, body: { ok: true } }) }],
    }))
    const statusFor = async (roles: string[]) => {
      const svc = mk(roles)
      await svc.start()
      const a = await svc.auth!.authenticate({ provider: 'jwt', username: 'bob', password: 'pass' })
      if (a.kind !== 'ok') { await svc.stop(); return -1 }
      const res = await svc.gateway.handleRequest(makeReq({ path: '/admin', headers: { authorization: `Bearer ${a.value.token}` } }))
      await svc.stop()
      return res.status
    }
    return await statusFor(['viewer']) === 403 && await statusFor(['admin']) === 200
  })

  console.log(`\n  ${passed} passed, ${failed} failed\n`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => {
  console.error(e)
  process.exit(1)
})
