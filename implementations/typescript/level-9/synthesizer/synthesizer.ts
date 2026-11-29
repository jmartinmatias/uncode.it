/**
 * synthesizer --- Level 9 Primitive
 *
 * Trans-domain creation engine. Accepts multiple knowledge domains, discovers
 * structural isomorphisms between them, identifies conceptual gaps, and
 * generates novel hybrid abstractions that blend insights from disparate
 * fields.
 *
 * Composes from:
 *   - Level-8 observer            (pattern detection across ecosystems)
 *   - Level-8 discoverer          (gap analysis and proposal generation)
 *   - Level-2 emitter pattern     (event emission)
 */

// ---- Types ----------------------------------------------------------------

/** A concept (primitive) within a domain. */
export interface DomainPrimitive {
  readonly name: string
  readonly description: string
  readonly properties: readonly string[]
}

/** A relationship between two primitives within a domain. */
export interface DomainRelationship {
  readonly from: string
  readonly to: string
  readonly type: 'composes' | 'transforms' | 'depends' | 'produces' | 'constrains'
  readonly strength: number
}

/** A knowledge domain with its own primitives and relationships. */
export interface Domain {
  readonly id: string
  readonly name: string
  readonly primitives: readonly DomainPrimitive[]
  readonly relationships: readonly DomainRelationship[]
}

/** A structural isomorphism between two domains. */
export interface Isomorphism {
  readonly domainA: string
  readonly domainB: string
  readonly mappings: readonly IsomorphismMapping[]
  readonly confidence: number
}

/** A single mapping within an isomorphism. */
export interface IsomorphismMapping {
  readonly primitiveA: string
  readonly primitiveB: string
  readonly sharedProperties: readonly string[]
  readonly structuralSimilarity: number
}

/** A gap identified in a domain -- something that exists in another domain but is missing here. */
export interface SynthesisGap {
  readonly targetDomain: string
  readonly sourceDomain: string
  readonly missingConcept: string
  readonly analogousConcept: string
  readonly reason: string
}

/** Discriminated union for hybrid abstraction types. */
export type HybridAbstraction =
  | FusionAbstraction
  | BridgeAbstraction
  | TransposeAbstraction

/** A fusion merges two concepts from different domains into one. */
export interface FusionAbstraction {
  readonly kind: 'fusion'
  readonly name: string
  readonly description: string
  readonly sourceDomains: readonly string[]
  readonly sourceConcepts: readonly string[]
  readonly novelty: number
  readonly utility: number
  readonly feasibility: number
}

/** A bridge creates a connector between two domain concepts. */
export interface BridgeAbstraction {
  readonly kind: 'bridge'
  readonly name: string
  readonly description: string
  readonly fromDomain: string
  readonly toDomain: string
  readonly fromConcept: string
  readonly toConcept: string
  readonly novelty: number
  readonly utility: number
  readonly feasibility: number
}

/** A transpose re-contextualises a concept from one domain in another. */
export interface TransposeAbstraction {
  readonly kind: 'transpose'
  readonly name: string
  readonly description: string
  readonly originalDomain: string
  readonly targetDomain: string
  readonly originalConcept: string
  readonly novelty: number
  readonly utility: number
  readonly feasibility: number
}

/** Snapshot of a synthesis run. */
export interface SynthesisSnapshot {
  readonly timestamp: number
  readonly domainsAnalyzed: number
  readonly isomorphisms: readonly Isomorphism[]
  readonly gaps: readonly SynthesisGap[]
  readonly abstractions: readonly HybridAbstraction[]
}

/** Status summary of the synthesizer. */
export interface SynthesizerStatus {
  readonly domains: number
  readonly totalIsomorphisms: number
  readonly totalGaps: number
  readonly totalAbstractions: number
  readonly snapshots: number
}

export interface SynthesizerEventMap {
  'isomorphism:found': { isomorphism: Isomorphism }
  'gap:identified': { gap: SynthesisGap }
  'abstraction:generated': { abstraction: HybridAbstraction }
  'synthesis:complete': { snapshot: SynthesisSnapshot }
}

type SynthesizerEventName = keyof SynthesizerEventMap
type Unsubscribe = () => void

