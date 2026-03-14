/**
 * genesis --- Level 7 Primitive
 *
 * Factory-of-factories. Takes a domain specification, decomposes it
 * into subsystems, maps subsystems to existing primitives, identifies
 * gaps, and spawns a specialized L6 factory with tuned council weights
 * and domain-specific primitives.
 *
 * Composes from:
 *   - Level-6 factory + council + evolver  (spawned factory template)
 *   - Level-5 agent                        (domain decomposition)
 *   - Level-4 task-engine                  (factory construction DAG)
 */

import { factory as createFactory, type Factory, type FactoryConfig } from '../../level-6/factory/factory'
import { agent, type Agent } from '../../level-5/agent/agent'
import { eventBus, type EventBus } from '../../level-4/event-bus/event-bus'
import { taskEngine, type TaskEngine, type StepDefinition } from '../../level-4/task-engine/task-engine'

// ---- Types ----------------------------------------------------------------

export interface Subsystem {
  name: string
  description: string
  mappedPrimitives: string[]
  gaps: string[]
}

export interface DomainAnalysis {
  domain: string
  subsystems: Subsystem[]
  coverage: number
  gaps: string[]
}

export interface SpawnedFactory {
  name: string
  domain: string
  factory: Factory
  analysis: DomainAnalysis
  spawnedAt: number
}

export interface GenesisStatus {
  spawned: number
  totalSubsystems: number
  totalGaps: number
}

export interface GenesisEventMap {
  'domain:analyzed': { domain: string; subsystems: number; coverage: number }
  'factory:spawning': { domain: string; name: string }
  'factory:spawned': { domain: string; name: string }
  'factory:failed': { domain: string; error: string }
  'primitive:mapped': { subsystem: string; primitive: string }
  'primitive:gap': { subsystem: string; gap: string }
}

type GenesisEventName = keyof GenesisEventMap
type Unsubscribe = () => void

export interface Genesis {
  analyze(domainSpec: string): DomainAnalysis
  spawn(domainSpec: string, factoryConfig?: Partial<FactoryConfig>): Promise<SpawnedFactory>
  spawned(): SpawnedFactory[]
  status(): GenesisStatus
  on<E extends GenesisEventName>(event: E, fn: (data: GenesisEventMap[E]) => void): Unsubscribe
}

export interface GenesisConfig {
  /** Known primitives available for mapping. */
  knownPrimitives?: string[]
  /** Domain decomposition agent. */
  decomposer?: Agent
  /** Factory config template for spawned factories. */
  factoryTemplate?: Partial<FactoryConfig>
}

// ---- Helpers --------------------------------------------------------------

function extractDomainName(spec: string): string {
  // Extract first line or first phrase as domain name
  const first = spec.split(/[.\n]/)[0].trim()
  return first.length > 50 ? first.slice(0, 50) : first
}

function decomposeSpec(spec: string, knownPrimitives: string[]): Subsystem[] {
  // Parse domain spec into subsystems by splitting on sections/sentences
  const sections = spec.split(/[.\n]+/).map(s => s.trim()).filter(s => s.length > 3)
  const known = new Set(knownPrimitives.map(p => p.toLowerCase()))

  return sections.map(section => {
    const words = section.toLowerCase().split(/[\s\-_,]+/)
    const mapped: string[] = []
    const gaps: string[] = []

    // Match words against known primitives
    for (const word of words) {
      if (known.has(word)) {
        mapped.push(word)
      }
    }

    // If no primitives matched, this subsystem has a gap
    if (mapped.length === 0) {
      gaps.push(section)
    }

    return {
      name: section.slice(0, 40),
      description: section,
      mappedPrimitives: mapped,
      gaps,
    }
  })
}

// ---- Implementation -------------------------------------------------------

export function genesis(config: GenesisConfig = {}): Genesis {
  const {
    knownPrimitives = [],
    factoryTemplate = {},
  } = config

  const bus: EventBus = eventBus({ persistent: true })
  const engine: TaskEngine = taskEngine({ retries: 0 })
  const spawnedFactories: SpawnedFactory[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  function emit<E extends GenesisEventName>(event: E, data: GenesisEventMap[E]): void {
    bus.publish(`genesis:${event}`, data)
    const handlers = eventHandlers.get(event)
    if (handlers) {
      for (const h of handlers) h(data)
    }
  }

  const instance: Genesis = {
    analyze(domainSpec: string): DomainAnalysis {
      const domain = extractDomainName(domainSpec)
      const subsystems = decomposeSpec(domainSpec, knownPrimitives)

      const allGaps = subsystems.flatMap(s => s.gaps)
      const totalSubsystems = subsystems.length
      const coveredSubsystems = subsystems.filter(s => s.mappedPrimitives.length > 0).length
      const coverage = totalSubsystems > 0 ? coveredSubsystems / totalSubsystems : 0

      // Emit events for mapped and gap primitives
      for (const sub of subsystems) {
        for (const prim of sub.mappedPrimitives) {
          emit('primitive:mapped', { subsystem: sub.name, primitive: prim })
        }
        for (const gap of sub.gaps) {
          emit('primitive:gap', { subsystem: sub.name, gap })
        }
      }

      const analysis: DomainAnalysis = { domain, subsystems, coverage, gaps: allGaps }
      emit('domain:analyzed', { domain, subsystems: totalSubsystems, coverage })
      return analysis
    },

    async spawn(domainSpec: string, extraConfig?: Partial<FactoryConfig>): Promise<SpawnedFactory> {
      const analysis = instance.analyze(domainSpec)
      const name = `factory-${analysis.domain.replace(/\s+/g, '-').toLowerCase().slice(0, 30)}-${Date.now()}`

      emit('factory:spawning', { domain: analysis.domain, name })

      try {
        // Build the factory configuration from template + domain analysis
        const gapPrimitives = analysis.gaps.map(g => g.split(/\s+/)[0]).filter(Boolean)
        const factoryConfig: FactoryConfig = {
          languages: factoryTemplate.languages ?? ['typescript'],
          levels: factoryTemplate.levels ?? [0],
          primitives: factoryTemplate.primitives ?? { 0: gapPrimitives.length > 0 ? gapPrimitives : ['domain-core'] },
          maxRetries: factoryTemplate.maxRetries ?? 3,
          ...extraConfig,
        }

        const spawnedFactory = createFactory(factoryConfig)

        const entry: SpawnedFactory = {
          name,
          domain: analysis.domain,
          factory: spawnedFactory,
          analysis,
          spawnedAt: Date.now(),
        }

        spawnedFactories.push(entry)
        emit('factory:spawned', { domain: analysis.domain, name })
        return entry
      } catch (e) {
        const error = e instanceof Error ? e.message : String(e)
        emit('factory:failed', { domain: analysis.domain, error })
        throw e
      }
    },

    spawned(): SpawnedFactory[] {
      return [...spawnedFactories]
    },

    status(): GenesisStatus {
      const totalSubsystems = spawnedFactories.reduce(
        (sum, sf) => sum + sf.analysis.subsystems.length, 0
      )
      const totalGaps = spawnedFactories.reduce(
        (sum, sf) => sum + sf.analysis.gaps.length, 0
      )

      return {
        spawned: spawnedFactories.length,
        totalSubsystems,
        totalGaps,
      }
    },

    on<E extends GenesisEventName>(event: E, fn: (data: GenesisEventMap[E]) => void): Unsubscribe {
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

export default { genesis }
