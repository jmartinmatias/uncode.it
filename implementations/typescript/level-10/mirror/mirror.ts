/**
 * mirror --- Level 10 Primitive (Conscience)
 *
 * A mirror watches one system. Each decision traced is kept as it was given: what was decided, the
 * chain of reasoning, the alternatives. From the decisions the mirror finds biases (the same
 * preference again and again) and blind spots (what was never chosen, never tested, or dropped),
 * and it writes journal entries of what it found.
 *
 * Spec: specs/level-10/mirror/SPEC.md. The rules are proved in Lean on a small model
 * (proofs/lean/Uncode/Level10.lean, section `mirror`); this code is tested against them and
 * compared with the Lean definitions by scripts/mirror_diff.py. It is not proved.
 *
 * Rewritten 7 Dec 2026: one design in every language (this one), and its faults fixed. Until then
 * every detection added what it found to a list once more, a bias needed two decisions whatever
 * the threshold, only the first pattern of a kind was reported, and a decision could be changed
 * after it was traced.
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

/** The kinds of bias, in the order they come among biases of the same frequency. */
export type BiasKind = 'confirmation' | 'recency' | 'anchoring'

interface BiasBase {
  /** What the decisions share: the outcome key, the shared evidence joined by ", ", or the first step. */
  readonly pattern: string
  /** How many decisions show it. */
  readonly frequency: number
  /** Their ids, oldest first. */
  readonly affectedDecisions: readonly string[]
  readonly description: string
}

export interface ConfirmationBias extends BiasBase { readonly kind: 'confirmation' }
export interface RecencyBias extends BiasBase { readonly kind: 'recency' }
export interface AnchoringBias extends BiasBase { readonly kind: 'anchoring'; /** The same as `pattern`. */ readonly anchor: string }

export type Bias = ConfirmationBias | RecencyBias | AnchoringBias

/** The kinds of blind spot, most severe first. */
export type BlindSpotKind = 'assumed' | 'unexplored' | 'neglected'

export interface AssumedBlindSpot {
  readonly kind: 'assumed'
  readonly assumption: string
  readonly untested: true
  readonly severity: 'high'
}

export interface UnexploredBlindSpot {
  readonly kind: 'unexplored'
  readonly area: string
  readonly reason: string
  readonly severity: 'medium'
}

export interface NeglectedBlindSpot {
  readonly kind: 'neglected'
  readonly topic: string
  /** The timestamp of the last decision that had a step of this description. */
  readonly lastConsidered: number
  readonly severity: 'low'
}

export type BlindSpot = AssumedBlindSpot | UnexploredBlindSpot | NeglectedBlindSpot

/** A journal entry: what the mirror had found when it was written. */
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
  /** The biases of the last detection. */
  readonly biasesDetected: number
  /** The blind spots of the last search. */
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
  /** How many decisions must show a preference for it to be a bias. Default 3; a value that is not a whole number of 2 or more counts as 3. */
  readonly biasThreshold?: number
  /** Maximum journal entries to retain. Default 100; a value that is not a whole number of 1 or more counts as 100. */
  readonly maxJournalEntries?: number
  /** The clock, in milliseconds. Default Date.now. */
  readonly now?: () => number
}

/** The Mirror interface -- self-modeling engine. */
export interface Mirror {
  /** Attach to a system for observation. Refused while a system is attached. */
  attach(system: AttachableSystem): void
  /** Trace a decision with a reasoning chain. */
  traceDecision(description: string, outcome: string, chain: readonly ReasoningStep[], alternatives?: readonly string[]): TracedDecision
  /** The biases the decisions show now, most frequent first. */
  detectBiases(): readonly Bias[]
  /** The blind spots the decisions show now, most severe first. */
  findBlindSpots(): readonly BlindSpot[]
  /** Write a journal entry of what was last found. */
  writeJournal(title: string): JournalEntry
  /** All traced decisions, oldest first. */
  decisions(): readonly TracedDecision[]
  /** The biases of the last detection. */
  biases(): readonly Bias[]
  /** The blind spots of the last search. */
  blindSpots(): readonly BlindSpot[]
  /** The journal entries kept, oldest first. */
  journal(): readonly JournalEntry[]
  /** Current status. */
  status(): MirrorStatus
  /** Subscribe to events. */
  on<E extends MirrorEventName>(event: E, fn: (data: MirrorEventMap[E]) => void): Unsubscribe
  /** Forget everything. */
  destroy(): void
}

