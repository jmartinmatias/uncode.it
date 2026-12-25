/**
 * auth-system --- Level 4
 *
 * Complete authentication and authorization system.
 * Identity verification, token management, and permission checking.
 *
 * Composes from:
 *   - Level-3 store       (session/token state)
 *   - Level-3 middleware   (auth interceptor chain)
 *   - Level-3 cache        (token/session caching)
 *   - Level-2 result       (Result type)
 *   - failed logins counted per user, with a lockout (was a level-2 circuit-breaker for everyone)
 *   - Level-2 emitter      (event system)
 */

import { store } from '../../level-3/store/store'
import { type MiddlewareFn } from '../../level-3/middleware/middleware'
import { createCache } from '../../level-3/cache/cache'
import { type Result, ok, err } from '../../level-2/result/index'
import { emitter as createEmitter, type Emitter } from '../../level-2/emitter/index'

import * as crypto from 'crypto'

// ---- JWT implementation (inline, no external deps) ----

function base64UrlEncode(data: Buffer | string): string {
  const buf = typeof data === 'string' ? Buffer.from(data) : data
  return buf.toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
}

function base64UrlDecode(str: string): string {
  let s = str.replace(/-/g, '+').replace(/_/g, '/')
  while (s.length % 4 !== 0) s += '='
  return Buffer.from(s, 'base64').toString('utf8')
}

function hmacSign(data: string, secret: string): string {
  const hmac = crypto.createHmac('sha256', secret)
  hmac.update(data)
  return base64UrlEncode(hmac.digest())
}

function jwtEncode(payload: Record<string, unknown>, secret: string): string {
  const header = base64UrlEncode(JSON.stringify({ alg: 'HS256', typ: 'JWT' }))
  const body = base64UrlEncode(JSON.stringify(payload))
  const signature = hmacSign(`${header}.${body}`, secret)
  return `${header}.${body}.${signature}`
}

function jwtDecode(token: string, secret: string, nowMs: number = Date.now()): Result<Record<string, unknown>, string> {
  const parts = token.split('.')
  if (parts.length !== 3) return err('Invalid token format')
  const [header, body, signature] = parts
  const expectedSig = hmacSign(`${header}.${body}`, secret)
  // Timing-safe comparison to prevent timing attacks
  const sigBuf = Buffer.from(signature)
  const expectedBuf = Buffer.from(expectedSig)
  if (sigBuf.length !== expectedBuf.length || !crypto.timingSafeEqual(sigBuf, expectedBuf)) {
    return err('Invalid signature')
  }
  try {
    const payload = JSON.parse(base64UrlDecode(body)) as Record<string, unknown>
    if (typeof payload.exp === 'number' && nowMs > payload.exp) {
      return err('Token expired')
    }
    return ok(payload)
  } catch {
    return err('Invalid token payload')
  }
}

// ---- Types ----

export interface Session {
  id: string
  userId: string
  roles: string[]
  token: string
  refreshToken?: string
  expiresAt: number
  createdAt: number
  provider: string
  metadata?: Record<string, unknown>
}

export interface AuthError {
  code: 'INVALID_CREDENTIALS' | 'EXPIRED' | 'REVOKED' | 'FORBIDDEN' | 'RATE_LIMITED' | 'PROVIDER_ERROR' | 'INVALID_TOKEN'
  message: string
}

export interface Credentials {
  provider: string
  /** For JWT provider: { username, password } or { token } for validation */
  username?: string
  password?: string
  token?: string
  apiKey?: string
}

export interface JwtProviderConfig {
  type: 'jwt'
  secret: string
  ttlMs: number
  refreshTtlMs?: number
  /** Validate username/password, returning user info or null */
  validateCredentials: (username: string, password: string) => Promise<UserInfo | null> | UserInfo | null
}

export interface ApiKeyProviderConfig {
  type: 'api-key'
  /** Map of api key -> user info */
  keys: Record<string, UserInfo>
}

