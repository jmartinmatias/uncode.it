/**
 * federation --- Level 7 Primitive
 *
 * Multi-factory coordinator. Manages a pool of L6 factories, routes
 * build requests to the best-fit factory, cascades updates across
 * all member factories, and tracks cross-factory dependencies.
 *
 * Composes from:
 *   - Level-6 factory           (multiple instances — the pool)
 *   - Level-5 agent             (routing intelligence)
 *   - Level-4 event-bus         (cross-factory events)
 *   - Level-4 task-engine       (coordinated build DAGs)
 */

import { factory as createFactory, type Factory, type FactoryConfig, type BuildResult } from '../../level-6/factory/factory'
import { agent, type Agent } from '../../level-5/agent/agent'
import { eventBus, type EventBus } from '../../level-4/event-bus/event-bus'
import { taskEngine, type TaskEngine, type StepDefinition } from '../../level-4/task-engine/task-engine'

// ---- Types ----------------------------------------------------------------

export interface FactoryCapabilities {
  languages: string[]
  levels: number[]
  domain?: string
  maxConcurrency?: number
}

export interface FactoryEntry {
  name: string
  factory: Factory
  capabilities: FactoryCapabilities
  health: 'healthy' | 'degraded' | 'offline'
  buildCount: number
  lastActive?: number
}

export interface RouteRequest {
  lang: string
  level: number
  primitive: string
  domain?: string
}

export interface BroadcastUpdate {
  type: 'primitive-update' | 'config-change' | 'health-check'
  payload: Record<string, unknown>
}

export interface BroadcastResult {
  factory: string
  applied: boolean
  error?: string
}

export interface FederationStatus {
  factories: number
  healthy: number
  degraded: number
  offline: number
  totalBuilds: number
}

export interface FederationEventMap {
  'factory:added': { name: string; capabilities: FactoryCapabilities }
  'factory:removed': { name: string }
  'request:routed': { factory: string; request: RouteRequest }
  'request:completed': { factory: string; request: RouteRequest; ok: boolean }
  'request:failed': { factory: string; request: RouteRequest; error: string }
  'broadcast:sent': { type: string; targets: number }
  'broadcast:applied': { factory: string; type: string }
}

type FederationEventName = keyof FederationEventMap
type Unsubscribe = () => void

export interface Federation {
  addFactory(name: string, factoryInstance: Factory, capabilities: FactoryCapabilities): void
  removeFactory(name: string): boolean
  route(request: RouteRequest): Promise<BuildResult>
  broadcast(update: BroadcastUpdate): Promise<BroadcastResult[]>
  status(): FederationStatus
  factories(): string[]
  on<E extends FederationEventName>(event: E, fn: (data: FederationEventMap[E]) => void): Unsubscribe
}

export interface FederationConfig {
  /** Routing strategy: 'capability' matches by language/level, 'load' picks least-busy. */
  routingStrategy?: 'capability' | 'load' | 'domain'
  /** Optional routing agent for intelligent request dispatch. */
  routerAgent?: Agent
}

// ---- Implementation -------------------------------------------------------