// ---- Pure helpers ---------------------------------------------------------

export const DEFAULT_BIAS_THRESHOLD = 3
export const DEFAULT_MAX_JOURNAL_ENTRIES = 100
/** A step below this confidence, with no evidence, is an untested assumption. */
export const WEAK_CONFIDENCE = 0.3

const wholeAtLeast = (v: unknown, least: number, otherwise: number): number =>
  typeof v === 'number' && Number.isInteger(v) && v >= least ? v : otherwise

/** The key of an outcome: its first three words, in lower case. Words are split at single spaces. */
export const outcomeKey = (outcome: string): string => outcome.toLowerCase().split(' ').slice(0, 3).join(' ')

/** The values in the order first seen, each with the ids of the decisions that have it. */
const groups = (pairs: ReadonlyArray<readonly [string, string]>): Array<[string, string[]]> => {
  const byKey = new Map<string, string[]>()
  for (const [key, id] of pairs) {
    const list = byKey.get(key)
    if (list) list.push(id)
    else byKey.set(key, [id])
  }
  return [...byKey]
}

const unique = (xs: readonly string[]): string[] => [...new Set(xs)]

const evidenceOf = (d: TracedDecision): string[] => d.chain.flatMap((s) => s.evidence)

/** The evidence that at least two of three decisions rely on, in the order first seen. */
export const sharedEvidence = (a: TracedDecision, b: TracedDecision, c: TracedDecision): string[] => {
  const ea = new Set(evidenceOf(a)), eb = new Set(evidenceOf(b)), ec = new Set(evidenceOf(c))
  const inTwo = (e: string): boolean => (ea.has(e) ? 1 : 0) + (eb.has(e) ? 1 : 0) + (ec.has(e) ? 1 : 0) >= 2
  return unique([...evidenceOf(a), ...evidenceOf(b), ...evidenceOf(c)].filter(inTwo))
}

/**
 * The biases a list of decisions shows, most frequent first; among those of the same frequency
 * the confirmation ones, then recency, then anchoring, each in the order first seen.
 * - confirmation: at least `threshold` decisions whose outcomes have the same key;
 * - recency: some evidence is relied on by at least two of the last three decisions;
 * - anchoring: at least `threshold` decisions whose chains start with the same step.
 * With fewer than `threshold` decisions there is none.
 */
export const findBiases = (decisions: readonly TracedDecision[], threshold: number = DEFAULT_BIAS_THRESHOLD): Bias[] => {
  const th = wholeAtLeast(threshold, 2, DEFAULT_BIAS_THRESHOLD)
  if (decisions.length < th) return []
  const found: Bias[] = []

  for (const [pattern, ids] of groups(decisions.map((d) => [outcomeKey(d.outcome), d.id] as const))) {
    if (ids.length >= th) {
      found.push({
        kind: 'confirmation', pattern, frequency: ids.length, affectedDecisions: ids,
        description: `Repeated preference for outcomes matching '${pattern}' (${ids.length} times)`,
      })
    }
  }

  if (decisions.length >= 3) {
    const recent = decisions.slice(-3)
    const shared = sharedEvidence(recent[0], recent[1], recent[2])
    if (shared.length > 0) {
      found.push({
        kind: 'recency', pattern: shared.join(', '), frequency: 3, affectedDecisions: recent.map((d) => d.id),
        description: 'Last 3 decisions rely on overlapping evidence, suggesting recency bias',
      })
    }
  }

  const firsts = decisions.filter((d) => d.chain.length > 0).map((d) => [d.chain[0].description, d.id] as const)
  for (const [anchor, ids] of groups(firsts)) {
    if (ids.length >= th) {
      found.push({
        kind: 'anchoring', pattern: anchor, anchor, frequency: ids.length, affectedDecisions: ids,
        description: `Decisions anchored on '${anchor}' (${ids.length} decisions start from same premise)`,
      })
    }
  }

  // stable: those of the same frequency stay in the order above
  return found.map((b, i) => ({ b, i })).sort((x, y) => y.b.frequency - x.b.frequency || x.i - y.i)
    .map((x) => Object.freeze({ ...x.b, affectedDecisions: Object.freeze([...x.b.affectedDecisions]) }))
}

/** The text a blind spot is about. */
export const blindSpotSubject = (s: BlindSpot): string =>
  s.kind === 'assumed' ? s.assumption : s.kind === 'unexplored' ? s.area : s.topic

