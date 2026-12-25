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
 */

import { factory as createFactory, type Factory, type FactoryConfig } from '../../level-6/factory/factory'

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
  spawn(domainSpec: string, factoryConfig?: Partial<FactoryConfig>, existingAnalysis?: DomainAnalysis): Promise<SpawnedFactory>
  spawned(): SpawnedFactory[]
  status(): GenesisStatus
  on<E extends GenesisEventName>(event: E, fn: (data: GenesisEventMap[E]) => void): Unsubscribe
  destroy(): void
}

export interface GenesisConfig {
  /** Known primitives available for mapping. */
  knownPrimitives?: string[]
  /** Factory config template for spawned factories. */
  factoryTemplate?: Partial<FactoryConfig>
  /** Maximum number of factories that can be spawned (default 100). */
  maxSpawned?: number
}

// ---- Helpers --------------------------------------------------------------

/** Common words to skip when extracting primitive names from gap descriptions. */
const COMMON_WORDS = new Set([
  'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
  'of', 'with', 'by', 'from', 'is', 'it', 'as', 'be', 'was', 'are',
  'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
  'would', 'could', 'should', 'may', 'might', 'shall', 'can', 'need',
  'use', 'build', 'create', 'make', 'add', 'get', 'set', 'that', 'this',
  'not', 'no', 'so', 'if', 'then', 'than', 'too', 'very', 'just',
])

function extractDomainName(spec: string): string {
  // Extract first line or first phrase as domain name
  const first = spec.split(/[.\n]/)[0].trim()
  // Sanitize: keep only alphanumeric, spaces, hyphens, underscores
  const sanitized = first.replace(/[^a-zA-Z0-9\s\-_]/g, '')
  return sanitized.length > 50 ? sanitized.slice(0, 50) : sanitized
}

function extractGapPrimitive(gap: string): string | null {
  const words = gap.toLowerCase().split(/[\s\-_,]+/)
  // Filter to only lowercase alpha words, skip common words
  for (const word of words) {
    if (/^[a-z]+$/.test(word) && !COMMON_WORDS.has(word) && word.length > 1) {
      return word
    }
  }
  return null
}

/** The primitives a factory spawned from this analysis starts with: those of the gaps, each once
 * (until 29 Nov 2026 a gap primitive could come twice), or ['domain-core'] when there is none.
 * The rules are proved in Lean (Level7.lean, `genesis_*`). */
export function initialPrimitives(analysis: DomainAnalysis): string[] {
  const found: string[] = []
  for (const g of analysis.gaps) {
    const p = extractGapPrimitive(g)
    if (p !== null && !found.includes(p)) found.push(p)
  }
  return found.length > 0 ? found : ['domain-core']
}

function decomposeSpec(spec: string, knownSet: Set<string>): Subsystem[] {
  // Parse domain spec into subsystems by splitting on sections/sentences. A sentence is a subsystem
  // when it holds a word (a letter or a digit), however short. (6 Dec 2026: a sentence of three
  // characters or fewer was dropped, so the specs "CRM", "API" and "CRM.\nETL." were refused as
  // having no subsystem, and a longer sentence of signs only, "----", was one.)
  const sections = spec.split(/[.\n]+/).map(s => s.trim()).filter(s => /[\p{L}\p{N}]/u.test(s))

  return sections.map(section => {
    const words = section.toLowerCase().split(/[\s\-_,]+/)
    const mapped: string[] = []
    const gaps: string[] = []

    // Match words against known primitives, each once, in order (until 29 Nov 2026 a primitive
    // named twice was listed twice)
    for (const word of words) {
      if (knownSet.has(word) && !mapped.includes(word)) {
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
    maxSpawned = 100,
  } = config

  // Build the known primitives set once
  const knownSet = new Set(knownPrimitives.map(p => p.toLowerCase()))

  const spawnedFactories: SpawnedFactory[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  function emit<E extends GenesisEventName>(event: E, data: GenesisEventMap[E]): void {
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

  const instance: Genesis = {
    analyze(domainSpec: string): DomainAnalysis {
      if (!domainSpec || typeof domainSpec !== 'string' || domainSpec.trim().length === 0) {
        throw new Error('domainSpec must be a non-empty string')
      }

      const domain = extractDomainName(domainSpec)
      const subsystems = decomposeSpec(domainSpec, knownSet)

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

    async spawn(domainSpec: string, extraConfig?: Partial<FactoryConfig>, existingAnalysis?: DomainAnalysis): Promise<SpawnedFactory> {
      if (!domainSpec || typeof domainSpec !== 'string' || domainSpec.trim().length === 0) {
        throw new Error('domainSpec must be a non-empty string')
      }

      if (spawnedFactories.length >= maxSpawned) {
        throw new Error(`Maximum spawned factories (${maxSpawned}) reached`)
      }

      const analysis = existingAnalysis ?? instance.analyze(domainSpec)
      // Until 29 Nov 2026 a spec with no subsystem (only dots, or words of three letters) spawned a factory
      if (analysis.subsystems.length === 0) {
        throw new Error('domainSpec has no subsystem')
      }
      const name = `factory-${analysis.domain.replace(/\s+/g, '-').toLowerCase().slice(0, 30)}-${Date.now()}`

      emit('factory:spawning', { domain: analysis.domain, name })

      try {
        // Build the factory configuration from template + domain analysis
        const factoryConfig: FactoryConfig = {
          languages: factoryTemplate.languages ?? ['typescript'],
          levels: factoryTemplate.levels ?? [0],
          primitives: factoryTemplate.primitives ?? { 0: initialPrimitives(analysis) },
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
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      handlers.push(entry)
      return () => {
        const idx = handlers.indexOf(entry)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },

    destroy(): void {
      spawnedFactories.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