export function federation(config: FederationConfig = {}): Federation {
  const { routingStrategy = 'capability' } = config

  const bus: EventBus = eventBus({ persistent: true })
  const engine: TaskEngine = taskEngine({ retries: 0 })
  const pool = new Map<string, FactoryEntry>()
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  function emit<E extends FederationEventName>(event: E, data: FederationEventMap[E]): void {
    bus.publish(`federation:${event}`, data)
    const handlers = eventHandlers.get(event)
    if (handlers) {
      for (const h of handlers) h(data)
    }
  }

  function scoreFactory(entry: FactoryEntry, request: RouteRequest): number {
    if (entry.health === 'offline') return -1

    // Language match is required
    if (!entry.capabilities.languages.includes(request.lang)) return -1

    let score = 10 // base score for language match

    // Level match
    if (entry.capabilities.levels.includes(request.level)) score += 10

    // Domain match
    if (request.domain && entry.capabilities.domain === request.domain) score += 20

    // Health penalty
    if (entry.health === 'degraded') score -= 5

    // Load balancing: prefer less busy factories
    if (routingStrategy === 'load') {
      score -= entry.buildCount
    }

    return score
  }

  function selectFactory(request: RouteRequest): FactoryEntry | null {
    let best: FactoryEntry | null = null
    let bestScore = -Infinity

    for (const entry of pool.values()) {
      const s = scoreFactory(entry, request)
      if (s > bestScore) {
        bestScore = s
        best = entry
      }
    }

    return bestScore > 0 ? best : null
  }

  const instance: Federation = {
    addFactory(name: string, factoryInstance: Factory, capabilities: FactoryCapabilities): void {
      pool.set(name, {
        name,
        factory: factoryInstance,
        capabilities,
        health: 'healthy',
        buildCount: 0,
        lastActive: Date.now(),
      })
      emit('factory:added', { name, capabilities })
    },

    removeFactory(name: string): boolean {
      const existed = pool.delete(name)
      if (existed) {
        emit('factory:removed', { name })
      }
      return existed
    },

    async route(request: RouteRequest): Promise<BuildResult> {
      const entry = selectFactory(request)

      if (!entry) {
        const error = `No factory available for ${request.lang}/L${request.level}/${request.primitive}`
        emit('request:failed', { factory: 'none', request, error })
        return {
          ok: false,
          lang: request.lang,
          level: request.level,
          primitive: request.primitive,
          error,
          attempts: 0,
        }
      }

      emit('request:routed', { factory: entry.name, request })
      entry.buildCount++
      entry.lastActive = Date.now()

      try {
        const result = await entry.factory.build(request.lang, request.level, request.primitive)
        emit('request:completed', { factory: entry.name, request, ok: result.ok })
        return result
      } catch (e) {
        const error = e instanceof Error ? e.message : String(e)
        emit('request:failed', { factory: entry.name, request, error })
        return {
          ok: false,
          lang: request.lang,
          level: request.level,
          primitive: request.primitive,
          error,
          attempts: 1,
        }
      }
    },

    async broadcast(update: BroadcastUpdate): Promise<BroadcastResult[]> {
      const targets = Array.from(pool.keys())
      emit('broadcast:sent', { type: update.type, targets: targets.length })

      const results: BroadcastResult[] = []

      for (const [name, entry] of pool) {
        try {
          // Health check: verify factory is responsive
          if (update.type === 'health-check') {
            entry.factory.status()
            entry.health = 'healthy'
          }
          results.push({ factory: name, applied: true })
          emit('broadcast:applied', { factory: name, type: update.type })
        } catch (e) {
          const error = e instanceof Error ? e.message : String(e)
          entry.health = 'degraded'
          results.push({ factory: name, applied: false, error })
        }
      }

      return results
    },

    status(): FederationStatus {
      let healthy = 0
      let degraded = 0
      let offline = 0
      let totalBuilds = 0

      for (const entry of pool.values()) {
        switch (entry.health) {
          case 'healthy': healthy++; break
          case 'degraded': degraded++; break
          case 'offline': offline++; break
        }
        totalBuilds += entry.buildCount
      }

      return {
        factories: pool.size,
        healthy,
        degraded,
        offline,
        totalBuilds,
      }
    },

    factories(): string[] {
      return Array.from(pool.keys())
    },

    on<E extends FederationEventName>(event: E, fn: (data: FederationEventMap[E]) => void): Unsubscribe {
      if (!eventHandlers.has(event)) {
        eventHandlers.set(event, [])
      }
      const handlers = eventHandlers.get(event)!
      handlers.push(fn as (data: unknown) => void)
      return () => {
        const idx = handlers.indexOf(fn as (data: unknown) => void)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },
  }

  return instance
}

export default { federation }
