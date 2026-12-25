/**
 * federation --- Level 7 Primitive
 *
 * Multi-factory coordinator. Manages a pool of L6 factories, routes
 * build requests to the best-fit factory, cascades updates across
 * all member factories, and tracks cross-factory dependencies.
 *
 * Composes from:
 *   - Level-6 factory           (multiple instances — the pool)
 */

import { type Factory, type BuildResult } from '../../level-6/factory/factory'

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
  destroy(): void
}

export interface FederationConfig {
  /** Routing strategy: 'capability' matches by language/level, 'load' picks least-busy. */
  routingStrategy?: 'capability' | 'load' | 'domain'
  /** Maximum number of factories allowed in the pool. */
  maxFactories?: number
}

// ---- Implementation -------------------------------------------------------

export function federation(config: FederationConfig = {}): Federation {
  const { routingStrategy = 'capability', maxFactories = 100 } = config

  const pool = new Map<string, FactoryEntry>()
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  function emit<E extends FederationEventName>(event: E, data: FederationEventMap[E]): void {
    const handlers = eventHandlers.get(event)
    if (handlers) {
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make the
      // next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
      for (const h of [...handlers]) {
        try { Promise.resolve(h(data)).catch(() => {}) } catch { /* dropped, as the emitter does without onError, an async listener's error too */ }
      }
    }
  }

  // The rules proved in Lean (Level7.lean, `federation_*`). Until 29 Nov 2026, under 'load' the
  // busiest factory lost up to 10 points, so a degraded one that builds the language but not the
  // level scored below 0 and was never chosen, even when it was the only one that could build;
  // 'domain' boosted nothing more than 'capability'; the pool kept the caller's capabilities, so
  // changing them afterwards changed the routing.

  function eligible(entry: FactoryEntry, request: RouteRequest): boolean {
    return entry.health !== 'offline' && entry.capabilities.languages.includes(request.lang)
  }

  /** 10 for the language, 10 for the level, 20 for the domain (40 under 'domain'), 5 less when
   * degraded, and under 'load' less by the builds already routed to it. */
  function scoreFactory(entry: FactoryEntry, request: RouteRequest): number {
    let score = 10
    if (entry.capabilities.levels.includes(request.level)) score += 10
    if (request.domain && entry.capabilities.domain === request.domain) score += routingStrategy === 'domain' ? 40 : 20
    if (entry.health === 'degraded') score -= 5
    if (routingStrategy === 'load') score -= entry.buildCount
    return score
  }

  /** The first eligible factory with the best score; null when none is eligible. */
  function selectFactory(request: RouteRequest): FactoryEntry | null {
    let best: FactoryEntry | null = null
    for (const entry of pool.values()) {
      if (eligible(entry, request) && (best === null || scoreFactory(entry, request) > scoreFactory(best, request))) best = entry
    }
    return best
  }

  const instance: Federation = {
    addFactory(name: string, factoryInstance: Factory, capabilities: FactoryCapabilities): void {
      if (typeof name !== 'string' || name.length === 0) {
        throw new Error('Factory name must be a non-empty string')
      }
      if (pool.has(name)) {
        throw new Error(`Factory '${name}' already exists`)
      }
      if (!capabilities.languages || capabilities.languages.length === 0) {
        throw new Error('Factory must declare at least one language')
      }
      if (pool.size >= maxFactories) {
        throw new Error(`Pool is full (max ${maxFactories} factories)`)
      }

      pool.set(name, {
        name,
        factory: factoryInstance,
        capabilities: { ...capabilities, languages: [...capabilities.languages], levels: [...(capabilities.levels ?? [])] },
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
      if (!request || typeof request.lang !== 'string' || request.lang.length === 0) {
        throw new Error('RouteRequest must include a non-empty lang')
      }
      if (typeof request.level !== 'number') {
        throw new Error('RouteRequest must include a numeric level')
      }
      if (typeof request.primitive !== 'string' || request.primitive.length === 0) {
        throw new Error('RouteRequest must include a non-empty primitive')
      }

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
        if (result.ok) {
          emit('request:completed', { factory: entry.name, request, ok: true })
        } else {
          emit('request:failed', { factory: entry.name, request, error: result.error || 'build failed' })
        }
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

      const settled = await Promise.allSettled(
        Array.from(pool.entries()).map(async ([name, entry]) => {
          try {
            // Health check: verify factory is responsive
            if (update.type === 'health-check') {
              entry.factory.status()
              entry.health = 'healthy'
            }
            emit('broadcast:applied', { factory: name, type: update.type })
            return { factory: name, applied: true } as BroadcastResult
          } catch (e) {
            const error = e instanceof Error ? e.message : String(e)
            entry.health = 'degraded'
            return { factory: name, applied: false, error } as BroadcastResult
          }
        })
      )

      return settled.map(s => s.status === 'fulfilled' ? s.value : { factory: 'unknown', applied: false, error: String((s as PromiseRejectedResult).reason) })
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
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      handlers.push(entry)
      return () => {
        const idx = handlers.indexOf(entry)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },

    destroy(): void {
      pool.clear()
      eventHandlers.clear()
    },
  }

  return instance
}
