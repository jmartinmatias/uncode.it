/**
 * synthesizer --- Level 9 Primitive
 *
 * Takes domains, each a set of primitives with properties and the
 * relationships between them. For every two domains it maps primitives of the
 * first to primitives of the second, one to one, by how alike they are. A
 * primitive left without a partner is a gap. Each mapped pair gives a fusion
 * or a bridge, each gap a transposition into the other domain; of those that
 * are novel enough the most novel are kept, up to a cap.
 *
 * The rules are proved in Lean on a small model
 * (proofs/lean/Uncode/Level9.lean, synthesizer_*), and this code is compared
 * with those definitions by scripts/synthesizer_diff.py.
 *
 * Composes from:
 *   - Level-8 observer            (what is alike across ecosystems)
 *   - Level-8 discoverer          (gaps)
 *   - Level-2 emitter pattern     (event emission)
 */

// ---- Types ----------------------------------------------------------------

/** A concept (primitive) within a domain. Its properties are a set: one listed twice counts once. */
export interface DomainPrimitive {
  readonly name: string
  readonly description?: string
  readonly properties: readonly string[]
}

/** A relationship between two primitives within a domain. `strength` is not used. */
export interface DomainRelationship {
  readonly from: string
  readonly to: string
  readonly type: string
  readonly strength?: number
}

/** A knowledge domain with its own primitives and relationships. */
export interface Domain {
  readonly id: string
  readonly name: string
  readonly primitives: readonly DomainPrimitive[]
  readonly relationships: readonly DomainRelationship[]
}

/**
 * The mapping between two domains. `preserved` is how many relationships of
 * the first domain the mapping carries onto relationships of the second.
 * `exact` is true when no primitive of either domain is left out and every
 * relationship of each is one of the other.
 */
export interface Isomorphism {
  readonly domainA: string
  readonly domainB: string
  readonly mappings: readonly IsomorphismMapping[]
  readonly confidence: number
  readonly preserved: number
  readonly exact: boolean
}

/** A single mapping within an isomorphism. */
export interface IsomorphismMapping {
  readonly primitiveA: string
  readonly primitiveB: string
  readonly sharedProperties: readonly string[]
  readonly structuralSimilarity: number
}

/** A primitive of the source domain that the mapping to the target domain leaves out. */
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

/** The counts: the domains held, what the last calls found, the snapshots kept. */
export interface SynthesizerStatus {
  readonly domains: number
  readonly isomorphisms: number
  readonly gaps: number
  readonly abstractions: number
  readonly snapshots: number
}

export interface SynthesizerEventMap {
  'domain:added': { id: string }
  'domain:removed': { id: string }
  'isomorphism:found': { isomorphism: Isomorphism }
  'gap:identified': { gap: SynthesisGap }
  'abstraction:generated': { abstraction: HybridAbstraction }
  'synthesis:complete': { snapshot: SynthesisSnapshot }
}

type SynthesizerEventName = keyof SynthesizerEventMap
type Unsubscribe = () => void

export interface Synthesizer {
  /** Take a domain. One of the same id is replaced, and keeps its place in the order. */
  addDomain(domain: Domain): void
  /** Remove a domain by id. True exactly when it was there. */
  removeDomain(id: string): boolean
  /** The mapping of every two domains that has at least one pair. */
  findIsomorphisms(): readonly Isomorphism[]
  /** For every two domains, the primitives of each that the mapping leaves out. */
  identifyGaps(): readonly SynthesisGap[]
  /** The abstractions novel enough, most novel first, no more than maxAbstractions. */
  generateAbstractions(): readonly HybridAbstraction[]
  /** The three steps at once, kept as a snapshot. */
  synthesize(): SynthesisSnapshot
  /** What the last findIsomorphisms() or synthesize() found. */
  isomorphisms(): readonly Isomorphism[]
  /** What the last identifyGaps() or synthesize() found. */
  gaps(): readonly SynthesisGap[]
  /** What the last generateAbstractions() or synthesize() kept. */
  abstractions(): readonly HybridAbstraction[]
  /** The snapshots kept, oldest first: the newest maxSnapshots. */
  snapshots(): readonly SynthesisSnapshot[]
  /** Current status. */
  status(): SynthesizerStatus
  /** Subscribe to events. */
  on<E extends SynthesizerEventName>(event: E, fn: (data: SynthesizerEventMap[E]) => void): Unsubscribe
  /** Forget the domains, what was found, the snapshots and the listeners. */
  destroy(): void
}

/** A value that makes no sense counts as the default. */
export interface SynthesizerConfig {
  /** The least similarity, 0 to 1, for two primitives to be mapped. Default 0.3. */
  readonly similarityThreshold?: number
  /** The least novelty, 0 to 1, for an abstraction to be kept. Default 0.2. */
  readonly noveltyThreshold?: number
  /** The most abstractions kept by one call. Default 20. */
  readonly maxAbstractions?: number
  /** Maximum snapshots to retain. Default 50. */
  readonly maxSnapshots?: number
}

