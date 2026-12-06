/**
 * api-gateway --- Level 4
 *
 * External-facing HTTP service layer. Routes requests, applies middleware
 * (auth, CORS, rate-limit), caches responses, and supports graceful shutdown.
 *
 * Composes from:
 *   - Level-3 router     (request routing with path params)
 *   - Level-3 middleware  (interceptor chain)
 *   - Level-3 cache       (response caching)
 *   - Level-3 monitor     (request metrics and health)
 *   - Level-3 state-machine (gateway lifecycle)
 *   - Level-2 result      (Result type)
 *   - Level-2 emitter     (event system)
 */

import { router, type Router, type Params } from '../../level-3/router/router'
import { middleware as createMiddleware, type Middleware, type MiddlewareFn } from '../../level-3/middleware/middleware'
import { Cache, createCache } from '../../level-3/cache/cache'
import { monitor as createMonitor, type Monitor } from '../../level-3/monitor/monitor'
import { stateMachine, type Machine } from '../../level-3/state-machine/state-machine'
import { type Result, ok, err, isOk } from '../../level-2/result/index'
import { emitter as createEmitter, type Emitter } from '../../level-2/emitter/index'

// ---- Types ----

export interface CorsConfig {
  allowOrigins: string[]
  allowMethods?: string[]
  allowHeaders?: string[]
  maxAge?: number
}

export interface RateLimitConfig {
  windowMs: number
  max: number
}

export interface AuthConfig {
  /** Async function that validates a request and returns true/false */
  validate: (req: GatewayRequest) => Promise<boolean> | boolean
}

export interface RouteConfig {
  method: string
  path: string
  handler: RouteHandler
}

export interface MiddlewareConfig {
  name: string
  fn: MiddlewareFn<GatewayRequest, GatewayResponse>
}

export interface GatewayConfig {
  port?: number
  routes?: RouteConfig[]
  middleware?: MiddlewareConfig[]
  rateLimit?: RateLimitConfig
  cors?: CorsConfig
  auth?: AuthConfig
  cacheTtlMs?: number
  /** Which request headers tell one caller's cached answer from another's. Left out, the default, it is
   * every header: whatever header carries the credential, two callers never share an answer. A list
   * narrows it to those headers (authorization and cookie are always among them). Added 6 Dec 2026. */
  cacheVaryHeaders?: string[]
  /** The clock, in ms (added 29 Nov 2026). */
  now?: () => number
}

export interface GatewayRequest {
  method: string
  path: string
  headers: Record<string, string>
  body?: unknown
  params?: Params
  clientId?: string
  /** Attached by auth middleware */
  authenticated?: boolean
}

export interface GatewayResponse {
  status: number
  headers: Record<string, string>
  body: unknown
}

export type RouteHandler = (req: GatewayRequest) => GatewayResponse | Promise<GatewayResponse>

export type GatewayEventMap = {
  request: GatewayRequest
  response: { request: GatewayRequest; response: GatewayResponse; durationMs: number }
  error: { request: GatewayRequest; error: Error }
  start: void
  stop: void
}

export type GatewayEventName = keyof GatewayEventMap

export interface GatewayStatus {
  state: string
  uptime: number
  requests: number
  errors: number
  activeConnections: number
  cacheSize: number
}

export interface Gateway {
  start(): Promise<void>
  stop(): Promise<void>
  route(method: string, path: string, handler: RouteHandler): void
  use(mw: MiddlewareFn<GatewayRequest, GatewayResponse>): void
  status(): GatewayStatus
  handleRequest(req: GatewayRequest): Promise<GatewayResponse>
  on<E extends GatewayEventName>(event: E, fn: (data: GatewayEventMap[E]) => void): () => void
}

// ---- Rate limiter (sliding window per-client) ----

interface RateLimitEntry {
  timestamps: number[]
}

/** Exported for its tests (29 Nov 2026). */
export class RateLimiter {
  private readonly windowMs: number
  private readonly max: number
  private readonly clients = new Map<string, RateLimitEntry>()
  private checks = 0

  constructor(config: RateLimitConfig, private readonly clock: () => number = Date.now) {
    this.windowMs = config.windowMs
    this.max = config.max
  }

