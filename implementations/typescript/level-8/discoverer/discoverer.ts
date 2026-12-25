/**
 * discoverer --- Level 8 Primitive
 *
 * Autonomous discovery of new primitives. Analyzes a registry for gaps
 * (frequently composed pairs without a dedicated primitive), generates
 * spec proposals, tracks proposal lifecycle, and submits to a council
 * for evaluation.
 *
 * Composes from:
 *   - Level-7 registry            (primitive catalog + composition graph)
 *   - Level-6 council             (proposal evaluation)
 *   - Level-8 observer            (pattern detection data)
 */

// ---- Types ----------------------------------------------------------------

/** Minimal registry interface the discoverer needs. */
export interface DiscovererRegistry {
  readonly id: string
  list(): readonly RegistryPrimitive[]
}

/** A primitive as stored in a registry. */
export interface RegistryPrimitive {
  readonly name: string
  readonly level: number
  readonly lang: string
  readonly composesFrom: readonly string[]
  readonly tags: readonly string[]
  readonly score?: number
}

/** A detected gap -- a frequently composed pair lacking its own primitive. */
export interface Gap {
  readonly pair: readonly [string, string]
  readonly frequency: number
  readonly suggestedName: string
  readonly suggestedLevel: number
}

/** Proposal status lifecycle. */
export type ProposalStatus = 'draft' | 'submitted' | 'accepted' | 'rejected'

/** A proposal for a new primitive. */
export interface Proposal {
  readonly id: string
  readonly name: string
  readonly level: number
  readonly composesFrom: readonly string[]
  readonly description: string
  readonly rationale: string
  readonly gap: Gap
  status: ProposalStatus
  readonly createdAt: number
  evaluationScore?: number
  rejectionReason?: string
}

/** Council evaluator interface -- returns a score and optional feedback. */
export interface CouncilEvaluator {
  evaluate(proposal: Proposal): CouncilVerdict
}

export interface CouncilVerdict {
  readonly accepted: boolean
  readonly score: number
  readonly feedback?: string
}

/** Status summary of the discoverer. */
export interface DiscovererStatus {
  readonly registries: number
  readonly gaps: number
  readonly proposals: number
  readonly accepted: number
  readonly rejected: number
  readonly draft: number
  readonly submitted: number
}

export interface DiscovererEventMap {
  'gap:detected': { gap: Gap }
  'proposal:created': { proposal: Proposal }
  'proposal:submitted': { proposal: Proposal }
  'proposal:accepted': { proposal: Proposal; score: number }
  'proposal:rejected': { proposal: Proposal; reason: string }
}

type DiscovererEventName = keyof DiscovererEventMap
type Unsubscribe = () => void

export interface Discoverer {
  /** Add a registry to analyze. */
  addRegistry(registry: DiscovererRegistry): void
  /** Remove a registry by id. */
  removeRegistry(id: string): boolean
  /** Scan all registries for gaps. Returns newly detected gaps. */
  scan(): readonly Gap[]
  /** Generate proposals from detected gaps. Returns new proposals. */
  propose(): readonly Proposal[]
  /** Submit a draft proposal to the council for evaluation. */
  /** With no council given here or in the config it refuses. */
  submit(proposalId: string, council?: CouncilEvaluator): Proposal
  /** Submit all draft proposals. */
  submitAll(council?: CouncilEvaluator): readonly Proposal[]
  /** Get all proposals. */
  proposals(): readonly Proposal[]
  /** Get all detected gaps. */
  gaps(): readonly Gap[]
  /** Current status. */
  status(): DiscovererStatus
  /** Subscribe to events. */
  on<E extends DiscovererEventName>(event: E, fn: (data: DiscovererEventMap[E]) => void): Unsubscribe
  /** Tear down. */
  destroy(): void
}

export interface DiscovererConfig {
  /** Minimum co-occurrence count to consider a pair a gap. Default 2. */
  readonly gapThreshold?: number
  /** Council evaluator. With none here and none given to submit, submit refuses. */
  readonly council?: CouncilEvaluator
  /** Acceptance score threshold. Default 0.6. */
  readonly acceptanceThreshold?: number
}

// ---- Pure helpers ---------------------------------------------------------

const byText = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0)