// ---- The model (Level9.lean) ------------------------------------------------
// Scores are whole thousandths in here, so that the three languages agree to the last digit.

/** syScore: six tenths of s/u plus four tenths of m/M, in thousandths, a half going up. */
const score = (s: number, u: number, m: number, M: number): number => {
  const u1 = Math.max(u, 1)
  const m1 = Math.max(M, 1)
  const num = 6 * s * m1 + 4 * m * u1
  const den = 10 * u1 * m1
  return Math.floor((2000 * num + den) / (2 * den))
}

type Signature = Map<string, number>

/** For each primitive, how many relationships of each type leave it and arrive at it. */
const signatures = (domain: Domain): Map<string, Signature> => {
  const sig = new Map<string, Signature>()
  for (const p of domain.primitives) sig.set(p.name, new Map())
  const bump = (name: string, key: string): void => {
    const s = sig.get(name)!
    s.set(key, (s.get(key) ?? 0) + 1)
  }
  for (const r of domain.relationships) {
    bump(r.from, JSON.stringify(['out', r.type]))
    bump(r.to, JSON.stringify(['in', r.type]))
  }
  return sig
}

/** sySim: the similarity of two primitives, in thousandths. */
const similarity = (pa: DomainPrimitive, pb: DomainPrimitive, sigA: Signature, sigB: Signature): number => {
  const propsB = new Set(pb.properties)
  const shared = pa.properties.filter(x => propsB.has(x)).length
  const union = pa.properties.length + pb.properties.length - shared
  let low = 0
  let high = 0
  for (const key of new Set([...sigA.keys(), ...sigB.keys()])) {
    const vA = sigA.get(key) ?? 0
    const vB = sigB.get(key) ?? 0
    low += Math.min(vA, vB)
    high += Math.max(vA, vB)
  }
  return score(shared, union, low, high)
}

type Pair = { readonly a: DomainPrimitive; readonly b: DomainPrimitive; readonly k: number }

/** syMap: each primitive of `a` in turn takes the best of `b` that is still free. */
const mapDomains = (a: Domain, b: Domain, threshold: number): Pair[] => {
  const sigA = signatures(a)
  const sigB = signatures(b)
  const used = new Set<string>()
  const pairs: Pair[] = []
  for (const pa of a.primitives) {
    let best: DomainPrimitive | null = null
    let bestK = 0
    for (const pb of b.primitives) {
      if (used.has(pb.name)) continue
      const k = similarity(pa, pb, sigA.get(pa.name)!, sigB.get(pb.name)!)
      if (k > bestK && k / 1000 >= threshold) {
        best = pb
        bestK = k
      }
    }
    if (best) {
      used.add(best.name)
      pairs.push({ a: pa, b: best, k: bestK })
    }
  }
  return pairs
}

const relKey = (from: string, to: string, type: string): string => JSON.stringify([from, to, type])

const isomorphismOf = (a: Domain, b: Domain, pairs: readonly Pair[]): Isomorphism => {
  const toB = new Map(pairs.map(p => [p.a.name, p.b.name]))
  const toA = new Map(pairs.map(p => [p.b.name, p.a.name]))
  const relsA = new Set(a.relationships.map(r => relKey(r.from, r.to, r.type)))
  const relsB = new Set(b.relationships.map(r => relKey(r.from, r.to, r.type)))
  const carried = a.relationships.filter(r =>
    toB.has(r.from) && toB.has(r.to) && relsB.has(relKey(toB.get(r.from)!, toB.get(r.to)!, r.type))).length
  const back = b.relationships.filter(r =>
    toA.has(r.from) && toA.has(r.to) && relsA.has(relKey(toA.get(r.from)!, toA.get(r.to)!, r.type))).length
  const total = pairs.reduce((s, p) => s + p.k, 0)
  return {
    domainA: a.id,
    domainB: b.id,
    mappings: pairs.map(p => {
      const propsB = new Set(p.b.properties)
      return {
        primitiveA: p.a.name,
        primitiveB: p.b.name,
        sharedProperties: p.a.properties.filter(x => propsB.has(x)),
        structuralSimilarity: p.k / 1000,
      }
    }),
    confidence: Math.floor((2 * total + pairs.length) / (2 * pairs.length)) / 1000,
    preserved: carried,
    exact: pairs.length === a.primitives.length && pairs.length === b.primitives.length &&
      carried === a.relationships.length && back === b.relationships.length,
  }
}

const gapOf = (source: Domain, target: Domain, name: string): SynthesisGap => ({
  targetDomain: target.id,
  sourceDomain: source.id,
  missingConcept: `${name}-in-${target.id}`,
  analogousConcept: name,
  reason: `Concept '${name}' from '${source.id}' has no partner in '${target.id}'`,
})

