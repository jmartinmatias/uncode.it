/**
 * auth-system --- Level 4 test suite
 */

import { authSystem, type AuthSystem, type Session, type Credentials } from './auth-system'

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

// ---- Helpers ----

const USERS: Record<string, { password: string; userId: string; roles: string[] }> = {
  alice: { password: 'pass123', userId: 'u-alice', roles: ['admin'] },
  bob: { password: 'pass456', userId: 'u-bob', roles: ['user'] },
}

function makeAuth(overrides: Partial<Parameters<typeof authSystem>[0]> = {}): AuthSystem {
  return authSystem({
    providers: {
      jwt: {
        type: 'jwt',
        secret: 'test-secret-key-12345',
        ttlMs: 60000,
        refreshTtlMs: 300000,
        validateCredentials: (username, password) => {
          const user = USERS[username]
          if (user && user.password === password) {
            return { userId: user.userId, roles: user.roles }
          }
          return null
        },
      },
      apikey: {
        type: 'api-key',
        keys: {
          'key-abc-123': { userId: 'u-service', roles: ['service'] },
          'key-xyz-789': { userId: 'u-readonly', roles: ['reader'] },
        },
      },
    },
    permissions: {
      admin: ['*'],
      user: ['read', 'write'],
      service: ['read', 'write', 'admin-api'],
      reader: ['read'],
    },
    ...overrides,
  })
}