/**
 * The gaps (Level8.lean, `dsGaps`): the pairs of two different names that at least `threshold`
 * primitives compose from, that no primitive composes from alone, and whose joined name no
 * primitive has; most frequent first, ties in the order of the names. Until 7 Dec 2026 a name
 * listed twice in one composition made a pair with itself and counted the pair twice, and gaps of
 * the same frequency came in the order they were met.
 */
const findGaps = (
  primitives: readonly RegistryPrimitive[],
  threshold: number,
): Gap[] => {
  const names = new Set(primitives.map(p => p.name))
  const sets = primitives.map(p => new Set(p.composesFrom))
  const pairs = new Map<string, { a: string; b: string; count: number }>()
  for (const set of sets) {
    const deps = [...set].sort(byText)
    for (let i = 0; i < deps.length; i++) {
      for (let j = i + 1; j < deps.length; j++) {
        const key = JSON.stringify([deps[i], deps[j]])
        const entry = pairs.get(key) ?? { a: deps[i], b: deps[j], count: 0 }
        entry.count++
        pairs.set(key, entry)
      }
    }
  }
  return [...pairs.values()]
    .filter(e => e.count >= threshold)
    .filter(e => !sets.some(set => set.size === 2 && set.has(e.a) && set.has(e.b)))
    .filter(e => !names.has(`${e.a}-${e.b}`))
    .sort((x, y) => y.count - x.count || byText(x.a, y.a) || byText(x.b, y.b))
    .map(e => ({
      pair: [e.a, e.b] as const,
      frequency: e.count,
      suggestedName: `${e.a}-${e.b}`,
      suggestedLevel: Math.max(0, ...primitives.filter(p => p.name === e.a || p.name === e.b).map(p => p.level)) + 1,
    }))
}

const pairKey = (pair: readonly [string, string]): string => JSON.stringify(pair)

// ---- Factory --------------------------------------------------------------

