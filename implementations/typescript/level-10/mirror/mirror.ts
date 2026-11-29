/**
 * mirror --- Level 10 Primitive (Conscience)
 *
 * Self-modeling engine. Attaches to systems, traces decisions with reasoning
 * chains, detects biases (systematic over-preferences), finds blind spots
 * (unknown unknowns), and produces journal entries for self-reflection.
 *
 * Composes from:
 *   - Level-9 philosopher   (structural questioning and what-if analysis)
 */

// ---- Types ----------------------------------------------------------------

/** A single step in a reasoning chain. */
export interface ReasoningStep {
  readonly id: string
  readonly timestamp: number
  readonly description: string
  readonly evidence: readonly string[]
  readonly confidence: number
}

/** A traced decision with its full reasoning chain. */
export interface TracedDecision {
  readonly id: string
  readonly systemId: string
  readonly timestamp: number
  readonly description: string
  readonly outcome: string
  readonly chain: readonly ReasoningStep[]
  readonly alternatives: readonly string[]
}

/** Discriminated union for bias types. */
export type Bias =
  | ConfirmationBias
  | RecencyBias
  | AnchoringBias
  | AvailabilityBias

export interface ConfirmationBias {
  readonly kind: 'confirmation'
  readonly pattern: string
  readonly frequency: number
  readonly affectedDecisions: readonly string[]
  readonly description: string
}

export interface RecencyBias {
  readonly kind: 'recency'
  readonly pattern: string
  readonly frequency: number
  readonly affectedDecisions: readonly string[]
  readonly description: string
}

export interface AnchoringBias {
  readonly kind: 'anchoring'
  readonly anchor: string
  readonly frequency: number
  readonly affectedDecisions: readonly string[]
  readonly description: string
}

export interface AvailabilityBias {
  readonly kind: 'availability'
  readonly overweightedEvidence: string
  readonly frequency: number
  readonly affectedDecisions: readonly string[]
  readonly description: string
}

/** Discriminated union for blind spot types. */
export type BlindSpot =
  | UnexploredBlindSpot
  | AssumedBlindSpot
  | NeglectedBlindSpot

export interface UnexploredBlindSpot {
  readonly kind: 'unexplored'
  readonly area: string
  readonly reason: string
  readonly severity: 'low' | 'medium' | 'high'
}

export interface AssumedBlindSpot {
  readonly kind: 'assumed'
  readonly assumption: string
  readonly untested: boolean
  readonly severity: 'low' | 'medium' | 'high'
}

export interface NeglectedBlindSpot {
  readonly kind: 'neglected'
  readonly topic: string
  readonly lastConsidered: number
  readonly severity: 'low' | 'medium' | 'high'
}

/** A journal entry capturing self-reflection. */
export interface JournalEntry {
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly reflection: string
  readonly biasesFound: readonly Bias[]
  readonly blindSpotsFound: readonly BlindSpot[]
  readonly insightCount: number
}

/** System that the mirror attaches to. */
export interface AttachableSystem {
  readonly id: string
  readonly name: string
  readonly domain: string
}

/** Status summary of the mirror. */
export interface MirrorStatus {
  readonly attached: boolean
  readonly systemId: string
  readonly decisionsTraced: number
  readonly biasesDetected: number
  readonly blindSpotsFound: number
  readonly journalEntries: number
}

/** Event map for mirror events. */
export interface MirrorEventMap {
  'system:attached': { system: AttachableSystem }
  'decision:traced': { decision: TracedDecision }
  'bias:detected': { bias: Bias }
  'blindspot:found': { blindSpot: BlindSpot }
  'journal:written': { entry: JournalEntry }
}

type MirrorEventName = keyof MirrorEventMap
type Unsubscribe = () => void

/** Configuration for the mirror. */
export interface MirrorConfig {
  /** Minimum decision count before bias detection triggers. Default 3. */
  readonly biasThreshold?: number
  /** Maximum journal entries to retain. Default 100. */
  readonly maxJournalEntries?: number
}

/** The Mirror interface -- self-modeling engine. */
export interface Mirror {
  /** Attach to a system for observation. */
  attach(system: AttachableSystem): void
  /** Trace a decision with a reasoning chain. */
  traceDecision(description: string, outcome: string, chain: readonly ReasoningStep[], alternatives?: readonly string[]): TracedDecision
  /** Detect biases across traced decisions. */
  detectBiases(): readonly Bias[]
  /** Find blind spots based on decision patterns. */
  findBlindSpots(): readonly BlindSpot[]
  /** Produce a journal entry summarizing current self-reflection. */
  writeJournal(title: string): JournalEntry
  /** Get all traced decisions. */
  decisions(): readonly TracedDecision[]
  /** Get all detected biases. */
  biases(): readonly Bias[]
  /** Get all found blind spots. */
  blindSpots(): readonly BlindSpot[]
  /** Get all journal entries. */
  journal(): readonly JournalEntry[]
  /** Current status. */
  status(): MirrorStatus
  /** Subscribe to events. */
  on<E extends MirrorEventName>(event: E, fn: (data: MirrorEventMap[E]) => void): Unsubscribe
  /** Tear down. */
  destroy(): void
}