async function run() {
  console.log('\nauth-system --- Level 4\n')

  // ---- JWT Authentication ----

  await test('JWT: authenticate with valid credentials', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    return result.kind === 'ok'
      && result.value.userId === 'u-alice'
      && result.value.roles.includes('admin')
      && typeof result.value.token === 'string'
      && result.value.token.split('.').length === 3
  })

  await test('JWT: authenticate with invalid password', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'wrong' })
    return result.kind === 'err' && result.error.code === 'INVALID_CREDENTIALS'
  })

  await test('JWT: authenticate with nonexistent user', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'nobody', password: 'pass' })
    return result.kind === 'err' && result.error.code === 'INVALID_CREDENTIALS'
  })

  await test('JWT: session has expiry and creation time', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    const session = result.value
    return session.expiresAt > Date.now()
      && session.createdAt <= Date.now()
      && session.provider === 'jwt'
  })

  await test('JWT: session includes refresh token', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    return typeof result.value.refreshToken === 'string' && result.value.refreshToken.split('.').length === 3
  })

  // ---- API Key Authentication ----

  await test('API key: authenticate with valid key', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'apikey', apiKey: 'key-abc-123' })
    return result.kind === 'ok'
      && result.value.userId === 'u-service'
      && result.value.roles.includes('service')
  })

  await test('API key: authenticate with invalid key', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'apikey', apiKey: 'invalid-key' })
    return result.kind === 'err' && result.error.code === 'INVALID_CREDENTIALS'
  })

  await test('API key: missing key returns error', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'apikey' })
    return result.kind === 'err' && result.error.code === 'INVALID_CREDENTIALS'
  })

  // ---- Unknown provider ----

  await test('unknown provider returns error', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'oauth' })
    return result.kind === 'err' && result.error.code === 'PROVIDER_ERROR'
  })

  // ---- Authorization ----

  await test('admin role authorized for any action', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    const authzResult = auth.authorize(result.value, 'delete-everything')
    return authzResult.kind === 'ok'
  })

  await test('user role authorized for permitted actions', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' })
    if (result.kind !== 'ok') return false
    const readResult = auth.authorize(result.value, 'read')
    const writeResult = auth.authorize(result.value, 'write')
    return readResult.kind === 'ok' && writeResult.kind === 'ok'
  })

  await test('user role forbidden for unpermitted action', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' })
    if (result.kind !== 'ok') return false
    const authzResult = auth.authorize(result.value, 'admin-api')
    return authzResult.kind === 'err' && authzResult.error.code === 'FORBIDDEN'
  })

  await test('reader role can read but not write', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'apikey', apiKey: 'key-xyz-789' })
    if (result.kind !== 'ok') return false
    const readOk = auth.authorize(result.value, 'read')
    const writeFail = auth.authorize(result.value, 'write')
    return readOk.kind === 'ok' && writeFail.kind === 'err'
  })

  await test('expired session fails authorization', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    // Manually expire the session
    const expiredSession: Session = { ...result.value, expiresAt: Date.now() - 1000 }
    const authzResult = auth.authorize(expiredSession, 'read')
    return authzResult.kind === 'err' && authzResult.error.code === 'EXPIRED'
  })

  // ---- No permissions configured = allow all ----

  await test('no permissions configured allows all actions', async () => {
    const auth = authSystem({
      providers: {
        jwt: {
          type: 'jwt',
          secret: 'secret',
          ttlMs: 60000,
          validateCredentials: () => ({ userId: 'u1', roles: ['any'] }),
        },
      },
      // no permissions
    })
    const result = await auth.authenticate({ provider: 'jwt', username: 'x', password: 'y' })
    if (result.kind !== 'ok') return false
    return auth.authorize(result.value, 'anything').kind === 'ok'
  })

  // ---- Session lookup ----

  await test('session() retrieves session by token', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    const session = auth.session(result.value.token)
    return session !== null && session.userId === 'u-alice'
  })

  await test('session() returns null for unknown token', async () => {
    const auth = makeAuth()
    const session = auth.session('nonexistent-token')
    return session === null
  })

  // ---- Token refresh ----

  await test('refresh creates new session with new token', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    const refreshResult = await auth.refresh(result.value)
    if (refreshResult.kind !== 'ok') return false
    return refreshResult.value.token !== result.value.token
      && refreshResult.value.userId === 'u-alice'
      && refreshResult.value.roles.includes('admin')
  })

  await test('refresh invalidates old session', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    const oldToken = result.value.token
    await auth.refresh(result.value)
    const oldSession = auth.session(oldToken)
    return oldSession === null
  })

  await test('refresh without refresh token fails', async () => {
    const auth = authSystem({
      providers: {
        jwt: {
          type: 'jwt',
          secret: 'secret',
          ttlMs: 60000,
          // no refreshTtlMs
          validateCredentials: () => ({ userId: 'u1', roles: ['user'] }),
        },
      },
    })
    const result = await auth.authenticate({ provider: 'jwt', username: 'x', password: 'y' })
    if (result.kind !== 'ok') return false
    const refreshResult = await auth.refresh(result.value)
    return refreshResult.kind === 'err' && refreshResult.error.code === 'INVALID_TOKEN'
  })

  // ---- Revocation ----

  await test('revoke invalidates session', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    auth.revoke(result.value.id)
    const session = auth.session(result.value.token)
    return session === null
  })

  await test('revoke is idempotent', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    auth.revoke(result.value.id)
    auth.revoke(result.value.id) // should not throw
    return true
  })

  // ---- Middleware ----

  await test('middleware attaches session for valid token', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false

    const mw = auth.middleware()
    let attachedSession: Session | undefined

    const response = await mw(
      { headers: { authorization: `Bearer ${result.value.token}` } },
      async (input) => {
        attachedSession = input?.session
        return { status: 200, headers: {}, body: 'ok' }
      },
    )

    return response.status === 200
      && attachedSession !== undefined
      && attachedSession.userId === 'u-alice'
  })

  await test('middleware returns 401 for missing token', async () => {
    const auth = makeAuth()
    const mw = auth.middleware()
    const response = await mw(
      { headers: {} },
      async () => ({ status: 200, headers: {}, body: 'ok' }),
    )
    return response.status === 401
  })

  await test('middleware returns 401 for invalid token', async () => {
    const auth = makeAuth()
    const mw = auth.middleware()
    const response = await mw(
      { headers: { authorization: 'Bearer invalid.token.here' } },
      async () => ({ status: 200, headers: {}, body: 'ok' }),
    )
    return response.status === 401
  })

  await test('middleware works with ApiKey prefix', async () => {
    const auth = makeAuth()
    const result = await auth.authenticate({ provider: 'apikey', apiKey: 'key-abc-123' })
    if (result.kind !== 'ok') return false

    const mw = auth.middleware()
    let attachedSession: Session | undefined

    const response = await mw(
      { headers: { authorization: `ApiKey ${result.value.token}` } },
      async (input) => {
        attachedSession = input?.session
        return { status: 200, headers: {}, body: 'ok' }
      },
    )

    return response.status === 200
      && attachedSession !== undefined
      && attachedSession.userId === 'u-service'
  })

  // ---- Events ----

  await test('emits authenticate event on successful auth', async () => {
    const auth = makeAuth()
    let eventFired = false
    auth.on('authenticate', (data) => {
      eventFired = data.userId === 'u-alice' && data.provider === 'jwt'
    })
    await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    return eventFired
  })

  await test('emits auth-failure event on failed auth', async () => {
    const auth = makeAuth()
    let eventFired = false
    auth.on('auth-failure', (data) => {
      eventFired = data.provider === 'jwt'
    })
    await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'wrong' })
    return eventFired
  })

  await test('emits authorize event', async () => {
    const auth = makeAuth()
    let eventData: { allowed: boolean; action: string; userId: string } | null = null
    auth.on('authorize', (data) => { eventData = { allowed: data.allowed, action: data.action, userId: data.userId } })

    const result = await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' })
    if (result.kind !== 'ok') return false
    auth.authorize(result.value, 'read')
    const d = eventData as { allowed: boolean; action: string; userId: string } | null
    return d !== null && d.allowed === true && d.action === 'read'
  })

  await test('emits revoke event', async () => {
    const auth = makeAuth()
    let revokedId: string | null = null
    auth.on('revoke', (data) => { revokedId = data.sessionId })

    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    auth.revoke(result.value.id)
    return revokedId === result.value.id
  })

  await test('emits refresh event', async () => {
    const auth = makeAuth()
    let refreshed = false
    auth.on('refresh', () => { refreshed = true })

    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    await auth.refresh(result.value)
    return refreshed
  })

  // ---- Multiple providers simultaneously ----

  await test('supports JWT and API key simultaneously', async () => {
    const auth = makeAuth()

    const jwtResult = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    const apiResult = await auth.authenticate({ provider: 'apikey', apiKey: 'key-abc-123' })

    if (jwtResult.kind !== 'ok' || apiResult.kind !== 'ok') return false

    const jwtSession = auth.session(jwtResult.value.token)
    const apiSession = auth.session(apiResult.value.token)

    return jwtSession !== null && jwtSession.provider === 'jwt'
      && apiSession !== null && apiSession.provider === 'apikey'
  })

  // ---- Multiple sessions for same user ----

  await test('multiple sessions for same user are independent', async () => {
    const auth = makeAuth()
    const result1 = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    const result2 = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })

    if (result1.kind !== 'ok' || result2.kind !== 'ok') return false

    // Revoke one, other should still work
    auth.revoke(result1.value.id)
    const session1 = auth.session(result1.value.token)
    const session2 = auth.session(result2.value.token)
    return session1 === null && session2 !== null
  })

  // ---- Circuit breaker for failed auth ----

  await test('circuit breaker trips after many failures', async () => {
    const auth = authSystem({
      providers: {
        jwt: {
          type: 'jwt',
          secret: 'secret',
          ttlMs: 60000,
          validateCredentials: () => null, // always fail
        },
      },
      maxFailedAttempts: 3,
    })

    const creds: Credentials = { provider: 'jwt', username: 'x', password: 'y' }

    // Exhaust the circuit breaker
    await auth.authenticate(creds) // 1
    await auth.authenticate(creds) // 2
    await auth.authenticate(creds) // 3 -- trips

    const result = await auth.authenticate(creds) // 4 -- should be rate limited
    return result.kind === 'err' && result.error.code === 'RATE_LIMITED'
  })

  // ---- Summary ----
  console.log(`\n  ${passed} passed, ${failed} failed\n`)
  if (failed > 0) process.exit(1)
}

run().catch((e) => {
  console.error('Fatal:', e)
  process.exit(1)
})
