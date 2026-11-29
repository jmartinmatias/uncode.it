/**
 * web-service --- Level 5 Organism
 *
 * Complete web application. Zero new code -- pure composition of Level 4 organs.
 * Routes, auth, background pipelines, event-driven communication, workflows,
 * notifications. start/stop/status/health.
 *
 * Composes from:
 *   - Level-4 api-gateway       (HTTP interface, routing, middleware)
 *   - Level-4 auth-system       (authentication and authorization)
 *   - Level-4 data-pipeline     (background data processing)
 *   - Level-4 event-bus         (internal communication)
 *   - Level-4 task-engine       (workflow orchestration)
 *   - Level-4 notification-system (user notifications)
 */

import { apiGateway, type Gateway, type GatewayRequest, type GatewayResponse, type RouteConfig, type GatewayConfig } from '../../level-4/api-gateway/api-gateway'
import { authSystem, type AuthSystem, type AuthSystemConfig, type Session } from '../../level-4/auth-system/auth-system'
import { dataPipeline, type DataPipeline, type DataPipelineConfig } from '../../level-4/data-pipeline/data-pipeline'
import { eventBus, type EventBus, type EventBusOptions } from '../../level-4/event-bus/event-bus'
import { taskEngine, type TaskEngine, type WorkflowConfig, type StepDefinition } from '../../level-4/task-engine/task-engine'
import { notificationSystem, type NotificationSystem, type NotificationSystemConfig } from '../../level-4/notification-system/notification-system'

// ---- Types ----

export interface WebServiceRouteConfig {
  method: string
  path: string
  handler: (req: GatewayRequest) => GatewayResponse | Promise<GatewayResponse>
  auth?: boolean
  roles?: string[]
}

export interface WebServicePipelineConfig {
  name: string
  pipeline: DataPipelineConfig
}

export interface WebServiceWorkflowConfig {
  name: string
  steps: StepDefinition[]
}

export interface WebServiceConfig {
  name: string
  port?: number
  routes?: WebServiceRouteConfig[]
  auth?: AuthSystemConfig
  pipelines?: WebServicePipelineConfig[]
  workflows?: WebServiceWorkflowConfig[]
  notifications?: NotificationSystemConfig
  eventBus?: EventBusOptions
  gateway?: Partial<GatewayConfig>
  /** More parts to start after the built-in ones, in order (added 29 Nov 2026). */
  organs?: Organ[]
}

/** A part of the service: started in order, stopped in reverse. */
export interface Organ {
  name: string
  start(): void | Promise<void>
  stop(): void | Promise<void>
  healthy?(): boolean
}

/** A part failed to start; the parts started before it were stopped again. */
export class ServiceStartError extends Error {
  constructor(readonly organ: string, readonly cause: unknown) {
    super(`${organ} failed to start: ${cause instanceof Error ? cause.message : String(cause)}`)
  }
}

/** Parts that failed to stop; every other part was stopped. */
export class ServiceStopError extends Error {
  constructor(readonly failures: { organ: string; error: unknown }[]) {
    super(`failed to stop: ${failures.map((f) => f.organ).join(', ')}`)
  }
}

export type OrganHealth = 'healthy' | 'degraded' | 'unavailable'

export interface OrganHealthReport {
  name: string
  status: OrganHealth
  details?: Record<string, unknown>
}

export interface HealthReport {
  /** 'stopped' while the service is not running (it was 'unhealthy' until 29 Nov 2026). */
  status: 'healthy' | 'degraded' | 'stopped'
  uptime: number
  organs: OrganHealthReport[]
}

export interface ServiceStatus {
  name: string
  state: 'stopped' | 'starting' | 'running' | 'stopping'
  uptime: number
  requests: number
  errors: number
  pipelines: number
  workflows: number
}

export interface WebService {
  start(): Promise<void>
  stop(): Promise<void>
  status(): ServiceStatus
  health(): HealthReport
  gateway: Gateway
  auth: AuthSystem | null
  bus: EventBus
  engine: TaskEngine
  notifications: NotificationSystem | null
}

// ---- Factory ----

