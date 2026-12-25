/**
 * transcender --- Level 9 Primitive
 *
 * Takes the description of a domain that need not be software (its concepts and what each builds
 * on) and gives its structure: the concepts in layers, each layer building only on the layers
 * below it; the concepts no layer can be given to, because they build on each other in a circle;
 * the software primitive nearest to each concept; and one spec item for each layered concept.
 *
 * Rewritten 7 Dec 2026 to the one design of the three languages
 * (specs/level-9/transcender/SPEC.md). Until then this file took the concepts out of the words of
 * a free text and put each in a layer by the look of the word ('sauce builds on heat' gave the
 * concepts 'sauce', 'heat' and 'builds', all three in one layer), and a mapping could have a
 * confidence above 1.
 *
 * The rules are proved in Lean on a small model (proofs/lean/Uncode/Level9.lean, `transcender_*`).
 * This code is tested against them and compared with the Lean definitions; it is not proved.
 */

// ---- Types ----------------------------------------------------------------

export const BUILDS_ON = 'builds-on'

export const LAYER_NAMES: readonly string[] = ['axioms', 'molecules', 'organisms', 'systems', 'intelligence']

export const DEFAULT_STRICTNESS = 0.3

/** A concept of the domain. */
export interface DomainConcept {
  readonly id: string
  readonly description?: string
}

/** `from` relates to `to`. With the type 'builds-on' (also when the type is missing or empty), `from` builds on `to`. */
export interface DomainRelationship {
  readonly from: string
  readonly to: string
  readonly type?: string
}

/** The description of a domain. */
export interface DomainSpec {
  readonly name: string
  readonly description?: string
  readonly concepts: readonly DomainConcept[]
  readonly relationships?: readonly DomainRelationship[]
  readonly constraints?: readonly string[]
}

/** A concept with what it builds on and the constraints that name it. */
export interface AnalyzedConcept {
  readonly id: string
  readonly description: string
  /** 'atomic' when it builds on nothing, else 'compound'. */
  readonly kind: 'atomic' | 'compound'
  readonly buildsOn: readonly string[]
  readonly constraints: readonly string[]
}

/** What analyze() gives. */
export interface DomainAnalysis {
  readonly domain: string
  readonly concepts: readonly AnalyzedConcept[]
  readonly relationships: readonly DomainRelationship[]
  readonly dropped: readonly DomainRelationship[]
}

/** One layer: the concepts that build only on the layers below this one. */
export interface HierarchyLayer {
  readonly level: number
  readonly name: string
  readonly concepts: readonly string[]
  readonly description: string
}

/** What decompose() gives. */
export interface HierarchyDecomposition {
  readonly domain: string
  readonly layers: readonly HierarchyLayer[]
  readonly unlayered: readonly string[]
  readonly totalConcepts: number
}

/** A software primitive a concept can be mapped to. */
export interface KnownPrimitive {
  readonly name: string
  readonly level: number
  readonly tags?: readonly string[]
}

/** The primitive nearest to a concept. */
export interface PrimitiveMapping {
  readonly concept: string
  readonly primitive: string
  readonly primitiveLevel: number
  readonly similarity: number
}

/** The spec of one layered concept. */
export interface SpecItem {
  readonly concept: string
  readonly layer: number
  readonly layerName: string
  readonly composedFrom: readonly string[]
  readonly mapsTo: string | null
  readonly constraints: readonly string[]
  readonly description: string
}

/** What generateSpec() gives. */
export interface DomainSpecOutput {
  readonly domain: string
  readonly analysis: DomainAnalysis
  readonly decomposition: HierarchyDecomposition
  readonly mappings: readonly PrimitiveMapping[]
  readonly items: readonly SpecItem[]
  readonly unmapped: readonly string[]
  readonly timestamp: number
}

/** Counts of what the transcender holds. */
export interface TranscenderStatus {
  readonly primitives: number
  readonly analyses: number
  readonly decompositions: number
  readonly specs: number
}

