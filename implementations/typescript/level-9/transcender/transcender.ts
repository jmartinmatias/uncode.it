/**
 * transcender --- Level 9 Primitive
 *
 * Cross-domain application engine. Accepts a natural-language domain
 * specification (e.g. "restaurant kitchen", "music composition"), analyses
 * it into concepts and relationships, decomposes into a layered hierarchy
 * (axioms -> molecules -> organisms -> systems -> intelligence), maps to
 * existing software primitives, and generates domain-specific specs.
 *
 * Composes from:
 *   - Level-9 synthesizer          (cross-domain structural analysis)
 *   - Level-9 philosopher          (foundational questioning)
 *   - Level-8 observer             (pattern awareness)
 */

// ---- Types ----------------------------------------------------------------

/** A natural-language domain specification. */
export interface DomainSpec {
  readonly name: string
  readonly description: string
  readonly keywords: readonly string[]
}

/** A concept extracted from a domain. */
export interface DomainConcept {
  readonly name: string
  readonly description: string
  readonly category: 'entity' | 'process' | 'property' | 'constraint' | 'goal'
  readonly keywords: readonly string[]
}

/** A relationship between domain concepts. */
export interface ConceptRelationship {
  readonly from: string
  readonly to: string
  readonly type: 'produces' | 'requires' | 'transforms' | 'constrains' | 'enables'
  readonly description: string
}

/** A domain analysis result. */
export interface DomainAnalysis {
  readonly domain: string
  readonly concepts: readonly DomainConcept[]
  readonly relationships: readonly ConceptRelationship[]
}

/** The canonical layer names in the decomposition hierarchy. */
export type HierarchyLayerName =
  | 'axioms'
  | 'molecules'
  | 'organisms'
  | 'systems'
  | 'intelligence'

/** A layer in the decomposed hierarchy. */
export interface HierarchyLayer {
  readonly name: HierarchyLayerName
  readonly level: number
  readonly concepts: readonly string[]
  readonly description: string
}

/** A full hierarchical decomposition of a domain. */
export interface HierarchyDecomposition {
  readonly domain: string
  readonly layers: readonly HierarchyLayer[]
  readonly totalConcepts: number
}

/** A mapping from a domain concept to a software primitive. */
export interface PrimitiveMapping {
  readonly concept: string
  readonly primitiveName: string
  readonly primitiveLevel: number
  readonly confidence: number
  readonly rationale: string
}

/** A known software primitive for mapping purposes. */
export interface KnownPrimitive {
  readonly name: string
  readonly level: number
  readonly description: string
  readonly tags: readonly string[]
}

/** Discriminated union for generated spec item types. */
export type SpecItem =
  | SpecPrimitive
  | SpecComposition
  | SpecConstraint

/** A primitive defined in the generated spec. */
export interface SpecPrimitive {
  readonly kind: 'primitive'
  readonly name: string
  readonly layer: HierarchyLayerName
  readonly description: string
  readonly mapsTo: string | null
}

/** A composition relationship in the generated spec. */
export interface SpecComposition {
  readonly kind: 'composition'
  readonly name: string
  readonly composesFrom: readonly string[]
  readonly description: string
}

/** A constraint in the generated spec. */
export interface SpecConstraint {
  readonly kind: 'constraint'
  readonly name: string
  readonly appliesTo: readonly string[]
  readonly description: string
}

/** A complete domain-specific spec. */
export interface DomainSpecOutput {
  readonly domain: string
  readonly timestamp: number
  readonly analysis: DomainAnalysis
  readonly decomposition: HierarchyDecomposition
  readonly mappings: readonly PrimitiveMapping[]
  readonly spec: readonly SpecItem[]
}

/** Status summary of the transcender. */
export interface TranscenderStatus {
  readonly knownPrimitives: number
  readonly analysesPerformed: number
  readonly decompositionsGenerated: number
  readonly specsGenerated: number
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
  /** Register known software primitives for mapping. */
  addPrimitive(primitive: KnownPrimitive): void
  /** Remove a known primitive by name. */
  removePrimitive(name: string): boolean
  /** Analyse a domain spec into concepts and relationships. */
  analyze(spec: DomainSpec): DomainAnalysis
  /** Decompose an analysis into a layered hierarchy. */
  decompose(analysis: DomainAnalysis): HierarchyDecomposition
  /** Map domain concepts to known software primitives. */
  mapToPrimitives(analysis: DomainAnalysis): readonly PrimitiveMapping[]
  /** Generate a complete domain-specific spec. */
  generateSpec(spec: DomainSpec): DomainSpecOutput
  /** Get all analyses performed. */
  analyses(): readonly DomainAnalysis[]
  /** Get all decompositions generated. */
  decompositions(): readonly HierarchyDecomposition[]
  /** Current status. */
  status(): TranscenderStatus
  /** Subscribe to events. */
  on<E extends TranscenderEventName>(event: E, fn: (data: TranscenderEventMap[E]) => void): Unsubscribe
  /** Tear down. */
  destroy(): void
}