/** Create a web service composing gateway, auth, pipeline, event bus, and task engine. */
export function webService(config: WebServiceConfig): WebService {
  let state: 'stopped' | 'starting' | 'running' | 'stopping' = 'stopped'
  let startTime = 0

  // 1. Event bus -- backbone of internal communication
  const bus = eventBus(config.eventBus ?? { persistent: true })

  // 2. Auth system
  const auth = config.auth ? authSystem(config.auth) : null

  // Helper: extract auth token from request (single source of truth)
  function extractToken(req: GatewayRequest): string | undefined {
    return req.headers['authorization']?.replace(/^Bearer\s+/i, '')
      || req.headers['Authorization']?.replace(/^Bearer\s+/i, '')
      || undefined
  }

  // 3. API gateway
  const gatewayConfig: GatewayConfig = {
    port: config.port,
    ...(config.gateway ?? {}),
  }

  // Wire auth into gateway if configured
  if (auth) {
    gatewayConfig.auth = {
      validate: (req: GatewayRequest) => {
        const token = extractToken(req)
        if (!token) return false
        const session = auth.session(token)
        return session !== null
      },
    }
  }

  const gw = apiGateway(gatewayConfig)

  // Register routes with optional per-route auth/role checks
  if (config.routes) {
    for (const route of config.routes) {
      const originalHandler = route.handler
      const handler = async (req: GatewayRequest): Promise<GatewayResponse> => {
        // Per-route role checking
        if (route.roles && route.roles.length > 0 && auth) {
          const token = extractToken(req)
          if (token) {
            const session = auth.session(token)
            if (session) {
              const hasRole = route.roles!.some(r => session.roles.includes(r))
              if (!hasRole) {
                return { status: 403, headers: { 'Content-Type': 'application/json' }, body: { error: 'Forbidden' } }
              }
            }
          }
        }
        // Publish route event
        bus.publish('http:request', { method: req.method, path: req.path })
        const response = await originalHandler(req)
        bus.publish('http:response', { method: req.method, path: req.path, status: response.status })
        return response
      }
      gw.route(route.method, route.path, handler)
    }
  }

  // 4. Task engine -- workflow orchestration
  const engine = taskEngine(config.workflows ? { persistence: true } : {})

  // Register workflows
  if (config.workflows) {
    for (const wf of config.workflows) {
      engine.define(wf.name, wf.steps)
    }
  }

  // 5. Data pipelines
  const pipelines: Map<string, DataPipeline> = new Map()
  if (config.pipelines) {
    for (const pc of config.pipelines) {
      pipelines.set(pc.name, dataPipeline(pc.pipeline))
    }
  }

  // 6. Notification system
  const notifications = config.notifications ? notificationSystem(config.notifications) : null

  // Wire events -- all organs communicate through the bus
  gw.on('request', (req) => {
    bus.publish('gateway:request', req)
  })
  gw.on('error', (data) => {
    bus.publish('gateway:error', { path: data.request.path, error: data.error.message })
  })

  engine.on('workflow:complete', (data) => {
    bus.publish('workflow:complete', data)
    if (notifications) {
      notifications.send({
        to: 'system',
        template: 'workflow-complete',
        data: { workflowId: data.workflowId },
      }).catch((e) => {
        bus.publish('notification:error', { error: e instanceof Error ? e.message : String(e) })
      })
    }
  })
  engine.on('workflow:failed', (data) => {
    bus.publish('workflow:failed', data)
  })

  // Rate limiter for built-in diagnostic routes
  const rateLimiter = (() => {
    const windowMs = 60_000
    const maxRequests = 60
    const hits = new Map<string, { count: number; resetAt: number }>()

    return (routeKey: string): GatewayResponse | null => {
      const now = Date.now()
      let entry = hits.get(routeKey)
      if (!entry || now >= entry.resetAt) {
        entry = { count: 0, resetAt: now + windowMs }
        hits.set(routeKey, entry)
      }
      entry.count++
      if (entry.count > maxRequests) {
        return {
          status: 429,
          headers: { 'Content-Type': 'application/json', 'Retry-After': String(Math.ceil((entry.resetAt - now) / 1000)) },
          body: { error: 'Too Many Requests' },
        }
      }
      return null
    }
  })()

  // Health check route -- built-in (rate-limited)
  gw.route('GET', '/health', () => {
    const limited = rateLimiter('/health')
    if (limited) return limited
    const report = service.health()
    return {
      status: report.status === 'stopped' ? 503 : 200,
      headers: { 'Content-Type': 'application/json' },
      body: report,
    }
  })

  // Status route -- built-in (rate-limited)
  gw.route('GET', '/status', () => {
    const limited = rateLimiter('/status')
    if (limited) return limited
    return {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
      body: service.status(),
    }
  })

  // The parts, in start order: the built-in ones, then the config's.
  let started: Organ[] = []
  function organs(): Organ[] {
    const builtIn: Organ[] = [{ name: 'api-gateway', start: () => gw.start(), stop: () => gw.stop() }]
    for (const [name, pipeline] of pipelines) {
      builtIn.push({
        name: `data-pipeline:${name}`,
        start: () => { pipeline.start().catch((e) => bus.publish('pipeline:error', { name, error: String(e) })) },
        stop: () => pipeline.stop(),
      })
    }
    return [...builtIn, ...(config.organs ?? [])]
  }

  const service: WebService = {
    /**
     * Start the parts in order: gateway, pipelines (not awaited: a pipeline runs until its source
     * is done), then the config's parts. If a part fails to start, the parts started before it are
     * stopped again, last first, and ServiceStartError is thrown: the service is not running (rules
     * proved in Lean, Level5.lean, `ws_*`). Until 29 Nov 2026 a gateway that failed to start left the
     * service 'starting' for good, so it could never be started again.
     */
    async start(): Promise<void> {
      if (state !== 'stopped') return
      state = 'starting'
      bus.publish('service:starting', { name: config.name })
      started = []
      for (const organ of organs()) {
        try {
          await organ.start()
        } catch (e) {
          for (const done of [...started].reverse()) {
            try { await done.stop() } catch { /* stopping what had started, whatever fails */ }
          }
          started = []
          state = 'stopped'
          bus.publish('service:failed', { name: config.name, organ: organ.name })
          throw new ServiceStartError(organ.name, e)
        }
        started.push(organ)
      }
      startTime = Date.now()
      state = 'running'
      bus.publish('service:started', { name: config.name })
    },

    /**
     * Stop every started part in reverse order (graceful drain), even when one fails to stop; then
     * throw ServiceStopError naming those that failed. Until 29 Nov 2026 a pipeline that failed to
     * stop left the gateway running and the service 'stopping' for good.
     */
    async stop(): Promise<void> {
      if (state !== 'running') return
      state = 'stopping'
      bus.publish('service:stopping', { name: config.name })
      const failures: { organ: string; error: unknown }[] = []
      for (const organ of [...started].reverse()) {
        try { await organ.stop() } catch (e) { failures.push({ organ: organ.name, error: e }) }
      }
      started = []
      state = 'stopped'
      startTime = 0
      bus.publish('service:stopped', { name: config.name })
      if (failures.length > 0) throw new ServiceStopError(failures)
    },

    status(): ServiceStatus {
      const gwStatus = gw.status()
      return {
        name: config.name,
        state,
        uptime: startTime > 0 ? Date.now() - startTime : 0,
        requests: gwStatus.requests,
        errors: gwStatus.errors,
        pipelines: pipelines.size,
        workflows: config.workflows?.length ?? 0,
      }
    },

    health(): HealthReport {
      const organs: OrganHealthReport[] = []

      // Gateway health
      const gwStatus = gw.status()
      organs.push({
        name: 'api-gateway',
        status: gwStatus.state === 'running' ? 'healthy' : (state === 'running' ? 'degraded' : 'unavailable'),
        details: { state: gwStatus.state, requests: gwStatus.requests, errors: gwStatus.errors },
      })

      // Auth health
      if (auth) {
        organs.push({
          name: 'auth-system',
          status: 'healthy',
          details: {},
        })
      }

      // Event bus health
      organs.push({
        name: 'event-bus',
        status: 'healthy',
        details: { topics: bus.topics().length },
      })

      // Task engine health
      const running = engine.list({ state: 'running' })
      const failedWfs = engine.list({ state: 'failed' })
      organs.push({
        name: 'task-engine',
        status: failedWfs.length > 0 ? 'degraded' : 'healthy',
        details: { running: running.length, failed: failedWfs.length },
      })

      // Pipeline health
      for (const [name, pipeline] of pipelines) {
        const ps = pipeline.status()
        organs.push({
          name: `data-pipeline:${name}`,
          status: ps.failed > 0 ? 'degraded' : 'healthy',
          details: { running: ps.running, processed: ps.processed, failed: ps.failed },
        })
      }

      // Notification health
      if (notifications) {
        organs.push({
          name: 'notification-system',
          status: 'healthy',
          details: {},
        })
      }

      // The config's parts
      for (const organ of config.organs ?? []) {
        let well = true
        try { well = organ.healthy ? organ.healthy() : true } catch { well = false }
        organs.push({ name: organ.name, status: state !== 'running' ? 'unavailable' : well ? 'healthy' : 'degraded' })
      }

      // Stopped while not running; else degraded while any part is not healthy.
      const overallStatus: 'healthy' | 'degraded' | 'stopped' =
        state !== 'running' ? 'stopped' : organs.every(o => o.status === 'healthy') ? 'healthy' : 'degraded'

      return {
        status: overallStatus,
        uptime: startTime > 0 ? Date.now() - startTime : 0,
        organs,
      }
    },

    gateway: gw,
    auth,
    bus,
    engine,
    notifications,
  }

  return service
}

export default { webService }