  check(clientId: string): boolean {
    const now = this.clock()
    const cutoff = now - this.windowMs
    // Every 1024 checks, the clients with nothing left in the window are dropped: they count as new ones anyway. Until 29 Nov 2026 a client was kept for ever once seen, so a stream of new clients (new addresses, or new x-client-id values where that header is read) grew it without end.
    if (++this.checks % 1024 === 0) {
      for (const [id, e] of this.clients) if (!e.timestamps.some(t => t > cutoff)) this.clients.delete(id)
    }
    let entry = this.clients.get(clientId)
    if (!entry) {
      entry = { timestamps: [] }
      this.clients.set(clientId, entry)
    }
    // Remove timestamps outside the window
    entry.timestamps = entry.timestamps.filter(t => t > cutoff)
    if (entry.timestamps.length >= this.max) {
      return false // rate limited
    }
    entry.timestamps.push(now)
    return true
  }
}

// ---- Factory ----

/** Create an API gateway with routing, middleware, caching, rate limiting, and CORS. */
export function apiGateway(config: GatewayConfig = {}): Gateway {
  const events: Emitter<GatewayEventMap> = createEmitter<GatewayEventMap>()

  // ---- State machine: starting -> running -> draining -> stopped ----
  const lifecycle = stateMachine({
    initial: 'stopped',
    states: {
      stopped: { on: { START: 'starting' } },
      starting: { on: { STARTED: 'running' } },
      running: { on: { STOP: 'draining' } },
      draining: { on: { DRAINED: 'stopped' } },
    },
  })

  // ---- Route registry ----
  type RouteKey = string // "METHOD:path"
  const routeHandlers = new Map<string, { path: string; handler: RouteHandler }>()
  // Per-method routers for efficient path matching without rebuilding per-request
  const methodRouters = new Map<string, Router<string, RouteHandler>>()

  function rebuildRouter(): void {
    // Group routes by method, then build one router per method
    const byMethod = new Map<string, { path: string; handler: RouteHandler }[]>()
    for (const [key, entry] of routeHandlers) {
      const method = key.split(':')[0]
      if (!byMethod.has(method)) byMethod.set(method, [])
      byMethod.get(method)!.push(entry)
    }
    methodRouters.clear()
    for (const [method, routes] of byMethod) {
      let builder = router<string, RouteHandler>()
      for (const route of routes) {
        builder = builder.route(route.path, (_input: string, _params: Params) => route.handler)
      }
      methodRouters.set(method, builder.build())
    }
  }

  // Register initial routes
  if (config.routes) {
    for (const r of config.routes) {
      const key = `${r.method.toUpperCase()}:${r.path}`
      routeHandlers.set(key, { path: r.path, handler: r.handler })
    }
  }

  // ---- Response cache ----
  const responseCache = createCache<string, GatewayResponse>({
    maxSize: 1000,
    ttlMs: config.cacheTtlMs ?? 0,
  })

  // ---- Rate limiter ----
  const rateLimiter = config.rateLimit ? new RateLimiter(config.rateLimit, config.now ?? Date.now) : null

  // ---- Metrics ----
  let startTime = 0
  let requestCount = 0
  let errorCount = 0
  let activeConnections = 0

  // ---- Monitor for health ----
  const healthMonitor = createMonitor(
    () => ({
      uptime: startTime > 0 ? Date.now() - startTime : 0,
      requests: requestCount,
      errors: errorCount,
      activeConnections,
    }),
    { intervalMs: 10000 },
  )

  // ---- Custom middleware stack ----
  const customMiddlewares: Array<MiddlewareFn<GatewayRequest, GatewayResponse>> = []
  if (config.middleware) {
    for (const m of config.middleware) {
      customMiddlewares.push(m.fn)
    }
  }

  // Cached middleware chain -- rebuilt when use() adds middleware
  let cachedChain: Middleware<GatewayRequest, GatewayResponse> | null = null

  // ---- Build CORS headers ----
  function corsHeaders(req: GatewayRequest): Record<string, string> {
    if (!config.cors) return {}
    const origin = req.headers['origin'] || req.headers['Origin'] || ''
    const allowed = config.cors.allowOrigins.includes('*') || config.cors.allowOrigins.includes(origin)
    if (!allowed) return {}
    const headers: Record<string, string> = {
      'Access-Control-Allow-Origin': config.cors.allowOrigins.includes('*') ? '*' : origin,
    }
    if (config.cors.allowMethods) {
      headers['Access-Control-Allow-Methods'] = config.cors.allowMethods.join(', ')
    }
    if (config.cors.allowHeaders) {
      headers['Access-Control-Allow-Headers'] = config.cors.allowHeaders.join(', ')
    }
    if (config.cors.maxAge !== undefined) {
      headers['Access-Control-Max-Age'] = String(config.cors.maxAge)
    }
    return headers
  }

  // ---- Build middleware chain (cached) ----
  function buildMiddlewareChain(): Middleware<GatewayRequest, GatewayResponse> {
    // Start with CORS middleware if configured (outermost)
    let chain: Middleware<GatewayRequest, GatewayResponse>

    if (config.cors) {
      chain = createMiddleware<GatewayRequest, GatewayResponse>(
        async (input, next) => {
          const resp = await next(input)
          const cors = corsHeaders(input)
          return { ...resp, headers: { ...resp.headers, ...cors } }
        },
      )
    } else {
      // Identity middleware to start the chain
      chain = createMiddleware<GatewayRequest, GatewayResponse>(
        async (input, next) => next(input),
      )
    }

    // Rate limiting middleware. It comes before auth, and a request auth then refuses has counted in
    // its client's window (decided 6 Dec 2026, Lean: gateway_refused_logins_are_limited): until then
    // it came after auth, so a client could try credentials at any rate.
    if (rateLimiter) {
      chain = chain.use(async (input, next) => {
        // Who is asking is what the host program says (the connection's address, or the user it has
        // authenticated), never the request's own `x-client-id` header, which until 30 Nov 2026
        // was believed: a caller chose its own bucket and had no limit.
        const clientId = input.clientId || 'anonymous'
        if (!rateLimiter.check(clientId)) {
          return {
            status: 429,
            headers: {
              'Content-Type': 'application/json',
              'Retry-After': String(Math.ceil((config.rateLimit!.windowMs) / 1000)),
            },
            body: { error: 'Too many requests' },
          }
        }
        return next(input)
      })
    }

    // Auth middleware
    if (config.auth) {
      chain = chain.use(async (input, next) => {
        // Skip auth for health endpoint
        if (input.path === '/health') {
          return next(input)
        }
        const valid = await config.auth!.validate(input)
        if (!valid) {
          return {
            status: 401,
            headers: { 'Content-Type': 'application/json' },
            body: { error: 'Unauthorized' },
          }
        }
        return next({ ...input, authenticated: true })
      })
    }

    // Custom middlewares
    for (const mw of customMiddlewares) {
      chain = chain.use(mw)
    }

    // Terminal handler middleware: route dispatch + caching
    chain = chain.use(async (input, _next) => {
      // Health endpoint
      if (input.path === '/health') {
        return {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
          body: {
            status: 'ok',
            uptime: startTime > 0 ? Date.now() - startTime : 0,
            requests: requestCount,
            errors: errorCount,
            activeConnections,
          },
        }
      }

      // Check response cache for GET requests
      // The cache key is the method, the full path and whatever identifies the caller, so one user's
      // answer never goes to another. Until 29 Nov 2026 it was the method and path only; until 6 Dec
      // 2026 only the authorization and cookie headers counted, so a caller identified by an
      // x-api-key header was served the first caller's answer.
      const wanted = config.cacheVaryHeaders
        ? new Set([...config.cacheVaryHeaders.map((h) => h.toLowerCase()), 'authorization', 'cookie'])
        : null
      const callerKey = Object.entries(input.headers)
        .map(([k, v]) => [k.toLowerCase(), String(v)] as [string, string])
        .filter(([k]) => wanted === null || wanted.has(k))
        .sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0))
      const cacheKey = JSON.stringify([input.method, input.path, callerKey])
      if (input.method === 'GET' && config.cacheTtlMs && config.cacheTtlMs > 0) {
        const cached = responseCache.get(cacheKey)
        if (cached.kind === 'some') {
          // Marked, as in Python and Go, on a copy, so the stored answer is not changed.
          return { ...cached.value, headers: { ...cached.value.headers, 'X-Cache': 'HIT' } }
        }
      }

      // Route matching: rebuild routers if needed
      if (methodRouters.size === 0) {
        rebuildRouter()
      }

      // Use the per-method router to match the path
      let matchedHandler: RouteHandler | null = null
      let matchedParams: Params = {}

      const methodRouter = methodRouters.get(input.method.toUpperCase())
      if (methodRouter) {
        const matchResult = methodRouter.match(input.path)
        if (matchResult.kind === 'ok') {
          const resolved = matchResult.value.handler(input.path, matchResult.value.params)
          matchedHandler = resolved as RouteHandler
          matchedParams = matchResult.value.params
        }
      }

      if (!matchedHandler) {
        return {
          status: 404,
          headers: { 'Content-Type': 'application/json' },
          body: { error: 'Not found' },
        }
      }

      try {
        const response = await matchedHandler({ ...input, params: matchedParams })

        // Only a 2xx answer is cached (until 29 Nov 2026 any was, so a passing 503 stayed).
        if (input.method === 'GET' && config.cacheTtlMs && config.cacheTtlMs > 0 &&
            response.status >= 200 && response.status < 300 &&
            // an answer that sets a cookie is one caller's own and is never stored (6 Dec 2026)
            !Object.keys(response.headers ?? {}).some((k) => k.toLowerCase() === 'set-cookie')) {
          responseCache.set(cacheKey, response)
        }

        return response
      } catch (handlerError) {
        errorCount++
        const error = handlerError instanceof Error ? handlerError : new Error(String(handlerError))
        events.emit('error', { request: input, error })
        return {
          status: 500,
          headers: { 'Content-Type': 'application/json' },
          body: { error: 'Internal server error' },
        }
      }
    })

    return chain
  }

  // ---- Request handler ----
  async function handleRequest(req: GatewayRequest): Promise<GatewayResponse> {
    const start = Date.now()
    requestCount++
    activeConnections++

    try {
      // Emit request event
      events.emit('request', req)

      // Check lifecycle state
      const currentState = lifecycle.state()
      if (currentState !== 'running') {
        const response: GatewayResponse = {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
          body: { error: 'Service unavailable', state: currentState },
        }
        return response
      }

      // /health answers before auth and the rate limit, as in Python and Go (until 29 Nov 2026 it
      // went through the rate limit).
      if (req.path === '/health') {
        return {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
          body: { status: 'ok', uptime: startTime > 0 ? Date.now() - startTime : 0, requests: requestCount,
            errors: errorCount, activeConnections },
        }
      }

      // CORS preflight
      if (req.method === 'OPTIONS' && config.cors) {
        const response: GatewayResponse = {
          status: 204,
          headers: { ...corsHeaders(req) },
          body: null,
        }
        return response
      }

      // Use cached middleware chain (rebuilt when use() adds middleware)
      if (!cachedChain) {
        cachedChain = buildMiddlewareChain()
      }
      const chain = cachedChain

      // Run the middleware chain
      const result = await chain.run(req)
      let response: GatewayResponse

      if (result.kind === 'ok') {
        response = result.value
      } else {
        errorCount++
        events.emit('error', { request: req, error: result.error })
        response = {
          status: 500,
          headers: { 'Content-Type': 'application/json' },
          body: { error: 'Internal server error' },
        }
      }

      const durationMs = Date.now() - start
      events.emit('response', { request: req, response, durationMs })
      return response
    } finally {
      activeConnections--
    }
  }

  // ---- Gateway object ----
  const gateway: Gateway = {
    async start(): Promise<void> {
      lifecycle.send('START')
      startTime = Date.now()
      rebuildRouter()
      healthMonitor.start()
      lifecycle.send('STARTED')
      events.emit('start', undefined as unknown as void)
    },

    async stop(): Promise<void> {
      lifecycle.send('STOP')
      healthMonitor.stop()

      // Wait for active connections to drain (with timeout)
      const drainStart = Date.now()
      const drainTimeout = 5000
      while (activeConnections > 0 && Date.now() - drainStart < drainTimeout) {
        await new Promise(resolve => setTimeout(resolve, 50))
      }

      responseCache.clear()
      lifecycle.send('DRAINED')
      events.emit('stop', undefined as unknown as void)
    },

    route(method: string, path: string, handler: RouteHandler): void {
      const key = `${method.toUpperCase()}:${path}`
      routeHandlers.set(key, { path, handler })
      methodRouters.clear() // invalidate cached routers
    },

    use(mw: MiddlewareFn<GatewayRequest, GatewayResponse>): void {
      customMiddlewares.push(mw)
      cachedChain = null // invalidate cached chain
    },

    status(): GatewayStatus {
      return {
        state: lifecycle.state(),
        uptime: startTime > 0 ? Date.now() - startTime : 0,
        requests: requestCount,
        errors: errorCount,
        activeConnections,
        cacheSize: responseCache.size(),
      }
    },

    handleRequest,

    on<E extends GatewayEventName>(event: E, fn: (data: GatewayEventMap[E]) => void): () => void {
      return events.on(event, fn)
    },
  }

  return gateway
}

export default { apiGateway }