// ---- Pure helpers ---------------------------------------------------------

let decisionCounter = 0
const nextDecisionId = (): string => `dec-${++decisionCounter}-${Date.now()}`

let journalCounter = 0
const nextJournalId = (): string => `jrn-${++journalCounter}-${Date.now()}`

/**
 * Analyze decisions for confirmation bias: repeatedly choosing outcomes
 * that align with the same pattern while ignoring alternatives.
 */
const findConfirmationBias = (decisions: readonly TracedDecision[]): ConfirmationBias | null => {
  const outcomeCounts = new Map<string, string[]>()
  for (const d of decisions) {
    const key = d.outcome.toLowerCase().split(' ').slice(0, 3).join(' ')
    const list = outcomeCounts.get(key) ?? []
    list.push(d.id)
    outcomeCounts.set(key, list)
  }
  for (const [pattern, ids] of outcomeCounts) {
    if (ids.length >= 2) {
      return {
        kind: 'confirmation',
        pattern,
        frequency: ids.length,
        affectedDecisions: ids,
        description: `Repeated preference for outcomes matching '${pattern}' (${ids.length} times)`,
      }
    }
  }
  return null
}

/**
 * Analyze decisions for recency bias: recent decisions overly influence
 * current reasoning chains.
 */
const findRecencyBias = (decisions: readonly TracedDecision[]): RecencyBias | null => {
  if (decisions.length < 3) return null
  const recent = decisions.slice(-3)
  const evidenceSets = recent.map(d => d.chain.flatMap(s => s.evidence))
  const sharedEvidence = evidenceSets[0].filter(
    e => evidenceSets[1].includes(e) || evidenceSets[2].includes(e),
  )
  if (sharedEvidence.length > 0) {
    return {
      kind: 'recency',
      pattern: `Recent decisions share evidence: [${sharedEvidence.join(', ')}]`,
      frequency: recent.length,
      affectedDecisions: recent.map(d => d.id),
      description: `Last ${recent.length} decisions rely on overlapping evidence, suggesting recency bias`,
    }
  }
  return null
}

/**
 * Analyze decisions for anchoring bias: first reasoning step in the chain
 * disproportionately shapes outcome.
 */
const findAnchoringBias = (decisions: readonly TracedDecision[]): AnchoringBias | null => {
  const firstStepDescriptions = new Map<string, string[]>()
  for (const d of decisions) {
    if (d.chain.length > 0) {
      const anchor = d.chain[0].description
      const list = firstStepDescriptions.get(anchor) ?? []
      list.push(d.id)
      firstStepDescriptions.set(anchor, list)
    }
  }
  for (const [anchor, ids] of firstStepDescriptions) {
    if (ids.length >= 2) {
      return {
        kind: 'anchoring',
        anchor,
        frequency: ids.length,
        affectedDecisions: ids,
        description: `Decisions anchored on '${anchor}' (${ids.length} decisions start from same premise)`,
      }
    }
  }
  return null
}

/**
 * Find unexplored areas based on what alternatives were never chosen.
 */
const findUnexploredAreas = (decisions: readonly TracedDecision[]): UnexploredBlindSpot[] => {
  const chosenOutcomes = new Set(decisions.map(d => d.outcome))
  const allAlternatives = decisions.flatMap(d => d.alternatives)
  const neverChosen = [...new Set(allAlternatives)].filter(a => !chosenOutcomes.has(a))

  return neverChosen.map(area => ({
    kind: 'unexplored' as const,
    area,
    reason: `Alternative '${area}' was listed but never selected`,
    severity: 'medium' as const,
  }))
}

/**
 * Find neglected topics: areas that appeared in early decisions but not in recent ones.
 */
const findNeglectedTopics = (decisions: readonly TracedDecision[]): NeglectedBlindSpot[] => {
  if (decisions.length < 4) return []
  const midpoint = Math.floor(decisions.length / 2)
  const early = decisions.slice(0, midpoint)
  const late = decisions.slice(midpoint)

  const earlyTopics = new Set(early.flatMap(d => d.chain.map(s => s.description)))
  const lateTopics = new Set(late.flatMap(d => d.chain.map(s => s.description)))

  const neglected: NeglectedBlindSpot[] = []
  for (const topic of earlyTopics) {
    if (!lateTopics.has(topic)) {
      neglected.push({
        kind: 'neglected',
        topic,
        lastConsidered: early[early.length - 1].timestamp,
        severity: 'low',
      })
    }
  }
  return neglected
}

// ---- Implementation -------------------------------------------------------