type Candidate = { readonly novelty: number; readonly abstraction: HybridAbstraction }

/** syOfPair: a fusion from a score of 500, a bridge above 200, else nothing. */
const ofPair = (a: Domain, b: Domain, pa: string, pb: string, k: number): Candidate[] => {
  if (k >= 500) {
    const novelty = 1000 - Math.floor(k / 2)
    return [{
      novelty,
      abstraction: {
        kind: 'fusion',
        name: `${pa}-${pb}-fusion`,
        description: `Fusion of '${pa}' (${a.id}) and '${pb}' (${b.id}) leveraging shared structure`,
        sourceDomains: [a.id, b.id],
        sourceConcepts: [pa, pb],
        novelty: novelty / 1000,
        utility: k / 1000,
        feasibility: Math.floor((k + 1001) / 2) / 1000,
      },
    }]
  }
  if (k > 200) {
    return [{
      novelty: 1200 - k,
      abstraction: {
        kind: 'bridge',
        name: `${pa}-to-${pb}-bridge`,
        description: `Bridge connecting '${pa}' (${a.id}) to '${pb}' (${b.id})`,
        fromDomain: a.id,
        toDomain: b.id,
        fromConcept: pa,
        toConcept: pb,
        novelty: (1200 - k) / 1000,
        utility: (500 + Math.floor((3 * k + 5) / 10)) / 1000,
        feasibility: (k + 300) / 1000,
      },
    }]
  }
  return []
}

const ofGap = (gap: SynthesisGap): Candidate => ({
  novelty: 800,
  abstraction: {
    kind: 'transpose',
    name: `${gap.analogousConcept}-transposed-to-${gap.targetDomain}`,
    description: `Transposition of '${gap.analogousConcept}' from '${gap.sourceDomain}' into '${gap.targetDomain}'`,
    originalDomain: gap.sourceDomain,
    targetDomain: gap.targetDomain,
    originalConcept: gap.analogousConcept,
    novelty: 0.8,
    utility: 0.6,
    feasibility: 0.5,
  },
})

export interface Analysis {
  readonly isomorphisms: Isomorphism[]
  readonly gaps: SynthesisGap[]
  readonly abstractions: HybridAbstraction[]
}

/**
 * The isomorphisms, the gaps and the abstractions of a list of domains, every
 * two of them in the order of the list (Level9.lean: syMap, syGapsA, syGapsB,
 * syCands, syKeep). The domains are taken as addDomain leaves them: no two
 * primitives of one name, no property or relationship twice.
 */
export const analyze = (
  domains: readonly Domain[],
  similarityThreshold = 0.3,
  noveltyThreshold = 0.2,
  maxAbstractions = 20,
): Analysis => {
  const isomorphisms: Isomorphism[] = []
  const gaps: SynthesisGap[] = []
  const fromPairs: Candidate[] = []
  for (let i = 0; i < domains.length; i++) {
    for (let j = i + 1; j < domains.length; j++) {
      const a = domains[i]
      const b = domains[j]
      const pairs = mapDomains(a, b, similarityThreshold)
      if (pairs.length > 0) isomorphisms.push(isomorphismOf(a, b, pairs))
      for (const p of pairs) fromPairs.push(...ofPair(a, b, p.a.name, p.b.name, p.k))
      const mappedA = new Set(pairs.map(p => p.a.name))
      const mappedB = new Set(pairs.map(p => p.b.name))
      for (const p of a.primitives) if (!mappedA.has(p.name)) gaps.push(gapOf(a, b, p.name))
      for (const p of b.primitives) if (!mappedB.has(p.name)) gaps.push(gapOf(b, a, p.name))
    }
  }
  const novel = [...fromPairs, ...gaps.map(ofGap)].filter(c => c.novelty / 1000 >= noveltyThreshold)
  novel.sort((x, y) => y.novelty - x.novelty) // stable: those of the same novelty stay in their order
  return { isomorphisms, gaps, abstractions: novel.slice(0, maxAbstractions).map(c => c.abstraction) }
}

const isText = (x: unknown): x is string => typeof x === 'string' && x.length > 0

