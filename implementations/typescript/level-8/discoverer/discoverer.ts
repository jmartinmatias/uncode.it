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
  submit(proposalId: string): Proposal
  /** Submit all draft proposals. */
  submitAll(): readonly Proposal[]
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
  /** Council evaluator. If not provided, all proposals are auto-accepted. */
  readonly council?: CouncilEvaluator
  /** Acceptance score threshold. Default 0.6. */
  readonly acceptanceThreshold?: number
}

// ---- Pure helpers ---------------------------------------------------------

/**
 * Compute pair co-occurrence frequencies from a set of primitives.
 */
const computePairFrequencies = (
  primitives: readonly RegistryPrimitive[],
): Map<string, { pair: readonly [string, string]; count: number }> => {
  const pairMap = new Map<string, { pair: readonly [string, string]; count: number }>()

  for (const prim of primitives) {
    const deps = [...prim.composesFrom].sort()
    for (let i = 0; i < deps.length; i++) {
      for (let j = i + 1; j < deps.length; j++) {
        const key = `${deps[i]}::${deps[j]}`
        const existing = pairMap.get(key)
        if (existing) {
          pairMap.set(key, { pair: existing.pair, count: existing.count + 1 })
        } else {
          pairMap.set(key, { pair: [deps[i], deps[j]] as const, count: 1 })
        }
      }
    }
  }

  return pairMap
}

/**
 * Find gaps: frequently co-occurring pairs that do not have a dedicated primitive.
 */
const findGaps = (
  primitives: readonly RegistryPrimitive[],
  threshold: number,
): Gap[] => {
  const existingNames = new Set(primitives.map(p => p.name))
  const pairFreqs = computePairFrequencies(primitives)
  const gaps: Gap[] = []

  for (const [, { pair, count }] of pairFreqs) {
    if (count < threshold) continue

    // Check if a primitive already exists that composes from exactly this pair
    const alreadyCovered = primitives.some(
      p => p.composesFrom.length === 2 &&
        p.composesFrom.includes(pair[0]) &&
        p.composesFrom.includes(pair[1]),
    )
    if (alreadyCovered) continue

    const suggestedName = `${pair[0]}-${pair[1]}`
    if (existingNames.has(suggestedName)) continue

    // Suggested level: max level of the two constituents + 1
    const maxLevel = Math.max(
      ...primitives.filter(p => pair.includes(p.name)).map(p => p.level),
      0,
    )

    gaps.push({
      pair,
      frequency: count,
      suggestedName,
      suggestedLevel: maxLevel + 1,
    })
  }

  return gaps.sort((a, b) => b.frequency - a.frequency)
}

let proposalCounter = 0
const nextProposalId = (): string => `proposal-${++proposalCounter}-${Date.now()}`

// ---- Implementation -------------------------------------------------------

/** Create a discoverer that autonomously finds gaps and proposes new primitives. */
export function discoverer(config: DiscovererConfig = {}): Discoverer {
  const {
    gapThreshold = 2,
    council,
    acceptanceThreshold = 0.6,
  } = config

  const registries = new Map<string, DiscovererRegistry>()
  const detectedGaps: Gap[] = []
  const allProposals: Proposal[] = []
  const proposalMap = new Map<string, Proposal>()
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends DiscovererEventName>(event: E, data: DiscovererEventMap[E]): void => {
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

  /** Collect all primitives from all registries. */
  const collectPrimitives = (): RegistryPrimitive[] => {
    const all: RegistryPrimitive[] = []
    for (const reg of registries.values()) {
      all.push(...reg.list())
    }
    return all
  }

  const instance: Discoverer = {
    addRegistry(registry: DiscovererRegistry): void {
      if (!registry.id || registry.id.length === 0) {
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
      const primitives = collectPrimitives()
      const newGaps = findGaps(primitives, gapThreshold)

      // De-duplicate against already detected gaps
      const existingKeys = new Set(detectedGaps.map(g => `${g.pair[0]}::${g.pair[1]}`))
      const fresh: Gap[] = []
      for (const gap of newGaps) {
        const key = `${gap.pair[0]}::${gap.pair[1]}`
        if (!existingKeys.has(key)) {
          detectedGaps.push(gap)
          fresh.push(gap)
          emit('gap:detected', { gap })
        }
      }

      return fresh
    },

    propose(): readonly Proposal[] {
      // Scan first to ensure gaps are up to date
      instance.scan()

      // Create proposals for gaps that don't already have one
      const proposedPairs = new Set(
        allProposals.map(p => `${p.gap.pair[0]}::${p.gap.pair[1]}`),
      )
      const newProposals: Proposal[] = []

      for (const gap of detectedGaps) {
        const key = `${gap.pair[0]}::${gap.pair[1]}`
        if (proposedPairs.has(key)) continue

        const proposal: Proposal = {
          id: nextProposalId(),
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
        emit('proposal:created', { proposal })
      }

      return newProposals
    },

    submit(proposalId: string): Proposal {
      const proposal = proposalMap.get(proposalId)
      if (!proposal) {
        throw new Error(`Proposal '${proposalId}' not found`)
      }
      if (proposal.status !== 'draft') {
        throw new Error(`Proposal '${proposalId}' is not in draft status (current: ${proposal.status})`)
      }

      proposal.status = 'submitted'
      emit('proposal:submitted', { proposal })

      // Evaluate via council
      if (council) {
        const verdict = council.evaluate(proposal)
        proposal.evaluationScore = verdict.score
        if (verdict.accepted && verdict.score >= acceptanceThreshold) {
          proposal.status = 'accepted'
          emit('proposal:accepted', { proposal, score: verdict.score })
        } else {
          proposal.status = 'rejected'
          proposal.rejectionReason = verdict.feedback ?? `Score ${verdict.score} below threshold`
          emit('proposal:rejected', { proposal, reason: proposal.rejectionReason })
        }
      } else {
        // No council -- auto-accept
        proposal.evaluationScore = 1.0
        proposal.status = 'accepted'
        emit('proposal:accepted', { proposal, score: 1.0 })
      }

      return proposal
    },

    submitAll(): readonly Proposal[] {
      const drafts = allProposals.filter(p => p.status === 'draft')
      return drafts.map(p => instance.submit(p.id))
    },

    proposals(): readonly Proposal[] {
      return [...allProposals]
    },

    gaps(): readonly Gap[] {
      return [...detectedGaps]
    },

    status(): DiscovererStatus {
      let accepted = 0
      let rejected = 0
      let draft = 0
      let submitted = 0
      for (const p of allProposals) {
        switch (p.status) {
          case 'accepted': accepted++; break
          case 'rejected': rejected++; break
          case 'draft': draft++; break
          case 'submitted': submitted++; break
        }
      }
      return {
        registries: registries.size,
        gaps: detectedGaps.length,
        proposals: allProposals.length,
        accepted,
        rejected,
        draft,
        submitted,
      }
    },

    on<E extends DiscovererEventName>(event: E, fn: (data: DiscovererEventMap[E]) => void): Unsubscribe {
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
      registries.clear()
      detectedGaps.length = 0
      allProposals.length = 0
      proposalMap.clear()
      eventHandlers.clear()
    },
  }

  return instance
}