/**
 * The blind spots a list of decisions shows, most severe first, each once:
 * - assumed (high): the description of a step with a confidence below 0.3 and no evidence;
 * - unexplored (medium): an alternative that is the outcome of no decision;
 * - neglected (low), with four decisions or more: the description of a step of the first half of
 *   the decisions that no step of the second half has.
 */
export const findBlindSpotsIn = (decisions: readonly TracedDecision[]): BlindSpot[] => {
  const spots: BlindSpot[] = []

  const weak = decisions.flatMap((d) => d.chain.filter((s) => s.confidence < WEAK_CONFIDENCE && s.evidence.length === 0))
  for (const assumption of unique(weak.map((s) => s.description))) {
    spots.push({ kind: 'assumed', assumption, untested: true, severity: 'high' })
  }

  const chosen = new Set(decisions.map((d) => d.outcome))
  for (const area of unique(decisions.flatMap((d) => d.alternatives)).filter((a) => !chosen.has(a))) {
    spots.push({ kind: 'unexplored', area, reason: `Alternative '${area}' was listed but never selected`, severity: 'medium' })
  }

  if (decisions.length >= 4) {
    const midpoint = Math.floor(decisions.length / 2)
    const early = decisions.slice(0, midpoint)
    const late = new Set(decisions.slice(midpoint).flatMap((d) => d.chain.map((s) => s.description)))
    for (const topic of unique(early.flatMap((d) => d.chain.map((s) => s.description)))) {
      if (late.has(topic)) continue
      let lastConsidered = 0
      for (const d of early) if (d.chain.some((s) => s.description === topic)) lastConsidered = d.timestamp
      spots.push({ kind: 'neglected', topic, lastConsidered, severity: 'low' })
    }
  }
  return spots.map((s) => Object.freeze(s))
}

const isStrings = (v: unknown): v is string[] => Array.isArray(v) && v.every((x) => typeof x === 'string')

/** A copy of a step that nothing can change, or an error saying what is wrong with it. */
const frozenStep = (s: ReasoningStep, i: number): ReasoningStep => {
  if (s === null || typeof s !== 'object') throw new Error(`Reasoning step ${i} must be an object`)
  if (typeof s.description !== 'string') throw new Error(`Reasoning step ${i}: description must be a string`)
  if (!isStrings(s.evidence)) throw new Error(`Reasoning step ${i}: evidence must be a list of strings`)
  if (typeof s.confidence !== 'number' || !(s.confidence >= 0 && s.confidence <= 1)) {
    throw new Error(`Reasoning step ${i}: confidence must be a number from 0 to 1`)
  }
  return Object.freeze({ ...s, evidence: Object.freeze([...s.evidence]) })
}

// ---- Implementation -------------------------------------------------------