export function discoverer(config: DiscovererConfig = {}): Discoverer {
  const { council, acceptanceThreshold = 0.6 } = config
  // a threshold that is not a whole number of 1 or more counts as 1 (the rule of rows 216 and 254)
  const gapThreshold = config.gapThreshold === undefined ? 2
    : Number.isInteger(config.gapThreshold) ? Math.max(1, config.gapThreshold) : 1

  const registries = new Map<string, DiscovererRegistry>()
  const detectedGaps: Gap[] = []
  const seenPairs = new Set<string>()
  const allProposals: Proposal[] = []
  const proposalMap = new Map<string, Proposal>()
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()
  let proposalCounter = 0

  const emit = <E extends DiscovererEventName>(event: E, data: DiscovererEventMap[E]): void => {
    const handlers = eventHandlers.get(event)
    if (handlers) {
      for (const h of [...handlers]) {
        try { Promise.resolve(h(data)).catch(() => {}) } catch { /* dropped, as the emitter does without onError, an async listener's error too */ }
      }
    }
  }

  const collectPrimitives = (): RegistryPrimitive[] => {
    const all: RegistryPrimitive[] = []
    for (const reg of registries.values()) {
      all.push(...reg.list())
    }
    return all
  }

  const instance: Discoverer = {
    addRegistry(registry: DiscovererRegistry): void {
      if (typeof registry.id !== 'string' || registry.id.length === 0) {
        throw new Error('Registry id must be a non-empty string')
      }
      if (registries.has(registry.id)) {
        throw new Error(`Registry '${registry.id}' already registered`)
      }
      registries.set(registry.id, registry)
    },

    removeRegistry(id: string): boolean {
      return registries.delete(id)
    },

    scan(): readonly Gap[] {
      // The gaps are those of the primitives as they are now: a gap that a new primitive covers
      // goes, and a frequency follows the registries. Until 7 Dec 2026 a gap once found stayed for
      // good with the frequency of its first scan (the spec: "existing gaps are updated").
      const now = findGaps(collectPrimitives(), gapThreshold)
      detectedGaps.length = 0
      detectedGaps.push(...now)
      const fresh = now.filter(g => !seenPairs.has(pairKey(g.pair)))
      for (const gap of fresh) seenPairs.add(pairKey(gap.pair))
      for (const gap of fresh) emit('gap:detected', { gap })
      return fresh
    },

    propose(): readonly Proposal[] {
      instance.scan()

      // one proposal for a gap, whatever became of the first (`discoverer_one_proposal_per_gap`)
      const proposedPairs = new Set(allProposals.map(p => pairKey(p.gap.pair)))
      const newProposals: Proposal[] = []

      for (const gap of detectedGaps) {
        if (proposedPairs.has(pairKey(gap.pair))) continue

        const proposal: Proposal = {
          id: `proposal-${++proposalCounter}`,
          name: gap.suggestedName,
          level: gap.suggestedLevel,
          composesFrom: gap.pair,
          description: `Primitive that unifies ${gap.pair[0]} and ${gap.pair[1]} composition pattern`,
          rationale: `Pair (${gap.pair[0]}, ${gap.pair[1]}) co-occurs ${gap.frequency} times without a dedicated primitive`,
          gap,
          status: 'draft',
          createdAt: Date.now(),
        }

        allProposals.push(proposal)
        proposalMap.set(proposal.id, proposal)
        newProposals.push(proposal)
      }
      // told once all are in place, so that a listener that looks sees them all
      for (const proposal of newProposals) emit('proposal:created', { proposal })

      return newProposals
    },

    submit(proposalId: string, withCouncil?: CouncilEvaluator): Proposal {
      const proposal = proposalMap.get(proposalId)
      if (!proposal) {
        throw new Error(`Proposal '${proposalId}' not found`)
      }
      if (proposal.status !== 'draft') {
        throw new Error(`Proposal '${proposalId}' is not in draft status (current: ${proposal.status})`)
      }
      // Only a council decides. Until 7 Dec 2026 a discoverer with no council accepted every
      // proposal with a score of 1.0, which nobody had given.
      const judge = withCouncil ?? council
      if (!judge) {
        throw new Error(`Proposal '${proposalId}' cannot be submitted: no council`)
      }

      proposal.status = 'submitted'
      emit('proposal:submitted', { proposal })

      // A council that throws, or whose answer is not a verdict, has decided nothing: the proposal
      // is a draft again and can be submitted again. Until 7 Dec 2026 it stayed 'submitted' for good.
      let verdict: CouncilVerdict
      try {
        verdict = judge.evaluate(proposal)
        if (verdict === null || typeof verdict !== 'object' || typeof verdict.accepted !== 'boolean') {
          throw new Error(`Proposal '${proposalId}': the council gave no verdict`)
        }
      } catch (err) {
        proposal.status = 'draft'
        throw err
      }
      const score = typeof verdict.score === 'number' && Number.isFinite(verdict.score) ? verdict.score : undefined
      proposal.evaluationScore = score
      if (verdict.accepted && score !== undefined && score >= acceptanceThreshold) {
        proposal.status = 'accepted'
        emit('proposal:accepted', { proposal, score })
      } else {
        proposal.status = 'rejected'
        proposal.rejectionReason = typeof verdict.feedback === 'string' && verdict.feedback !== '' ? verdict.feedback
          : !verdict.accepted ? 'Rejected by the council'
          : score === undefined ? 'No score given'
          : `Score ${score} below threshold ${acceptanceThreshold}`
        emit('proposal:rejected', { proposal, reason: proposal.rejectionReason })
      }

      return proposal
    },

    submitAll(withCouncil?: CouncilEvaluator): readonly Proposal[] {
      const drafts = allProposals.filter(p => p.status === 'draft')
      return drafts.map(p => instance.submit(p.id, withCouncil))
    },

    proposals(): readonly Proposal[] {
      return [...allProposals]
    },

    gaps(): readonly Gap[] {
      return [...detectedGaps]
    },

    status(): DiscovererStatus {
      const count = (s: ProposalStatus): number => allProposals.filter(p => p.status === s).length
      return {
        registries: registries.size,
        gaps: detectedGaps.length,
        proposals: allProposals.length,
        accepted: count('accepted'),
        rejected: count('rejected'),
        draft: count('draft'),
        submitted: count('submitted'),
      }
    },

    on<E extends DiscovererEventName>(event: E, fn: (data: DiscovererEventMap[E]) => void): Unsubscribe {
      if (!eventHandlers.has(event)) {
        eventHandlers.set(event, [])
      }
      const handlers = eventHandlers.get(event)!
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      handlers.push(entry)
      return () => {
        const idx = handlers.indexOf(entry)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },

    destroy(): void {
      registries.clear()
      detectedGaps.length = 0
      seenPairs.clear()
      allProposals.length = 0
      proposalMap.clear()
      eventHandlers.clear()
    },
  }

  return instance
}