export interface TranscenderEventMap {
  'analysis:complete': { analysis: DomainAnalysis }
  'decomposition:complete': { decomposition: HierarchyDecomposition }
  'mapping:found': { mapping: PrimitiveMapping }
  'spec:generated': { spec: DomainSpecOutput }
}

type TranscenderEventName = keyof TranscenderEventMap
type Unsubscribe = () => void

export interface Transcender {
  /** Register a primitive. Refuses an empty name and a name already there. */
  addPrimitive(primitive: KnownPrimitive): void
  /** Remove a primitive by name. True exactly when it was there. */
  removePrimitive(name: string): boolean
  /** The concepts with what each builds on. */
  analyze(spec: DomainSpec): DomainAnalysis
  /** The concepts in layers, and those that have none. */
  decompose(analysis: DomainAnalysis): HierarchyDecomposition
  /** For each concept the registered primitive most similar to it, when similar enough. */
  mapToPrimitives(analysis: DomainAnalysis): readonly PrimitiveMapping[]
  /** Analyze, decompose and map, and give one spec item for each layered concept. */
  generateSpec(spec: DomainSpec): DomainSpecOutput
  analyses(): readonly DomainAnalysis[]
  decompositions(): readonly HierarchyDecomposition[]
  specs(): readonly DomainSpecOutput[]
  status(): TranscenderStatus
  on<E extends TranscenderEventName>(event: E, fn: (data: TranscenderEventMap[E]) => void): Unsubscribe
  /** Forget the primitives, the analyses, decompositions and specs, and the listeners. */
  destroy(): void
}

export interface TranscenderConfig {
  /** The least similarity a mapping needs, 0 to 1. Default 0.3. */
  readonly mappingStrictness?: number
}

// ---- Pure helpers ---------------------------------------------------------

/** Not a text, or nothing but spaces, tabs and line ends. */
const blank = (text: unknown): boolean => typeof text !== 'string' || /^[ \t\n\r]*$/.test(text)

/** The text with the letters A to Z made small. No other letter is changed. */
const fold = (text: string): string => text.replace(/[A-Z]/g, (ch) => String.fromCharCode(ch.charCodeAt(0) + 32))

/**
 * The different words of a text, in the order they first come: letters A to Z are made small, and
 * every other character below U+0080 that is not a letter or a digit ends a word.
 */