export interface TranscenderConfig {
  /** Minimum confidence for a primitive mapping. Default 0.3. */
  readonly mappingConfidenceThreshold?: number
}

// ---- Pure helpers ---------------------------------------------------------

/** Layer definitions with level assignments. */
const LAYER_DEFINITIONS: readonly { readonly name: HierarchyLayerName; readonly level: number; readonly description: string }[] = [
  { name: 'axioms', level: 0, description: 'Fundamental, irreducible concepts' },
  { name: 'molecules', level: 1, description: 'Simple compositions of axioms' },
  { name: 'organisms', level: 2, description: 'Functional units combining molecules' },
  { name: 'systems', level: 3, description: 'Coordinated organisms forming systems' },
  { name: 'intelligence', level: 4, description: 'Adaptive, goal-directed behaviour' },
]

/**
 * Extract concepts from a domain spec based on keywords and description.
 */
const extractConcepts = (spec: DomainSpec): DomainConcept[] => {
  const concepts: DomainConcept[] = []
  const words = [
    ...spec.keywords,
    ...spec.description.split(/[\s,;.!?]+/).filter(w => w.length > 3),
  ]
  const uniqueWords = Array.from(new Set(words.map(w => w.toLowerCase())))

  // Categorize words heuristically
  const processKeywords = ['flow', 'process', 'transform', 'convert', 'create', 'build', 'cook', 'compose', 'mix', 'blend', 'serve', 'deliver', 'play', 'perform', 'execute', 'run', 'manage']
  const entityKeywords = ['item', 'thing', 'object', 'element', 'component', 'part', 'ingredient', 'tool', 'instrument', 'note', 'chord', 'dish', 'recipe', 'order', 'station', 'section']
  const propertyKeywords = ['quality', 'speed', 'size', 'color', 'tempo', 'volume', 'temperature', 'texture', 'flavor', 'pitch', 'tone', 'style', 'type', 'kind']
  const constraintKeywords = ['rule', 'limit', 'constraint', 'require', 'must', 'timing', 'deadline', 'budget', 'capacity', 'time', 'sequence']
  const goalKeywords = ['goal', 'target', 'outcome', 'result', 'satisfaction', 'harmony', 'balance', 'excellence', 'success']

  for (const word of uniqueWords) {
    const lower = word.toLowerCase()
    let category: DomainConcept['category'] = 'entity'

    if (processKeywords.some(k => lower.includes(k))) category = 'process'
    else if (propertyKeywords.some(k => lower.includes(k))) category = 'property'
    else if (constraintKeywords.some(k => lower.includes(k))) category = 'constraint'
    else if (goalKeywords.some(k => lower.includes(k))) category = 'goal'
    else if (entityKeywords.some(k => lower.includes(k))) category = 'entity'

    concepts.push({
      name: lower,
      description: `${category} concept '${lower}' in domain '${spec.name}'`,
      category,
      keywords: [lower],
    })
  }

  return concepts
}

/**
 * Infer relationships between concepts based on their categories.
 */
const inferRelationships = (concepts: readonly DomainConcept[]): ConceptRelationship[] => {
  const relationships: ConceptRelationship[] = []
  const processes = concepts.filter(c => c.category === 'process')
  const entities = concepts.filter(c => c.category === 'entity')
  const constraints = concepts.filter(c => c.category === 'constraint')
  const goals = concepts.filter(c => c.category === 'goal')
  const properties = concepts.filter(c => c.category === 'property')

  // Processes transform entities
  for (const proc of processes) {
    for (const entity of entities) {
      relationships.push({
        from: proc.name,
        to: entity.name,
        type: 'transforms',
        description: `Process '${proc.name}' transforms entity '${entity.name}'`,
      })
    }
  }

  // Constraints constrain processes
  for (const constraint of constraints) {
    for (const proc of processes) {
      relationships.push({
        from: constraint.name,
        to: proc.name,
        type: 'constrains',
        description: `Constraint '${constraint.name}' constrains process '${proc.name}'`,
      })
    }
  }

  // Processes enable goals
  for (const proc of processes) {
    for (const goal of goals) {
      relationships.push({
        from: proc.name,
        to: goal.name,
        type: 'enables',
        description: `Process '${proc.name}' enables goal '${goal.name}'`,
      })
    }
  }

  // Entities require properties
  for (const entity of entities) {
    for (const prop of properties) {
      relationships.push({
        from: entity.name,
        to: prop.name,
        type: 'requires',
        description: `Entity '${entity.name}' requires property '${prop.name}'`,
      })
    }
  }

  return relationships
}