/** Create a mirror for self-modeling and reflection. */
export const createMirror = (config: MirrorConfig = {}): Mirror => {
  const biasThreshold = wholeAtLeast(config.biasThreshold, 2, DEFAULT_BIAS_THRESHOLD)
  const maxJournalEntries = wholeAtLeast(config.maxJournalEntries, 1, DEFAULT_MAX_JOURNAL_ENTRIES)
  const now = typeof config.now === 'function' ? config.now : Date.now

  let system: AttachableSystem | null = null
  let allDecisions: TracedDecision[] = []
  let lastBiases: Bias[] = []
  let lastBlindSpots: BlindSpot[] = []
  let allJournal: JournalEntry[] = []
  let seenBiases = new Set<string>()
  let seenBlindSpots = new Set<string>()
  let decisionCounter = 0
  let journalCounter = 0
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends MirrorEventName>(event: E, data: MirrorEventMap[E]): void => {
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

  const ensureAttached = (): AttachableSystem => {
    if (!system) throw new Error('No system attached. Call attach() first.')
    return system
  }

  const instance: Mirror = {
    attach(sys: AttachableSystem): void {
      if (sys === null || typeof sys !== 'object') {
        throw new Error('System must be an object with an id and a name')
      }
      if (typeof sys.id !== 'string' || sys.id.length === 0) {
        throw new Error('System id must be a non-empty string')
      }
      if (typeof sys.name !== 'string' || sys.name.length === 0) {
        throw new Error('System name must be a non-empty string')
      }
      // One mirror watches one system. Until 7 Dec 2026 a second attach took the place of the first
      // and the decisions of the two systems were looked at as one.
      if (system) throw new Error(`Already attached to system '${system.id}'. Call destroy() first.`)
      system = Object.freeze({ ...sys })
      emit('system:attached', { system })
    },

    traceDecision(
      description: string,
      outcome: string,
      chain: readonly ReasoningStep[],
      alternatives: readonly string[] = [],
    ): TracedDecision {
      const sys = ensureAttached()
      // What is traced is checked here: until 7 Dec 2026 an outcome that was no string was taken,
      // and every detection after it threw.
      if (typeof description !== 'string') throw new Error('Decision description must be a string')
      if (typeof outcome !== 'string') throw new Error('Decision outcome must be a string')
      if (!Array.isArray(chain) || chain.length === 0) {
        throw new Error('Reasoning chain must contain at least one step')
      }
      if (!isStrings(alternatives)) throw new Error('Alternatives must be a list of strings')
      // The decision is a copy that nothing can change: until 7 Dec 2026 it held the caller's own
      // lists, so a caller that wrote to them afterwards changed what had been traced.
      const steps = Object.freeze(chain.map(frozenStep))
      const decision: TracedDecision = Object.freeze({
        id: `dec-${++decisionCounter}`,
        systemId: sys.id,
        timestamp: now(),
        description,
        outcome,
        chain: steps,
        alternatives: Object.freeze([...alternatives]),
      })
      allDecisions.push(decision)
      emit('decision:traced', { decision })
      return decision
    },

    detectBiases(): readonly Bias[] {
      ensureAttached()
      const found = findBiases(allDecisions, biasThreshold)
      const fresh = found.filter((b) => !seenBiases.has(`${b.kind}\u0000${b.kind === 'recency' ? '' : b.pattern}`))
      for (const b of fresh) seenBiases.add(`${b.kind}\u0000${b.kind === 'recency' ? '' : b.pattern}`)
      lastBiases = found
      for (const bias of fresh) emit('bias:detected', { bias })
      return [...found]
    },

    findBlindSpots(): readonly BlindSpot[] {
      ensureAttached()
      const found = findBlindSpotsIn(allDecisions)
      const fresh = found.filter((s) => !seenBlindSpots.has(`${s.kind}\u0000${blindSpotSubject(s)}`))
      for (const s of fresh) seenBlindSpots.add(`${s.kind}\u0000${blindSpotSubject(s)}`)
      lastBlindSpots = found
      for (const blindSpot of fresh) emit('blindspot:found', { blindSpot })
      return [...found]
    },

    writeJournal(title: string): JournalEntry {
      ensureAttached()
      if (typeof title !== 'string' || title.length === 0) {
        throw new Error('Journal title must be a non-empty string')
      }

      const biasesFound = [...lastBiases]
      const blindSpotsFound = [...lastBlindSpots]
      const decisionCount = allDecisions.length
      const kinds = unique(biasesFound.map((b) => b.kind))

      const reflection = decisionCount === 0
        ? 'No decisions traced yet. The system awaits observation.'
        : `Reflected on ${decisionCount} decision(s). Found ${biasesFound.length} bias(es) and ${blindSpotsFound.length} blind spot(s). ` +
          `Key patterns: ${kinds.join(', ') || 'none detected'}.`

      const entry: JournalEntry = Object.freeze({
        id: `jrn-${++journalCounter}`,
        timestamp: now(),
        title,
        reflection,
        biasesFound: Object.freeze(biasesFound),
        blindSpotsFound: Object.freeze(blindSpotsFound),
        insightCount: biasesFound.length + blindSpotsFound.length,
      })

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
      return [...lastBiases]
    },

    blindSpots(): readonly BlindSpot[] {
      return [...lastBlindSpots]
    },

    journal(): readonly JournalEntry[] {
      return [...allJournal]
    },

    status(): MirrorStatus {
      return {
        attached: system !== null,
        systemId: system?.id ?? '',
        decisionsTraced: allDecisions.length,
        biasesDetected: lastBiases.length,
        blindSpotsFound: lastBlindSpots.length,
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
      allDecisions = []
      lastBiases = []
      lastBlindSpots = []
      allJournal = []
      seenBiases = new Set()
      seenBlindSpots = new Set()
      decisionCounter = 0
      journalCounter = 0
      eventHandlers.clear()
    },
  }

  return instance
}