export const tokens = (text: string): string[] => {
  const out: string[] = []
  for (const w of fold(text).split(/[\u0000-/:-`{-\u007f]+/)) {
    if (w !== '' && !out.includes(w)) out.push(w)
  }
  return out
}

/** The name of a layer: the five names of the hierarchy, then 'layer-N'. */
export const layerName = (level: number): string => (level < LAYER_NAMES.length ? LAYER_NAMES[level] : `layer-${level}`)

/**
 * The layers and what is left. A round takes the concepts all of whose builds-on are already in a
 * layer; the rounds stop when one takes nothing.
 */
const layerRounds = (ids: readonly string[], buildsOn: ReadonlyMap<string, readonly string[]>): { layers: string[][]; rest: string[] } => {
  const placed = new Set<string>()
  let rest = Array.from(new Set(ids))
  const layers: string[][] = []
  for (;;) {
    const ready = rest.filter((c) => (buildsOn.get(c) ?? []).every((d) => placed.has(d)))
    if (ready.length === 0) return { layers, rest }
    layers.push(ready)
    for (const c of ready) placed.add(c)
    rest = rest.filter((c) => !placed.has(c))
  }
}

/** Shared words over all words, 0 to 1; 0 when there is no word at all. */
export const similarity = (conceptId: string, primitive: KnownPrimitive): number => {
  const mine = tokens(conceptId)
  const theirs = tokens(primitive.name)
  for (const tag of primitive.tags ?? []) {
    for (const w of tokens(tag)) if (!theirs.includes(w)) theirs.push(w)
  }
  const shared = mine.filter((w) => theirs.includes(w)).length
  const total = mine.length + theirs.length - shared
  return total === 0 ? 0 : shared / total
}

const strictness = (value: unknown): number =>
  typeof value === 'number' && value >= 0 && value <= 1 ? value : DEFAULT_STRICTNESS

// ---- Implementation -------------------------------------------------------

/** Create a transcender. */
export const createTranscender = (config: TranscenderConfig = {}): Transcender => {
  const strict = strictness(config?.mappingStrictness)

  let primitives: KnownPrimitive[] = []
  let allAnalyses: DomainAnalysis[] = []
  let allDecompositions: HierarchyDecomposition[] = []
  let allSpecs: DomainSpecOutput[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends TranscenderEventName>(event: E, data: TranscenderEventMap[E]): void => {
    const handlers = eventHandlers.get(event)
    if (handlers) {
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2); and the list is copied, so a listener that unsubscribes does not make the next
      // one skipped.
      for (const h of [...handlers]) {
        try { Promise.resolve(h(data)).catch(() => {}) } catch { /* dropped, as the emitter does without onError, an async listener's error too */ }
      }
    }
  }

  const analysisOf = (spec: DomainSpec): DomainAnalysis => {
    if (spec === null || typeof spec !== 'object' || blank(spec.name)) {
      throw new Error('Domain spec name must be a non-empty string')
    }
    const given = spec.concepts ?? []
    const ids: string[] = []
    for (const c of given) {
      if (c === null || typeof c !== 'object' || blank(c.id)) throw new Error('Concept id must be a non-empty string')
      if (ids.includes(c.id)) throw new Error(`Concept '${c.id}' is given twice`)
      ids.push(c.id)
    }
    const known = new Set(ids)
    const rels = spec.relationships ?? []
    const kept = rels.filter((r) => known.has(r.from) && known.has(r.to))
    const dropped = rels.filter((r) => !(known.has(r.from) && known.has(r.to)))
    const builds = new Map<string, string[]>(ids.map((i) => [i, []]))
    for (const r of kept) {
      const list = builds.get(r.from)!
      if ((r.type || BUILDS_ON) === BUILDS_ON && !list.includes(r.to)) list.push(r.to)
    }
    const constraints = spec.constraints ?? []
    const concepts: AnalyzedConcept[] = given.map((c) => ({
      id: c.id,
      description: c.description ?? '',
      kind: builds.get(c.id)!.length > 0 ? 'compound' : 'atomic',
      buildsOn: builds.get(c.id)!,
      constraints: constraints.filter((k) => fold(k).includes(fold(c.id))),
    }))
    return { domain: spec.name, concepts, relationships: kept, dropped }
  }

  const decompositionOf = (analysis: DomainAnalysis): HierarchyDecomposition => {
    const builds = new Map<string, readonly string[]>()
    for (const c of analysis.concepts) if (!builds.has(c.id)) builds.set(c.id, c.buildsOn ?? [])
    const { layers, rest } = layerRounds(analysis.concepts.map((c) => c.id), builds)
    return {
      domain: analysis.domain,
      layers: layers.map((concepts, level) => ({
        level,
        name: layerName(level),
        concepts,
        description: `${layerName(level)} of the ${analysis.domain} domain`,
      })),
      unlayered: rest,
      totalConcepts: layers.reduce((n, l) => n + l.length, 0) + rest.length,
    }
  }

  const mappingsOf = (analysis: DomainAnalysis): PrimitiveMapping[] => {
    const found: PrimitiveMapping[] = []
    const seen = new Set<string>()
    for (const c of analysis.concepts) {
      if (seen.has(c.id)) continue
      seen.add(c.id)
      let best: KnownPrimitive | null = null
      let bestScore = 0
      for (const p of primitives) {
        const score = similarity(c.id, p)
        if (score > bestScore) { best = p; bestScore = score }
      }
      if (best !== null && bestScore >= strict) {
        found.push({ concept: c.id, primitive: best.name, primitiveLevel: best.level, similarity: bestScore })
      }
    }
    // Array.prototype.sort is stable: equals stay in the order of the concepts
    return found.sort((a, b) => b.similarity - a.similarity)
  }

  const instance: Transcender = {
    addPrimitive(primitive: KnownPrimitive): void {
      if (primitive === null || typeof primitive !== 'object' || blank(primitive.name)) {
        throw new Error('Primitive name must be a non-empty string')
      }
      if (primitives.some((p) => p.name === primitive.name)) {
        throw new Error(`Primitive '${primitive.name}' already registered`)
      }
      primitives.push(primitive)
    },

    removePrimitive(name: string): boolean {
      const before = primitives.length
      primitives = primitives.filter((p) => p.name !== name)
      return primitives.length < before
    },

    analyze(spec: DomainSpec): DomainAnalysis {
      const analysis = analysisOf(spec)
      allAnalyses.push(analysis)
      emit('analysis:complete', { analysis })
      return analysis
    },

    decompose(analysis: DomainAnalysis): HierarchyDecomposition {
      const decomposition = decompositionOf(analysis)
      allDecompositions.push(decomposition)
      emit('decomposition:complete', { decomposition })
      return decomposition
    },

    mapToPrimitives(analysis: DomainAnalysis): readonly PrimitiveMapping[] {
      const mappings = mappingsOf(analysis)
      for (const mapping of mappings) emit('mapping:found', { mapping })
      return mappings
    },

    generateSpec(spec: DomainSpec): DomainSpecOutput {
      const analysis = instance.analyze(spec)
      const decomposition = instance.decompose(analysis)
      const mappings = instance.mapToPrimitives(analysis)
      const byId = new Map<string, AnalyzedConcept>()
      for (const c of analysis.concepts) if (!byId.has(c.id)) byId.set(c.id, c)
      const maps = new Map(mappings.map((m) => [m.concept, m.primitive]))
      const items: SpecItem[] = decomposition.layers.flatMap((layer) =>
        layer.concepts.map((id) => {
          const c = byId.get(id)!
          return {
            concept: id,
            layer: layer.level,
            layerName: layer.name,
            composedFrom: c.buildsOn,
            mapsTo: maps.get(id) ?? null,
            constraints: c.constraints,
            description: c.description !== '' ? c.description : `Concept '${id}' in the ${layer.name} of the ${spec.name} domain`,
          }
        }),
      )
      const output: DomainSpecOutput = {
        domain: spec.name,
        analysis,
        decomposition,
        mappings,
        items,
        unmapped: analysis.concepts.filter((c) => !maps.has(c.id)).map((c) => c.id),
        timestamp: Date.now(),
      }
      allSpecs.push(output)
      emit('spec:generated', { spec: output })
      return output
    },

    analyses(): readonly DomainAnalysis[] {
      return [...allAnalyses]
    },

    decompositions(): readonly HierarchyDecomposition[] {
      return [...allDecompositions]
    },

    specs(): readonly DomainSpecOutput[] {
      return [...allSpecs]
    },

    status(): TranscenderStatus {
      return {
        primitives: primitives.length,
        analyses: allAnalyses.length,
        decompositions: allDecompositions.length,
        specs: allSpecs.length,
      }
    },

    on<E extends TranscenderEventName>(event: E, fn: (data: TranscenderEventMap[E]) => void): Unsubscribe {
      if (!eventHandlers.has(event)) {
        eventHandlers.set(event, [])
      }
      const handlers = eventHandlers.get(event)!
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing.
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      handlers.push(entry)
      return () => {
        const idx = handlers.indexOf(entry)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },

    destroy(): void {
      primitives = []
      allAnalyses = []
      allDecompositions = []
      allSpecs = []
      eventHandlers.clear()
    },
  }

  return instance
}