/** Create a mirror for self-modeling and reflection. */
export const createMirror = (config: MirrorConfig = {}): Mirror => {
  const {
    biasThreshold = 3,
    maxJournalEntries = 100,
  } = config

  let system: AttachableSystem | null = null
  const allDecisions: TracedDecision[] = []
  const allBiases: Bias[] = []
  const allBlindSpots: BlindSpot[] = []
  const allJournal: JournalEntry[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends MirrorEventName>(event: E, data: MirrorEventMap[E]): void => {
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

  const ensureAttached = (): AttachableSystem => {
    if (!system) throw new Error('No system attached. Call attach() first.')
    return system
  }

  const instance: Mirror = {
    attach(sys: AttachableSystem): void {
      if (!sys.id || sys.id.length === 0) {
        throw new Error('System id must be a non-empty string')
      }
      if (!sys.name || sys.name.length === 0) {
        throw new Error('System name must be a non-empty string')
      }
      system = sys
      emit('system:attached', { system: sys })
    },

    traceDecision(
      description: string,
      outcome: string,
      chain: readonly ReasoningStep[],
      alternatives: readonly string[] = [],
    ): TracedDecision {
      const sys = ensureAttached()
      if (chain.length === 0) {
        throw new Error('Reasoning chain must contain at least one step')
      }
      const decision: TracedDecision = {
        id: nextDecisionId(),
        systemId: sys.id,
        timestamp: Date.now(),
        description,
        outcome,
        chain,
        alternatives,
      }
      allDecisions.push(decision)
      emit('decision:traced', { decision })
      return decision
    },

    detectBiases(): readonly Bias[] {
      ensureAttached()
      if (allDecisions.length < biasThreshold) return []

      const detected: Bias[] = []

      const confirmation = findConfirmationBias(allDecisions)
      if (confirmation) detected.push(confirmation)

      const recency = findRecencyBias(allDecisions)
      if (recency) detected.push(recency)

      const anchoring = findAnchoringBias(allDecisions)
      if (anchoring) detected.push(anchoring)

      for (const bias of detected) {
        allBiases.push(bias)
        emit('bias:detected', { bias })
      }
      return detected
    },

    findBlindSpots(): readonly BlindSpot[] {
      ensureAttached()
      const spots: BlindSpot[] = []

      const unexplored = findUnexploredAreas(allDecisions)
      spots.push(...unexplored)

      const neglected = findNeglectedTopics(allDecisions)
      spots.push(...neglected)

      // Check for untested assumptions: low-confidence steps that were accepted
      for (const d of allDecisions) {
        for (const step of d.chain) {
          if (step.confidence < 0.3 && step.evidence.length === 0) {
            spots.push({
              kind: 'assumed',
              assumption: step.description,
              untested: true,
              severity: 'high',
            })
          }
        }
      }

      for (const spot of spots) {
        allBlindSpots.push(spot)
        emit('blindspot:found', { blindSpot: spot })
      }
      return spots
    },

    writeJournal(title: string): JournalEntry {
      ensureAttached()
      if (!title || title.length === 0) {
        throw new Error('Journal title must be a non-empty string')
      }

      const recentBiases = allBiases.slice(-5)
      const recentBlindSpots = allBlindSpots.slice(-5)
      const decisionCount = allDecisions.length

      const reflection = decisionCount === 0
        ? `No decisions traced yet. The system awaits observation.`
        : `Reflected on ${decisionCount} decision(s). Found ${recentBiases.length} bias(es) and ${recentBlindSpots.length} blind spot(s). ` +
          `Key patterns: ${recentBiases.map(b => b.kind).join(', ') || 'none detected'}.`

      const entry: JournalEntry = {
        id: nextJournalId(),
        timestamp: Date.now(),
        title,
        reflection,
        biasesFound: recentBiases,
        blindSpotsFound: recentBlindSpots,
        insightCount: recentBiases.length + recentBlindSpots.length,
      }

      allJournal.push(entry)
      if (allJournal.length > maxJournalEntries) {
        allJournal.splice(0, allJournal.length - maxJournalEntries)
      }
      emit('journal:written', { entry })
      return entry
    },

    decisions(): readonly TracedDecision[] {
      return [...allDecisions]
    },

    biases(): readonly Bias[] {
      return [...allBiases]
    },

    blindSpots(): readonly BlindSpot[] {
      return [...allBlindSpots]
    },

    journal(): readonly JournalEntry[] {
      return [...allJournal]
    },

    status(): MirrorStatus {
      return {
        attached: system !== null,
        systemId: system?.id ?? '',
        decisionsTraced: allDecisions.length,
        biasesDetected: allBiases.length,
        blindSpotsFound: allBlindSpots.length,
        journalEntries: allJournal.length,
      }
    },

    on<E extends MirrorEventName>(event: E, fn: (data: MirrorEventMap[E]) => void): Unsubscribe {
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
      system = null
      allDecisions.length = 0
      allBiases.length = 0
      allBlindSpots.length = 0
      allJournal.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