/** The domain as it is kept: its own copy, each property once, each relationship once. Throws when it cannot be taken. */
const normal = (domain: Domain): Domain => {
  if (domain === null || domain === undefined || typeof domain !== 'object') {
    throw new Error('Domain must not be null or undefined')
  }
  if (!isText(domain.id)) throw new Error('Domain id must be a non-empty string')
  if (!isText(domain.name)) throw new Error('Domain name must be a non-empty string')
  const names = new Set<string>()
  const primitives: DomainPrimitive[] = []
  for (const p of domain.primitives ?? []) {
    if (!p || !isText(p.name)) throw new Error(`Domain '${domain.id}': a primitive name must be a non-empty string`)
    if (names.has(p.name)) throw new Error(`Domain '${domain.id}': two primitives are named '${p.name}'`)
    names.add(p.name)
    primitives.push({ name: p.name, description: p.description ?? '', properties: [...new Set(p.properties ?? [])] })
  }
  const seen = new Set<string>()
  const relationships: DomainRelationship[] = []
  for (const r of domain.relationships ?? []) {
    for (const end of [r?.from, r?.to]) {
      if (!names.has(end)) throw new Error(`Domain '${domain.id}': relationship end '${end}' is not one of its primitives`)
    }
    const key = relKey(r.from, r.to, r.type)
    if (seen.has(key)) continue
    seen.add(key)
    relationships.push({ ...r })
  }
  return { id: domain.id, name: domain.name, primitives, relationships }
}

const fraction = (x: unknown, fallback: number): number =>
  typeof x === 'number' && x >= 0 && x <= 1 ? x : fallback

const count = (x: unknown, fallback: number): number =>
  typeof x === 'number' && Number.isInteger(x) && x >= 1 ? x : fallback

// ---- Implementation -------------------------------------------------------

/** Create a synthesizer for trans-domain creation. */
export const createSynthesizer = (config: SynthesizerConfig = {}): Synthesizer => {
  const similarityThreshold = fraction(config?.similarityThreshold, 0.3)
  const noveltyThreshold = fraction(config?.noveltyThreshold, 0.2)
  const maxAbstractions = count(config?.maxAbstractions, 20)
  const maxSnapshots = count(config?.maxSnapshots, 50)

  const domains = new Map<string, Domain>()
  const collectedSnapshots: SynthesisSnapshot[] = []
  let lastIsomorphisms: Isomorphism[] = []
  let lastGaps: SynthesisGap[] = []
  let lastAbstractions: HybridAbstraction[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends SynthesizerEventName>(event: E, data: SynthesizerEventMap[E]): void => {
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

  const run = (): Analysis =>
    analyze(Array.from(domains.values()), similarityThreshold, noveltyThreshold, maxAbstractions)

  const instance: Synthesizer = {
    addDomain(domain: Domain): void {
      const kept = normal(domain)
      domains.set(kept.id, kept) // a Map keeps the place of a key that is set again
      emit('domain:added', { id: kept.id })
    },

    removeDomain(id: string): boolean {
      const had = domains.delete(id)
      if (had) emit('domain:removed', { id })
      return had
    },

    findIsomorphisms(): readonly Isomorphism[] {
      lastIsomorphisms = run().isomorphisms
      for (const iso of lastIsomorphisms) emit('isomorphism:found', { isomorphism: iso })
      return [...lastIsomorphisms]
    },

    identifyGaps(): readonly SynthesisGap[] {
      lastGaps = run().gaps
      for (const gap of lastGaps) emit('gap:identified', { gap })
      return [...lastGaps]
    },

    generateAbstractions(): readonly HybridAbstraction[] {
      lastAbstractions = run().abstractions
      for (const abs of lastAbstractions) emit('abstraction:generated', { abstraction: abs })
      return [...lastAbstractions]
    },

    synthesize(): SynthesisSnapshot {
      const found = run()
      lastIsomorphisms = found.isomorphisms
      lastGaps = found.gaps
      lastAbstractions = found.abstractions

      const snapshot: SynthesisSnapshot = {
        timestamp: Date.now(),
        domainsAnalyzed: domains.size,
        isomorphisms: [...found.isomorphisms],
        gaps: [...found.gaps],
        abstractions: [...found.abstractions],
      }

      collectedSnapshots.push(snapshot)
      if (collectedSnapshots.length > maxSnapshots) {
        collectedSnapshots.shift()
      }

      for (const iso of found.isomorphisms) emit('isomorphism:found', { isomorphism: iso })
      for (const gap of found.gaps) emit('gap:identified', { gap })
      for (const abs of found.abstractions) emit('abstraction:generated', { abstraction: abs })
      emit('synthesis:complete', { snapshot })
      return snapshot
    },

    isomorphisms(): readonly Isomorphism[] {
      return [...lastIsomorphisms]
    },

    gaps(): readonly SynthesisGap[] {
      return [...lastGaps]
    },

    abstractions(): readonly HybridAbstraction[] {
      return [...lastAbstractions]
    },

    snapshots(): readonly SynthesisSnapshot[] {
      return [...collectedSnapshots]
    },

    status(): SynthesizerStatus {
      return {
        domains: domains.size,
        isomorphisms: lastIsomorphisms.length,
        gaps: lastGaps.length,
        abstractions: lastAbstractions.length,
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
      lastIsomorphisms = []
      lastGaps = []
      lastAbstractions = []
      eventHandlers.clear()
    },
  }

  return instance
}