export interface Synthesizer {
  /** Add a knowledge domain. */
  addDomain(domain: Domain): void
  /** Remove a domain by id. */
  removeDomain(id: string): boolean
  /** Find structural isomorphisms between all domain pairs. */
  findIsomorphisms(): readonly Isomorphism[]
  /** Identify gaps across domains. */
  identifyGaps(): readonly SynthesisGap[]
  /** Generate hybrid abstractions from isomorphisms and gaps. */
  generateAbstractions(): readonly HybridAbstraction[]
  /** Run full synthesis pipeline: isomorphisms -> gaps -> abstractions. */
  synthesize(): SynthesisSnapshot
  /** Get all snapshots collected so far. */
  snapshots(): readonly SynthesisSnapshot[]
  /** Current status. */
  status(): SynthesizerStatus
  /** Subscribe to events. */
  on<E extends SynthesizerEventName>(event: E, fn: (data: SynthesizerEventMap[E]) => void): Unsubscribe
  /** Tear down -- clears all state. */
  destroy(): void
}

export interface SynthesizerConfig {
  /** Minimum structural similarity to consider an isomorphism. Default 0.3. */
  readonly similarityThreshold?: number
  /** Maximum snapshots to retain. Default 50. */
  readonly maxSnapshots?: number
  /** Minimum novelty score to include an abstraction. Default 0.2. */
  readonly noveltyThreshold?: number
}

// ---- Pure helpers ---------------------------------------------------------

/**
 * Compute property overlap ratio between two primitives.
 */
const propertyOverlap = (a: readonly string[], b: readonly string[]): readonly string[] => {
  const setB = new Set(b)
  return a.filter(p => setB.has(p))
}

/**
 * Compute structural similarity between two domain primitives
 * based on shared properties.
 */
const structuralSimilarity = (a: DomainPrimitive, b: DomainPrimitive): number => {
  const shared = propertyOverlap(a.properties, b.properties)
  const totalUnique = new Set([...a.properties, ...b.properties]).size
  if (totalUnique === 0) return 0
  return shared.length / totalUnique
}

/**
 * Build a connectivity signature for a primitive within its domain.
 * Returns counts of each relationship type (in and out).
 */
const connectivitySignature = (
  primName: string,
  relationships: readonly DomainRelationship[],
): Map<string, number> => {
  const sig = new Map<string, number>()
  for (const rel of relationships) {
    if (rel.from === primName) {
      const key = `out:${rel.type}`
      sig.set(key, (sig.get(key) ?? 0) + 1)
    }
    if (rel.to === primName) {
      const key = `in:${rel.type}`
      sig.set(key, (sig.get(key) ?? 0) + 1)
    }
  }
  return sig
}

/**
 * Compute connectivity similarity between two primitives in their domains.
 */
const connectivitySimilarity = (
  primA: string,
  relsA: readonly DomainRelationship[],
  primB: string,
  relsB: readonly DomainRelationship[],
): number => {
  const sigA = connectivitySignature(primA, relsA)
  const sigB = connectivitySignature(primB, relsB)
  const allKeys = new Set([...sigA.keys(), ...sigB.keys()])
  if (allKeys.size === 0) return 0

  let matchScore = 0
  for (const key of allKeys) {
    const vA = sigA.get(key) ?? 0
    const vB = sigB.get(key) ?? 0
    if (vA > 0 && vB > 0) {
      matchScore += Math.min(vA, vB) / Math.max(vA, vB)
    }
  }
  return matchScore / allKeys.size
}

/**
 * Find structural isomorphisms between two domains.
 */
const findDomainIsomorphisms = (
  domA: Domain,
  domB: Domain,
  threshold: number,
): Isomorphism | null => {
  const mappings: IsomorphismMapping[] = []

  for (const pA of domA.primitives) {
    let bestMatch: IsomorphismMapping | null = null
    let bestScore = 0

    for (const pB of domB.primitives) {
      const propSim = structuralSimilarity(pA, pB)
      const connSim = connectivitySimilarity(
        pA.name, domA.relationships,
        pB.name, domB.relationships,
      )
      const combined = propSim * 0.6 + connSim * 0.4
      const shared = propertyOverlap(pA.properties, pB.properties)

      if (combined > bestScore && combined >= threshold) {
        bestScore = combined
        bestMatch = {
          primitiveA: pA.name,
          primitiveB: pB.name,
          sharedProperties: shared,
          structuralSimilarity: Math.round(combined * 1000) / 1000,
        }
      }
    }

    if (bestMatch) {
      mappings.push(bestMatch)
    }
  }

  if (mappings.length === 0) return null

  const avgConfidence = mappings.reduce((s, m) => s + m.structuralSimilarity, 0) / mappings.length

  return {
    domainA: domA.id,
    domainB: domB.id,
    mappings,
    confidence: Math.round(avgConfidence * 1000) / 1000,
  }
}