/**
 * Assign concepts to hierarchy layers based on their category and relationships.
 */
const assignToLayers = (
  domain: string,
  concepts: readonly DomainConcept[],
  relationships: readonly ConceptRelationship[],
): HierarchyDecomposition => {
  const layerAssignment = new Map<string, HierarchyLayerName>()

  // Properties and constraints are axioms
  for (const c of concepts) {
    if (c.category === 'property' || c.category === 'constraint') {
      layerAssignment.set(c.name, 'axioms')
    }
  }

  // Entities are molecules (composed from properties)
  for (const c of concepts) {
    if (c.category === 'entity') {
      layerAssignment.set(c.name, 'molecules')
    }
  }

  // Processes are organisms (composed from entities)
  for (const c of concepts) {
    if (c.category === 'process') {
      layerAssignment.set(c.name, 'organisms')
    }
  }

  // Goals that have enabling processes are systems; standalone goals are intelligence
  for (const c of concepts) {
    if (c.category === 'goal') {
      const hasEnablers = relationships.some(r => r.to === c.name && r.type === 'enables')
      layerAssignment.set(c.name, hasEnablers ? 'systems' : 'intelligence')
    }
  }

  // Fallback: anything unassigned goes to molecules
  for (const c of concepts) {
    if (!layerAssignment.has(c.name)) {
      layerAssignment.set(c.name, 'molecules')
    }
  }

  const layers: HierarchyLayer[] = LAYER_DEFINITIONS.map(def => ({
    name: def.name,
    level: def.level,
    concepts: concepts
      .filter(c => layerAssignment.get(c.name) === def.name)
      .map(c => c.name),
    description: `${def.description} in the ${domain} domain`,
  }))

  return {
    domain,
    layers,
    totalConcepts: concepts.length,
  }
}

/**
 * Compute keyword overlap between a concept and a known primitive.
 */
const keywordOverlap = (
  conceptKeywords: readonly string[],
  primitiveTags: readonly string[],
  primitiveDesc: string,
): number => {
  const primWords = new Set([
    ...primitiveTags.map(t => t.toLowerCase()),
    ...primitiveDesc.toLowerCase().split(/[\s,;.!?]+/).filter(w => w.length > 3),
  ])
  const matches = conceptKeywords.filter(k => primWords.has(k.toLowerCase()))
  const total = new Set([...conceptKeywords.map(k => k.toLowerCase()), ...primWords]).size
  if (total === 0) return 0
  return matches.length / total
}

/**
 * Map concepts to known software primitives.
 */
const mapConcepts = (
  concepts: readonly DomainConcept[],
  knownPrimitives: ReadonlyMap<string, KnownPrimitive>,
  threshold: number,
): PrimitiveMapping[] => {
  const mappings: PrimitiveMapping[] = []

  for (const concept of concepts) {
    let bestMatch: KnownPrimitive | null = null
    let bestScore = 0

    for (const prim of knownPrimitives.values()) {
      const tagOverlap = keywordOverlap(concept.keywords, prim.tags, prim.description)
      // Bonus for category-level alignment
      const categoryBonus =
        (concept.category === 'process' && prim.tags.includes('process')) ? 0.2 :
        (concept.category === 'entity' && prim.tags.includes('data')) ? 0.2 :
        (concept.category === 'constraint' && prim.tags.includes('validation')) ? 0.2 :
        0
      const score = tagOverlap + categoryBonus

      if (score > bestScore && score >= threshold) {
        bestScore = score
        bestMatch = prim
      }
    }

    if (bestMatch) {
      mappings.push({
        concept: concept.name,
        primitiveName: bestMatch.name,
        primitiveLevel: bestMatch.level,
        confidence: Math.round(bestScore * 1000) / 1000,
        rationale: `Concept '${concept.name}' maps to '${bestMatch.name}' based on keyword/tag overlap`,
      })
    }
  }

  return mappings
}

/**
 * Generate spec items from analysis, decomposition, and mappings.
 */