export type ProviderConfig = JwtProviderConfig | ApiKeyProviderConfig

export interface UserInfo {
  userId: string
  roles: string[]
  metadata?: Record<string, unknown>
}

export interface AuthSystemConfig {
  providers: Record<string, ProviderConfig>
  sessionTtlMs?: number
  /** The spec's name for sessionTtlMs (milliseconds). Until 29 Nov 2026 it was not read: an auth
   *  system given { sessionTTL } as the spec writes it gave every session the one-hour default. */
  sessionTTL?: number
  permissions?: Record<string, string[]>  // role -> allowed actions
  maxFailedAttempts?: number
  /** How long a user is locked out after maxFailedAttempts wrong passwords in a row. */
  lockoutMs?: number
  /** The clock, in ms (added 29 Nov 2026, as Go has one). */
  now?: () => number
}

export type AuthEventMap = {
  authenticate: { userId: string; provider: string }
  'auth-failure': { provider: string; reason: string }
  authorize: { userId: string; action: string; allowed: boolean }
  refresh: { sessionId: string }
  revoke: { sessionId: string }
}

// ---- Request type for middleware ----

export interface AuthRequest {
  headers: Record<string, string>
  path?: string
  method?: string
  session?: Session
}

export interface AuthResponse {
  status: number
  headers: Record<string, string>
  body: unknown
  session?: Session
}

// ---- Auth System interface ----

export interface AuthSystem {
  authenticate(credentials: Credentials): Promise<Result<Session, AuthError>>
  authorize(session: Session, action: string): Result<void, AuthError>
  refresh(session: Session): Promise<Result<Session, AuthError>>
  revoke(sessionId: string): void
  middleware(): MiddlewareFn<AuthRequest, AuthResponse>
  session(token: string): Session | null
  on<E extends keyof AuthEventMap>(event: E, fn: (data: AuthEventMap[E]) => void): () => void
}

// ---- Implementation ----

function generateId(): string {
  return crypto.randomBytes(16).toString('hex')
}

