/**
 * auth-system --- Level 4 test suite
 */

import { createHmac } from 'crypto'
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

  // Changed 29 Nov 2026: this test edited expiresAt on the session object, which authorize no
  // longer trusts (it looks the session up); time now moves on a clock instead.
  await test('expired session fails authorization', async () => {
    let t = 1_000_000
    const auth = makeAuth({ now: () => t })
    const result = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (result.kind !== 'ok') return false
    t += 60001
    const authzResult = auth.authorize(result.value, 'read')
    return authzResult.kind === 'err' && authzResult.error.code === 'EXPIRED'
  })

  // ---- No permissions configured = allow all ----

  // Reversed 29 Nov 2026 (BUGS row 268): with no permission table every action was allowed. Now
  // nothing is: refusal is the default.
  await test('no permissions configured refuses every action', async () => {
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
    return auth.authorize(result.value, 'anything').kind === 'err'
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
  // Found while writing the auth system's rules (29 Nov 2026, BUGS rows 265-272).
  await test('a revoked session cannot act, be refreshed, log in by its token or pass the middleware', async () => {
    const auth = makeAuth()
    const r = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (r.kind !== 'ok') return false
    auth.revoke(r.value.id)
    const byToken = await auth.authenticate({ provider: 'jwt', token: r.value.token })
    const response = await auth.middleware()({ headers: { authorization: `Bearer ${r.value.token}` } },
      async () => ({ status: 200, headers: {}, body: 'ok' }))
    return auth.authorize(r.value, 'read').kind === 'err' && (await auth.refresh(r.value)).kind === 'err' &&
      byToken.kind === 'err' && response.status === 401
  })

  await test('a session is refreshed once', async () => {
    const auth = makeAuth()
    const r = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    if (r.kind !== 'ok') return false
    const first = await auth.refresh(r.value)
    const again = await auth.refresh(r.value)
    return first.kind === 'ok' && again.kind === 'err' && auth.authorize(r.value, 'read').kind === 'err'
  })

  await test('wrong passwords lock out that user only', async () => {
    const auth = makeAuth({ maxFailedAttempts: 3 })
    for (let i = 0; i < 5; i++) await auth.authenticate({ provider: 'jwt', username: 'mallory', password: 'x' })
    const alice = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' })
    const mallory = await auth.authenticate({ provider: 'jwt', username: 'mallory', password: 'x' })
    return alice.kind === 'ok' && mallory.kind === 'err' && mallory.error.code === 'RATE_LIMITED'
  })

  await test('roles written on the session object are not believed', async () => {
    const auth = makeAuth()
    const r = await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' })
    if (r.kind !== 'ok') return false
    const forged = { ...r.value, roles: ['admin'] }
    return auth.authorize(forged, 'delete').kind === 'err'
  })

  // Added 29 Nov 2026: the spec's option sessionTTL was not read, so a session given 1 s lasted the
  // one-hour default.
  await test('spec option sessionTTL sets how long a session lasts', async () => {
    let t = 1_000_000
    const auth = authSystem({ providers: { k: { type: 'api-key', keys: { 'key-1': { userId: 'u', roles: ['reader'] } } } }, permissions: { reader: ['read'] }, sessionTTL: 1000, now: () => t })
    const r = await auth.authenticate({ provider: 'k', apiKey: 'key-1' })
    if (r.kind !== 'ok') return false
    const fresh = auth.authorize(r.value, 'read').kind === 'ok'
    t += 5000
    const late = auth.authorize(r.value, 'read')
    return fresh && late.kind === 'err' && late.error.code === 'EXPIRED'
  })

  // Added 29 Nov 2026: each login copied every session, so 10,000 logins took 15 s. Now about 40 ms;
  // the limit leaves a busy machine seventy times the room.
  await test('logging in does not slow down as sessions add up', async () => {
    const auth = authSystem({ providers: { k: { type: 'api-key', keys: { 'key-1': { userId: 'u', roles: [] } } } } })
    const t0 = performance.now()
    for (let i = 0; i < 10000; i++) await auth.authenticate({ provider: 'k', apiKey: 'key-1' })
    return performance.now() - t0 < 3000
  })

  // ---- Found by an independent security review, 6 Dec 2026 ----

  await test('refresh uses the stored session, not the one handed in', async () => {
    const auth = makeAuth()
    const s1 = (await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' }) as any).value
    const forged = { ...s1, roles: ['admin'], userId: 'root' }
    const r = await auth.refresh(forged) as any
    return r.kind === 'ok' && r.value.userId === 'u-bob' && r.value.roles.join() === 'user' &&
      auth.authorize(r.value, 'admin-api').kind === 'err'
  })

  await test('a revoked session cannot be refreshed, under any id', async () => {
    const auth = makeAuth()
    const s1 = (await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' }) as any).value
    const other = (await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'pass123' }) as any).value
    auth.revoke(s1.id)
    const asProto = await auth.refresh({ ...s1, id: '__proto__' })
    const asOther = await auth.refresh({ ...s1, id: other.id })
    return (await auth.refresh(s1)).kind === 'err' && asProto.kind === 'err' && asOther.kind === 'err'
  })

  await test('a refresh token is not a way to sign in', async () => {
    const auth = makeAuth()
    const s1 = (await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' }) as any).value
    return (await auth.authenticate({ provider: 'jwt', token: s1.refreshToken })).kind === 'err'
  })

  await test('only a password login clears a lockout count', async () => {
    const auth = makeAuth({ maxFailedAttempts: 5 } as any)
    let locked = 0
    for (let i = 0; i < 40; i++) {
      const r = await auth.authenticate({ provider: 'jwt', username: 'alice', password: 'wrong' }) as any
      if (r.kind === 'err' && r.error.code === 'RATE_LIMITED') locked++
      if (i % 4 === 3) await auth.authenticate({ provider: 'apikey', apiKey: 'key-abc-123', username: 'alice', password: 'x' } as any)
    }
    return locked >= 30
  })

  await test('guesses sent at once are not all tried', async () => {
    let tested = 0
    const auth = authSystem({
      providers: { jwt: { type: 'jwt', secret: 'test-secret-key-12345', ttlMs: 60000,
        validateCredentials: async (_u: string, p: string) => { tested++; await new Promise((r) => setTimeout(r, 5)); return p === 'right' ? { userId: 'u', roles: [] } : null } } },
      maxFailedAttempts: 5,
    } as any)
    const all = await Promise.all(Array.from({ length: 100 }, (_, i) =>
      auth.authenticate({ provider: 'jwt', username: 'victim', password: i === 60 ? 'right' : `guess-${i}` })))
    return tested === 5 && all.every((r) => r.kind === 'err')
  })

  await test('authorize refuses, and does not throw, for odd role and session names', async () => {
    const auth = makeAuth()
    const s1 = (await auth.authenticate({ provider: 'jwt', username: 'bob', password: 'pass456' }) as any).value
    return auth.authorize({ ...s1, id: '__proto__' }, 'read').kind === 'err' &&
      auth.authorize({ ...s1, id: 'constructor' }, 'read').kind === 'err'
  })

  await test('a session id is 128 bits and never given twice', async () => {
    // 7 Dec 2026: the rule is written down (spec: a session id comes from the secure source); TypeScript kept it already.
    const auth = authSystem({ providers: { k: { type: 'api-key', keys: { 'key-1': { userId: 'u', roles: [] } } } } })
    const ids: string[] = []
    for (let i = 0; i < 2000; i++) {
      const r = await auth.authenticate({ provider: 'k', apiKey: 'key-1' })
      if (r.kind !== 'ok') return false
      ids.push(r.value.id)
    }
    return new Set(ids).size === 2000 && ids.every((id) => /^[0-9a-f]{32,}$/.test(id))
  })

  // 25 Dec 2026: the middleware read a token issued elsewhere by rules of its own.
  const issuedElsewhere = (claims: Record<string, unknown>): string => {
    const b64 = (x: unknown): string => Buffer.from(JSON.stringify(x)).toString('base64url')
    const input = `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64(claims)}`
    return `${input}.${createHmac('sha256', 'test-secret-key-12345').update(input).digest('base64url')}`
  }
  const through = async (auth: AuthSystem, token: string): Promise<{ status: number; session?: Session }> => {
    const r = await auth.middleware()({ headers: { authorization: `Bearer ${token}` } },
      async (req) => ({ status: 200, headers: {}, body: null, session: req?.session }))
    return r
  }

  await test('revoking a session opened at the middleware by a token issued elsewhere stops that token', async () => {
    const auth = makeAuth()
    const token = issuedElsewhere({ sub: 'u-out', roles: ['admin'], exp: Date.now() + 60000 })
    const first = await through(auth, token)
    const second = await through(auth, token)
    if (first.status !== 200 || first.session?.id !== second.session?.id) return false
    auth.revoke(first.session!.id)
    const byToken = await auth.authenticate({ provider: 'jwt', token })
    return (await through(auth, token)).status === 401 && byToken.kind === 'err'
  })

  await test('the middleware refuses a token issued elsewhere that never expires', async () => {
    const token = issuedElsewhere({ sub: 'u-out', roles: ['admin'] })
    return (await through(makeAuth(), token)).status === 401
  })

  await test('a username that is not text cannot walk around the lockout (25 Dec 2026)', async () => {
    let tried = 0
    const auth = authSystem({
      maxFailedAttempts: 3,
      providers: { jwt: { type: 'jwt', secret: 'test-secret-key-12345', ttlMs: 60000,
        validateCredentials: (u: string, p: string) => { tried++; return USERS[u]?.password === p ? { userId: u, roles: [] } : null } } },
    })
    for (let i = 0; i < 50; i++) {
      await auth.authenticate({ provider: 'jwt', ...JSON.parse(`{"username":["alice"],"password":"guess-${i}"}`) })
    }
    const right = await auth.authenticate({ provider: 'jwt', ...JSON.parse('{"username":["alice"],"password":"pass123"}') })
    return right.kind === 'err' && tried <= 3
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