const buildSpec = (
  analysis: DomainAnalysis,
  decomposition: HierarchyDecomposition,
  mappings: readonly PrimitiveMapping[],
): SpecItem[] => {
  const items: SpecItem[] = []
  const mappingByName = new Map(mappings.map(m => [m.concept, m]))

  // Generate primitives for each concept
  for (const layer of decomposition.layers) {
    for (const conceptName of layer.concepts) {
      const concept = analysis.concepts.find(c => c.name === conceptName)
      const mapping = mappingByName.get(conceptName)

      items.push({
        kind: 'primitive',
        name: conceptName,
        layer: layer.name,
        description: concept?.description ?? `Concept '${conceptName}' in layer '${layer.name}'`,
        mapsTo: mapping?.primitiveName ?? null,
      })
    }
  }

  // Generate compositions from relationships
  const composesMap = new Map<string, string[]>()
  for (const rel of analysis.relationships) {
    if (rel.type === 'transforms' || rel.type === 'enables') {
      const list = composesMap.get(rel.from) ?? []
      list.push(rel.to)
      composesMap.set(rel.from, list)
    }
  }

  for (const [name, deps] of composesMap) {
    items.push({
      kind: 'composition',
      name: `${name}-composition`,
      composesFrom: deps,
      description: `'${name}' composes from [${deps.join(', ')}]`,
    })
  }

  // Generate constraints
  for (const rel of analysis.relationships) {
    if (rel.type === 'constrains') {
      items.push({
        kind: 'constraint',
        name: `${rel.from}-constrains-${rel.to}`,
        appliesTo: [rel.to],
        description: rel.description,
      })
    }
  }

  return items
}

// ---- Implementation -------------------------------------------------------

/** Create a transcender for cross-domain application. */
export const createTranscender = (config: TranscenderConfig = {}): Transcender => {
  const {
    mappingConfidenceThreshold = 0.3,
  } = config

  const knownPrimitives = new Map<string, KnownPrimitive>()
  const allAnalyses: DomainAnalysis[] = []
  const allDecompositions: HierarchyDecomposition[] = []
  const allSpecs: DomainSpecOutput[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends TranscenderEventName>(event: E, data: TranscenderEventMap[E]): void => {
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

  const instance: Transcender = {
    addPrimitive(primitive: KnownPrimitive): void {
      if (!primitive.name || primitive.name.length === 0) {
        throw new Error('Primitive name must be a non-empty string')
      }
      if (knownPrimitives.has(primitive.name)) {
        throw new Error(`Primitive '${primitive.name}' already registered`)
      }
      knownPrimitives.set(primitive.name, primitive)
    },

    removePrimitive(name: string): boolean {
      return knownPrimitives.delete(name)
    },

    analyze(spec: DomainSpec): DomainAnalysis {
      if (!spec.name || spec.name.length === 0) {
        throw new Error('Domain spec name must be a non-empty string')
      }

      const concepts = extractConcepts(spec)
      const relationships = inferRelationships(concepts)

      const analysis: DomainAnalysis = {
        domain: spec.name,
        concepts,
        relationships,
      }

      allAnalyses.push(analysis)
      emit('analysis:complete', { analysis })
      return analysis
    },

    decompose(analysis: DomainAnalysis): HierarchyDecomposition {
      const decomposition = assignToLayers(
        analysis.domain,
        analysis.concepts,
        analysis.relationships,
      )

      allDecompositions.push(decomposition)
      emit('decomposition:complete', { decomposition })
      return decomposition
    },

    mapToPrimitives(analysis: DomainAnalysis): readonly PrimitiveMapping[] {
      const mappings = mapConcepts(
        analysis.concepts,
        knownPrimitives,
        mappingConfidenceThreshold,
      )

      for (const mapping of mappings) {
        emit('mapping:found', { mapping })
      }

      return mappings
    },

    generateSpec(spec: DomainSpec): DomainSpecOutput {
      const analysis = instance.analyze(spec)
      const decomposition = instance.decompose(analysis)
      const mappings = instance.mapToPrimitives(analysis)
      const specItems = buildSpec(analysis, decomposition, mappings)

      const output: DomainSpecOutput = {
        domain: spec.name,
        timestamp: Date.now(),
        analysis,
        decomposition,
        mappings,
        spec: specItems,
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

    status(): TranscenderStatus {
      return {
        knownPrimitives: knownPrimitives.size,
        analysesPerformed: allAnalyses.length,
        decompositionsGenerated: allDecompositions.length,
        specsGenerated: allSpecs.length,
      }
    },

    on<E extends TranscenderEventName>(event: E, fn: (data: TranscenderEventMap[E]) => void): Unsubscribe {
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
      knownPrimitives.clear()
      allAnalyses.length = 0
      allDecompositions.length = 0
      allSpecs.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