/** Create an authentication system with JWT/API-key auth, sessions, and permissions. */
export function authSystem(config: AuthSystemConfig): AuthSystem {
  const events: Emitter<AuthEventMap> = createEmitter<AuthEventMap>()

  // Session store: maps session ID to session
  type SessionState = Record<string, Session>
  // One state, no undo history (29 Nov 2026): the store kept every past state by default, and each change copied the whole value, so memory grew with the square of the changes (4,000 events took 98 MB).
  const sessionStore = store<SessionState>({}, { maxHistory: 1 })

  // Session cache for fast token lookups (token -> session)
  const sessionCache = createCache<string, Session>({
    maxSize: 10000,
    ttlMs: (config.sessionTtlMs ?? config.sessionTTL) ?? 3600000, // 1 hour default
  })

  // Refresh token -> session ID mapping
  const refreshTokenMap = new Map<string, string>()

  // Failed logins are counted per user: maxFailedAttempts wrong passwords in a row lock that user
  // out for lockoutMs, and the count starts again. Until 29 Nov 2026 one circuit breaker counted
  // every failure of everyone, so five wrong passwords from anyone locked every user out.
  const clock = config.now ?? Date.now
  const maxFailed = config.maxFailedAttempts ?? 5
  const lockoutMs = config.lockoutMs ?? 300000
  const failedLogins = new Map<string, number>()
  const lockedUntil = new Map<string, number>()
  // A quiet period as long as the lockout forgets a name's earlier wrong passwords (decided 30 Nov
  // 2026, Lean: auth_quiet_period_forgets). Until then a count was kept for ever for every name ever
  // tried, so the table grew without end and could be made to.
  const lastFailure = new Map<string, number>()
  let failuresSeen = 0
  const forgetQuietNames = (now: number): void => {
    for (const [name, at] of lastFailure) if (now - at >= lockoutMs) { lastFailure.delete(name); failedLogins.delete(name) }
    for (const [name, until] of lockedUntil) if (now >= until) lockedUntil.delete(name)
  }

  // Permission map
  const permissions = config.permissions ?? {}

  // A session by its id, or nothing. Only the object's own entries count: until 6 Dec 2026 the id
  // "__proto__" found Object.prototype, which passed as an open session with no expiry, and a role
  // named "constructor" found a function where a list of actions was expected.
  const own = <T>(table: Record<string, T>, key: unknown): T | undefined =>
    typeof key === 'string' && Object.prototype.hasOwnProperty.call(table, key) ? table[key] : undefined
  const storedSession = (id: unknown): Session | undefined => own(sessionStore.get(), id)

  // Sessions opened by a token issued elsewhere (it names no session of ours). The session's id is
  // made from the token, so the same token is the same session however often it is shown, and it
  // ends when the token does. Until 6 Dec 2026 every showing opened a new session, a token with no
  // expiry never ended, and revoking the session did not stop the token opening another.
  const outsideRevoked = new Map<string, number>() // session id -> when its token expires
  const outsideId = (token: string): string => 'ext-' + crypto.createHash('sha256').update(token).digest('hex').slice(0, 32)

  // Passwords being checked right now, per user: they count against the limit with the failures
  // already seen, so that guesses sent at once are not all tried (6 Dec 2026: 200 at once against
  // a limit of 5 were all tested, the right one among them).
  const inFlight = new Map<string, number>()

  // ---- A token's session ----
  // The one reading of a token, for authenticate and the middleware. Until 25 Dec 2026 the middleware
  // had a reading of its own: a token issued elsewhere opened a new session after each revoke, and
  // one with no expiry was taken and never ended.
  function sessionOfToken(providerName: string, secret: string, token: string): Result<Session, AuthError> {
    const decoded = jwtDecode(token, secret, clock())
    if (decoded.kind === 'err') {
      return err({ code: 'INVALID_TOKEN', message: decoded.error })
    }
    const payload = decoded.value
    // A refresh token is not a way in (until 6 Dec 2026 it was accepted here like an access token).
    if (payload.type === 'refresh') {
      return err({ code: 'INVALID_TOKEN', message: 'A refresh token cannot be used to sign in' })
    }
    // A token this system issued names its session: it is good only while that session is open
    // (until 29 Nov 2026 the token of a revoked or refreshed session opened a new session).
    if (typeof payload.sid === 'string') {
      const stored = storedSession(payload.sid)
      if (!stored || clock() > stored.expiresAt) {
        return err({ code: 'INVALID_TOKEN', message: 'Session revoked, refreshed or expired' })
      }
      return ok(stored)
    }
    if (typeof payload.exp !== 'number') {
      return err({ code: 'INVALID_TOKEN', message: 'A token issued elsewhere must say when it expires' })
    }
    const id = outsideId(token)
    if (outsideRevoked.has(id)) {
      return err({ code: 'INVALID_TOKEN', message: 'Session revoked' })
    }
    const open = storedSession(id)
    if (open) return ok(open)
    return ok({
      id,
      userId: payload.sub as string,
      roles: payload.roles as string[] ?? [],
      token,
      expiresAt: payload.exp,
      createdAt: clock(),
      provider: providerName,
      metadata: payload.metadata as Record<string, unknown>,
    })
  }

  // ---- Provider: JWT ----
  async function authenticateJwt(
    providerName: string,
    providerConfig: JwtProviderConfig,
    credentials: Credentials,
  ): Promise<Result<Session, AuthError>> {
    // If a token is provided, validate it
    if (credentials.token) return sessionOfToken(providerName, providerConfig.secret, credentials.token)

    // Username/password authentication
    if (!credentials.username || !credentials.password) {
      return err({ code: 'INVALID_CREDENTIALS', message: 'Username and password required' })
    }

    const userInfo = await providerConfig.validateCredentials(credentials.username, credentials.password)
    if (!userInfo) {
      return err({ code: 'INVALID_CREDENTIALS', message: 'Invalid username or password' })
    }

    const now = clock()
    const expiresAt = now + providerConfig.ttlMs
    const sessionId = generateId()

    const tokenPayload: Record<string, unknown> = {
      sub: userInfo.userId,
      roles: userInfo.roles,
      exp: expiresAt,
      iat: now,
      sid: sessionId,
    }
    if (userInfo.metadata) tokenPayload.metadata = userInfo.metadata

    const token = jwtEncode(tokenPayload, providerConfig.secret)

    // Generate refresh token
    let refreshToken: string | undefined
    if (providerConfig.refreshTtlMs) {
      const refreshPayload: Record<string, unknown> = {
        sub: userInfo.userId,
        sid: sessionId,
        type: 'refresh',
        exp: now + providerConfig.refreshTtlMs,
        iat: now,
      }
      refreshToken = jwtEncode(refreshPayload, providerConfig.secret)
    }

    const session: Session = {
      id: sessionId,
      userId: userInfo.userId,
      roles: userInfo.roles,
      token,
      refreshToken,
      expiresAt,
      createdAt: now,
      provider: providerName,
      metadata: userInfo.metadata,
    }

    return ok(session)
  }

  // ---- Provider: API Key ----
  async function authenticateApiKey(
    providerName: string,
    providerConfig: ApiKeyProviderConfig,
    credentials: Credentials,
  ): Promise<Result<Session, AuthError>> {
    if (!credentials.apiKey) {
      return err({ code: 'INVALID_CREDENTIALS', message: 'API key required' })
    }

    // Guard against prototype pollution via __proto__ or constructor
    if (credentials.apiKey === '__proto__' || credentials.apiKey === 'constructor' || credentials.apiKey === 'prototype') {
      return err({ code: 'INVALID_CREDENTIALS', message: 'Invalid API key' })
    }

    const userInfo = Object.prototype.hasOwnProperty.call(providerConfig.keys, credentials.apiKey)
      ? providerConfig.keys[credentials.apiKey]
      : undefined
    if (!userInfo) {
      return err({ code: 'INVALID_CREDENTIALS', message: 'Invalid API key' })
    }

    const now = clock()
    const session: Session = {
      id: generateId(),
      userId: userInfo.userId,
      roles: userInfo.roles,
      token: credentials.apiKey,
      expiresAt: now + ((config.sessionTtlMs ?? config.sessionTTL) ?? 3600000),
      createdAt: now,
      provider: providerName,
      metadata: userInfo.metadata,
    }

    return ok(session)
  }

  // Token -> session id, so that an unknown token costs one lookup (until 6 Dec 2026 every session
  // was scanned for it).
  const tokenIndex = new Map<string, string>()
  let sessionsStored = 0

  // ---- Store/cache a session ----
  function storeSession(session: Session): void {
    // Changed in place (29 Nov 2026): a copy of every session on each login made logging in slower
    // the more sessions there were (10,000 logins took 15 s; 2,500 took 0.8 s).
    sessionStore.update(state => { state[session.id] = session; return state })
    tokenIndex.set(session.token, session.id)
    // Every 256 sessions stored, the expired ones are dropped: until 6 Dec 2026 a session went only
    // when that same session was asked for again, so the table grew with every login for ever.
    if (++sessionsStored % 256 === 0) {
      const now = clock()
      for (const s of Object.values(sessionStore.get())) if (now > s.expiresAt) removeSession(s.id)
      for (const [id, until] of outsideRevoked) if (now > until) outsideRevoked.delete(id)
    }
    sessionCache.set(session.token, session)
    if (session.refreshToken) {
      refreshTokenMap.set(session.refreshToken, session.id)
    }
  }

  // ---- Remove a session ----
  function removeSession(sessionId: string): void {
    const session = storedSession(sessionId)
    if (session) {
      if (sessionId.startsWith('ext-') && clock() <= session.expiresAt) outsideRevoked.set(sessionId, session.expiresAt)
      tokenIndex.delete(session.token)
      sessionCache.delete(session.token)
      if (session.refreshToken) {
        refreshTokenMap.delete(session.refreshToken)
      }
      sessionStore.update(s => { delete s[sessionId]; return s }) // in place, as storeSession
    }
  }

  // ---- Lookup session by token ----
  function findSession(token: string): Session | null {
    // Check cache first
    const cached = sessionCache.get(token)
    if (cached.kind === 'some') {
      // Check expiry
      if (clock() > cached.value.expiresAt) {
        removeSession(cached.value.id)
        return null
      }
      return cached.value
    }

    // Fall back to store
    const session = storedSession(tokenIndex.get(token))
    if (session && session.token === token) {
      if (clock() > session.expiresAt) {
        removeSession(session.id)
        return null
      }
      // Re-cache
      sessionCache.set(token, session)
      return session
    }

    return null
  }

  const system: AuthSystem = {
    async authenticate(credentials: Credentials): Promise<Result<Session, AuthError>> {
      const providerConfig = config.providers[credentials.provider]
      if (!providerConfig) {
        return err({ code: 'PROVIDER_ERROR', message: `Unknown provider: ${credentials.provider}` })
      }

      // Credentials often come straight from a JSON body, where a type is only a hope. A name that is
      // no text is refused before anything counts: until 25 Dec 2026 {"username": ["alice"]} was a new
      // key of the lockout table on every request, while a lookup such as users[username] still found
      // alice, so guesses had no limit.
      for (const field of ['username', 'password', 'token', 'apiKey'] as const) {
        if (credentials[field] != null && typeof credentials[field] !== 'string') {
          events.emit('auth-failure', { provider: credentials.provider, reason: `${field} is not text` })
          return err({ code: 'INVALID_CREDENTIALS', message: `The ${field} must be text` })
        }
      }

      // A user locked out by wrong passwords is refused, even with the right one.
      const user = credentials.username
      if (user !== undefined && clock() < (lockedUntil.get(user) ?? 0)) {
        events.emit('auth-failure', { provider: credentials.provider, reason: 'Locked out' })
        return err({ code: 'RATE_LIMITED', message: 'Too many failed authentication attempts' })
      }

      // Only a password login counts towards a lockout or clears one. Until 6 Dec 2026 any successful
      // call that also carried a username and a password field cleared that user's count: someone
      // with a valid key of their own could keep a victim's count at zero and guess for ever.
      const passwordLogin = providerConfig.type === 'jwt' && !credentials.token &&
        user !== undefined && credentials.password !== undefined
      if (passwordLogin) {
        const now = clock()
        const counted = now - (lastFailure.get(user!) ?? now) >= lockoutMs ? 0 : (failedLogins.get(user!) ?? 0)
        if (counted + (inFlight.get(user!) ?? 0) >= maxFailed) {
          events.emit('auth-failure', { provider: credentials.provider, reason: 'Too many attempts at once' })
          return err({ code: 'RATE_LIMITED', message: 'Too many failed authentication attempts' })
        }
        inFlight.set(user!, (inFlight.get(user!) ?? 0) + 1)
      }

      let result: Result<Session, AuthError>
      try {
        if (providerConfig.type === 'jwt') {
          result = await authenticateJwt(credentials.provider, providerConfig, credentials)
        } else if (providerConfig.type === 'api-key') {
          result = await authenticateApiKey(credentials.provider, providerConfig, credentials)
        } else {
          result = err({ code: 'PROVIDER_ERROR', message: 'Unsupported provider type' })
        }
      } catch (e: unknown) {
        events.emit('auth-failure', { provider: credentials.provider, reason: String(e) })
        return err({ code: 'PROVIDER_ERROR', message: String(e) })
      } finally {
        if (passwordLogin) {
          const left = (inFlight.get(user!) ?? 1) - 1
          if (left > 0) inFlight.set(user!, left); else inFlight.delete(user!)
        }
      }

      if (passwordLogin && user !== undefined) {
        if (result.kind === 'ok') {
          failedLogins.delete(user)
          lastFailure.delete(user)
        } else if (result.error.code === 'INVALID_CREDENTIALS') {
          const now = clock()
          if (++failuresSeen % 1024 === 0) forgetQuietNames(now)
          const counted = now - (lastFailure.get(user) ?? now) >= lockoutMs ? 0 : (failedLogins.get(user) ?? 0)
          const n = counted + 1
          lastFailure.set(user, now)
          if (n >= maxFailed) {
            failedLogins.delete(user)
            lockedUntil.set(user, now + lockoutMs)
          } else {
            failedLogins.set(user, n)
          }
        }
      }
      if (result.kind === 'err') {
        events.emit('auth-failure', { provider: credentials.provider, reason: result.error.message })
        return result
      }

      if (result.kind === 'ok') {
        storeSession(result.value)
        events.emit('authenticate', { userId: result.value.userId, provider: credentials.provider })
      }

      return result
    },

    authorize(session: Session, action: string): Result<void, AuthError> {
      // The session is looked up by its id: a revoked or refreshed one is refused, and the roles
      // are the ones the system gave it. Until 29 Nov 2026 a revoked session was let through on
      // purpose ("we allow stateless tokens through"), and the roles were the caller's.
      const stored = storedSession(session.id)
      if (!stored) {
        events.emit('authorize', { userId: session.userId, action, allowed: false })
        return err({ code: 'INVALID_TOKEN', message: 'Session not found or revoked' })
      }
      if (clock() > stored.expiresAt) {
        events.emit('authorize', { userId: session.userId, action, allowed: false })
        return err({ code: 'EXPIRED', message: 'Session expired' })
      }

      // Check role-based permissions
      const allowedActions = new Set<string>()
      for (const role of stored.roles) {
        const roleActions = own(permissions, role)
        if (Array.isArray(roleActions)) {
          for (const a of roleActions) {
            allowedActions.add(a)
          }
        }
      }

      // No permission table means no action is permitted (until 29 Nov 2026: every action was).
      if (!allowedActions.has(action) && !allowedActions.has('*')) {
        events.emit('authorize', { userId: session.userId, action, allowed: false })
        return err({ code: 'FORBIDDEN', message: `Action '${action}' not permitted` })
      }

      events.emit('authorize', { userId: session.userId, action, allowed: true })
      return ok(undefined)
    },

    async refresh(session: Session): Promise<Result<Session, AuthError>> {
      // Only an open session can be refreshed, once (until 29 Nov 2026 a revoked one could, and
      // the same old session again and again: the refresh token alone was checked).
      // Everything about the session is taken from what the system stored under its id, never from
      // the object handed in: until 6 Dec 2026 the caller's user, roles and refresh token were
      // believed, so a holder of any open session could refresh into one with any roles, and the
      // refresh token of a revoked session, shown with another open session's id, still worked.
      const stored = storedSession(session.id)
      if (!stored || clock() > stored.expiresAt) {
        return err({ code: 'INVALID_TOKEN', message: 'Session not found, revoked or expired' })
      }
      if (!stored.refreshToken) {
        return err({ code: 'INVALID_TOKEN', message: 'No refresh token available' })
      }
      if (session.refreshToken !== undefined && session.refreshToken !== stored.refreshToken) {
        return err({ code: 'INVALID_TOKEN', message: 'The refresh token is not this session\'s' })
      }

      const providerConfig = config.providers[stored.provider]
      if (!providerConfig || providerConfig.type !== 'jwt') {
        return err({ code: 'PROVIDER_ERROR', message: 'Refresh only supported for JWT provider' })
      }

      // Validate refresh token
      const decoded = jwtDecode(stored.refreshToken, providerConfig.secret, clock())
      if (decoded.kind === 'err') {
        return err({ code: 'INVALID_TOKEN', message: `Invalid refresh token: ${decoded.error}` })
      }

      const payload = decoded.value
      if (payload.type !== 'refresh' || payload.sid !== stored.id) {
        return err({ code: 'INVALID_TOKEN', message: 'Not this session\'s refresh token' })
      }

      // Remove old session
      removeSession(stored.id)

      // Create new session with extended expiry
      const now = clock()
      const newExpiresAt = now + providerConfig.ttlMs
      const newSessionId = generateId()

      const tokenPayload: Record<string, unknown> = {
        sub: stored.userId,
        roles: stored.roles,
        exp: newExpiresAt,
        iat: now,
        sid: newSessionId,
      }
      if (stored.metadata) tokenPayload.metadata = stored.metadata

      const newToken = jwtEncode(tokenPayload, providerConfig.secret)

      // New refresh token
      let newRefreshToken: string | undefined
      if (providerConfig.refreshTtlMs) {
        const refreshPayload: Record<string, unknown> = {
          sub: stored.userId,
          sid: newSessionId,
          type: 'refresh',
          exp: now + providerConfig.refreshTtlMs,
          iat: now,
        }
        newRefreshToken = jwtEncode(refreshPayload, providerConfig.secret)
      }

      const newSession: Session = {
        id: newSessionId,
        userId: stored.userId,
        roles: stored.roles,
        token: newToken,
        refreshToken: newRefreshToken,
        expiresAt: newExpiresAt,
        createdAt: now,
        provider: stored.provider,
        metadata: stored.metadata,
      }

      storeSession(newSession)
      events.emit('refresh', { sessionId: newSessionId })
      return ok(newSession)
    },

    revoke(sessionId: string): void {
      removeSession(sessionId)
      events.emit('revoke', { sessionId })
    },

    middleware(): MiddlewareFn<AuthRequest, AuthResponse> {
      return async (input: AuthRequest, next) => {
        // Extract token from Authorization header
        const authHeader = input.headers['authorization'] || input.headers['Authorization'] || ''
        let token: string | null = null

        if (authHeader.startsWith('Bearer ')) {
          token = authHeader.slice(7)
        } else if (authHeader.startsWith('ApiKey ')) {
          token = authHeader.slice(7)
        } else if (authHeader && !authHeader.includes(' ')) {
          // Bare token
          token = authHeader
        }

        if (!token) {
          return {
            status: 401,
            headers: { 'Content-Type': 'application/json' },
            body: { error: 'No authentication token provided' },
          }
        }

        const session = findSession(token)
        if (!session) {
          // Read it as a JWT of any configured JWT provider, by the rules authenticate uses.
          let foundSession: Session | null = null
          for (const [name, pConfig] of Object.entries(config.providers)) {
            if (pConfig.type !== 'jwt') continue
            const read = sessionOfToken(name, pConfig.secret, token)
            if (read.kind === 'ok') {
              foundSession = read.value
              storeSession(foundSession) // kept, so authorize and revoke know it
              break
            }
          }

          if (!foundSession) {
            return {
              status: 401,
              headers: { 'Content-Type': 'application/json' },
              body: { error: 'Invalid or expired token' },
            }
          }

          return next({ ...input, session: foundSession })
        }

        return next({ ...input, session })
      }
    },

    session(token: string): Session | null {
      return findSession(token)
    },

    on<E extends keyof AuthEventMap>(event: E, fn: (data: AuthEventMap[E]) => void): () => void {
      return events.on(event, fn)
    },
  }

  return system
}

export default { authSystem }
