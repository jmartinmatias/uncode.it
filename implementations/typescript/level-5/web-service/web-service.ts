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
}

export type OrganHealth = 'healthy' | 'degraded' | 'unavailable'

export interface OrganHealthReport {
  name: string
  status: OrganHealth
  details?: Record<string, unknown>
}

export interface HealthReport {
  status: 'healthy' | 'degraded' | 'unhealthy'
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
      status: report.status === 'unhealthy' ? 503 : 200,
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

  const service: WebService = {
    async start(): Promise<void> {
      if (state !== 'stopped') return
      state = 'starting'

      // Start sequence: event-bus -> auth -> gateway -> pipelines -> workers
      // Event bus is already running (stateless start)
      bus.publish('service:starting', { name: config.name })

      // Start gateway
      await gw.start()
      startTime = Date.now()

      // Start pipelines (non-blocking)
      for (const [name, pipeline] of pipelines) {
        pipeline.start().catch((e) => {
          bus.publish('pipeline:error', { name, error: String(e) })
        })
      }

      state = 'running'
      bus.publish('service:started', { name: config.name })
    },

    async stop(): Promise<void> {
      if (state !== 'running') return
      state = 'stopping'
      bus.publish('service:stopping', { name: config.name })

      // Stop sequence: reverse of start (workers -> pipelines -> gateway -> auth -> event-bus)
      // Stop pipelines
      const pipelineStops: Promise<void>[] = []
      for (const [, pipeline] of pipelines) {
        pipelineStops.push(pipeline.stop())
      }
      await Promise.all(pipelineStops)

      // Stop gateway (graceful drain)
      await gw.stop()

      state = 'stopped'
      startTime = 0
      bus.publish('service:stopped', { name: config.name })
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

      // Aggregate: any unhealthy -> service unhealthy; any degraded -> service degraded
      const hasUnavailable = organs.some(o => o.status === 'unavailable')
      const hasDegraded = organs.some(o => o.status === 'degraded')
      const overallStatus: 'healthy' | 'degraded' | 'unhealthy' =
        hasUnavailable ? 'unhealthy' : hasDegraded ? 'degraded' : 'healthy'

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