/**
 * Identify gaps: concepts in one domain that have no match in another.
 */
const findGaps = (
  domains: readonly Domain[],
  threshold: number,
): SynthesisGap[] => {
  const gaps: SynthesisGap[] = []

  for (let i = 0; i < domains.length; i++) {
    for (let j = 0; j < domains.length; j++) {
      if (i === j) continue
      const source = domains[i]
      const target = domains[j]

      for (const prim of source.primitives) {
        const hasMatch = target.primitives.some(tp => {
          const sim = structuralSimilarity(prim, tp)
          return sim >= threshold
        })

        if (!hasMatch) {
          gaps.push({
            targetDomain: target.id,
            sourceDomain: source.id,
            missingConcept: `${prim.name}-in-${target.id}`,
            analogousConcept: prim.name,
            reason: `Concept '${prim.name}' from '${source.id}' has no structural analog in '${target.id}'`,
          })
        }
      }
    }
  }

  return gaps
}

/**
 * Generate hybrid abstractions from isomorphisms and gaps.
 */
const generateHybridAbstractions = (
  isomorphisms: readonly Isomorphism[],
  gaps: readonly SynthesisGap[],
  noveltyThreshold: number,
): HybridAbstraction[] => {
  const abstractions: HybridAbstraction[] = []

  // Fusions from strong isomorphism mappings
  for (const iso of isomorphisms) {
    for (const mapping of iso.mappings) {
      if (mapping.structuralSimilarity >= 0.5) {
        const novelty = 1 - mapping.structuralSimilarity * 0.5
        const utility = mapping.structuralSimilarity
        const feasibility = (mapping.structuralSimilarity + 1) / 2
        if (novelty >= noveltyThreshold) {
          abstractions.push({
            kind: 'fusion',
            name: `${mapping.primitiveA}-${mapping.primitiveB}-fusion`,
            description: `Fusion of '${mapping.primitiveA}' (${iso.domainA}) and '${mapping.primitiveB}' (${iso.domainB}) leveraging shared structure`,
            sourceDomains: [iso.domainA, iso.domainB],
            sourceConcepts: [mapping.primitiveA, mapping.primitiveB],
            novelty: Math.round(novelty * 1000) / 1000,
            utility: Math.round(utility * 1000) / 1000,
            feasibility: Math.round(feasibility * 1000) / 1000,
          })
        }
      }
    }
  }

  // Bridges from weaker isomorphism mappings
  for (const iso of isomorphisms) {
    for (const mapping of iso.mappings) {
      if (mapping.structuralSimilarity > 0.2 && mapping.structuralSimilarity < 0.5) {
        const novelty = 0.7 + (0.5 - mapping.structuralSimilarity)
        const utility = 0.5 + mapping.structuralSimilarity * 0.3
        const feasibility = mapping.structuralSimilarity + 0.3
        if (novelty >= noveltyThreshold) {
          abstractions.push({
            kind: 'bridge',
            name: `${mapping.primitiveA}-to-${mapping.primitiveB}-bridge`,
            description: `Bridge connecting '${mapping.primitiveA}' (${iso.domainA}) to '${mapping.primitiveB}' (${iso.domainB})`,
            fromDomain: iso.domainA,
            toDomain: iso.domainB,
            fromConcept: mapping.primitiveA,
            toConcept: mapping.primitiveB,
            novelty: Math.round(novelty * 1000) / 1000,
            utility: Math.round(utility * 1000) / 1000,
            feasibility: Math.round(feasibility * 1000) / 1000,
          })
        }
      }
    }
  }

  // Transposes from gaps
  for (const gap of gaps) {
    const novelty = 0.8
    const utility = 0.6
    const feasibility = 0.5
    if (novelty >= noveltyThreshold) {
      abstractions.push({
        kind: 'transpose',
        name: `${gap.analogousConcept}-transposed-to-${gap.targetDomain}`,
        description: `Transposition of '${gap.analogousConcept}' from '${gap.sourceDomain}' into '${gap.targetDomain}'`,
        originalDomain: gap.sourceDomain,
        targetDomain: gap.targetDomain,
        originalConcept: gap.analogousConcept,
        novelty,
        utility,
        feasibility,
      })
    }
  }

  return abstractions
}

// ---- Implementation -------------------------------------------------------

/** Create a synthesizer for trans-domain creation. */
export const createSynthesizer = (config: SynthesizerConfig = {}): Synthesizer => {
  const {
    similarityThreshold = 0.3,
    maxSnapshots = 50,
    noveltyThreshold = 0.2,
  } = config

  const domains = new Map<string, Domain>()
  const collectedSnapshots: SynthesisSnapshot[] = []
  const allIsomorphisms: Isomorphism[] = []
  const allGaps: SynthesisGap[] = []
  const allAbstractions: HybridAbstraction[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends SynthesizerEventName>(event: E, data: SynthesizerEventMap[E]): void => {
    const handlers = eventHandlers.get(event)
    if (handlers) {
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make the
      // next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
      for (const h of [...handlers]) {
        try { h(data) } catch { /* dropped, as the emitter does without onError */ }
      }
    }
  }

  const instance: Synthesizer = {
    addDomain(domain: Domain): void {
      if (!domain.id || domain.id.length === 0) {
        throw new Error('Domain id must be a non-empty string')
      }
      if (domains.has(domain.id)) {
        throw new Error(`Domain '${domain.id}' already registered`)
      }
      domains.set(domain.id, domain)
    },

    removeDomain(id: string): boolean {
      return domains.delete(id)
    },

    findIsomorphisms(): readonly Isomorphism[] {
      const domainList = Array.from(domains.values())
      const found: Isomorphism[] = []

      for (let i = 0; i < domainList.length; i++) {
        for (let j = i + 1; j < domainList.length; j++) {
          const iso = findDomainIsomorphisms(domainList[i], domainList[j], similarityThreshold)
          if (iso) {
            found.push(iso)
            allIsomorphisms.push(iso)
            emit('isomorphism:found', { isomorphism: iso })
          }
        }
      }

      return found
    },

    identifyGaps(): readonly SynthesisGap[] {
      const domainList = Array.from(domains.values())
      const gaps = findGaps(domainList, similarityThreshold)
      for (const gap of gaps) {
        allGaps.push(gap)
        emit('gap:identified', { gap })
      }
      return gaps
    },

    generateAbstractions(): readonly HybridAbstraction[] {
      const abstractions = generateHybridAbstractions(allIsomorphisms, allGaps, noveltyThreshold)
      for (const abs of abstractions) {
        allAbstractions.push(abs)
        emit('abstraction:generated', { abstraction: abs })
      }
      return abstractions
    },

    synthesize(): SynthesisSnapshot {
      const isomorphisms = instance.findIsomorphisms()
      const gaps = instance.identifyGaps()
      const abstractions = instance.generateAbstractions()

      const snapshot: SynthesisSnapshot = {
        timestamp: Date.now(),
        domainsAnalyzed: domains.size,
        isomorphisms,
        gaps,
        abstractions,
      }

      collectedSnapshots.push(snapshot)
      if (collectedSnapshots.length > maxSnapshots) {
        collectedSnapshots.shift()
      }

      emit('synthesis:complete', { snapshot })
      return snapshot
    },

    snapshots(): readonly SynthesisSnapshot[] {
      return [...collectedSnapshots]
    },

    status(): SynthesizerStatus {
      return {
        domains: domains.size,
        totalIsomorphisms: allIsomorphisms.length,
        totalGaps: allGaps.length,
        totalAbstractions: allAbstractions.length,
        snapshots: collectedSnapshots.length,
      }
    },

    on<E extends SynthesizerEventName>(event: E, fn: (data: SynthesizerEventMap[E]) => void): Unsubscribe {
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
      domains.clear()
      collectedSnapshots.length = 0
      allIsomorphisms.length = 0
      allGaps.length = 0
      allAbstractions.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
