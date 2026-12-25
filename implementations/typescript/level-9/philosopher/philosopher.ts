/**
 * philosopher --- Level 9 Primitive
 *
 * Questions the structure of a system and shows what a change to it would do. It is given a
 * description of a system (primitives, what each depends on, rules), asks the questions that weigh
 * most, simulates a removal, a merge or a move to another level without changing anything, and
 * makes proposals that carry their simulations and a recommendation.
 *
 * The rules are proved in Lean on a small model (proofs/lean/Uncode/Level9.lean, `philosopher_*`)
 * and this code is compared with those definitions by scripts/philosopher_diff.py.
 *
 * Until 8 Dec 2026 the three languages held three designs under this name. This one and the Python
 * one had the same shape (load a system, generate questions, simulate a removal, a merge and a
 * restructure, propose), so that shape is now the design in every language. What changed here: the
 * graph is each primitive's `dependsOn` alone (it was `composesFrom` for some answers and a separate
 * `dependencies` list for others, and the two could disagree), a removal stops at
 * `maxSimulationDepth`, its impact is the share of the system it affects, questions are ranked and
 * kept to a budget, and a proposal is made from the changes a caller gives and carries a
 * recommendation (`generateProposals`, which made its own, is gone).
 *
 * Composes from:
 *   - Level-8 governor             (the rules)
 *   - Level-8 observer             (what depends on what)
 */

// ---- Types ----------------------------------------------------------------

/** A primitive of the system: its name, its level and the names it depends on. */
export interface SystemPrimitive {
  readonly name: string
  readonly level: number
  readonly dependsOn: readonly string[]
  readonly tags?: readonly string[]
  readonly essential?: boolean
  readonly description?: string
}

/** A rule of the system and the primitives it is about. */
export interface SystemRule {
  readonly name: string
  readonly description?: string
  readonly appliesTo: readonly string[]
}

/** The system the philosopher looks at. */
export interface SystemDescription {
  readonly name: string
  readonly primitives: readonly SystemPrimitive[]
  readonly rules?: readonly SystemRule[]
}

/** How much of the system a change touches, least first. */
export type ImpactLevel = 'none' | 'low' | 'medium' | 'high' | 'critical'
export type Recommendation = 'proceed' | 'defer' | 'reject'
export type QuestionKind = 'foundation' | 'necessity' | 'redundancy' | 'missing' | 'coherence'

/**
 * A question about the system. `weight` is what ranks it; `other` is the second name the question
 * is about (the other primitive, the missing name), or ''.
 */
export interface Question {
  readonly kind: QuestionKind
  readonly target: string
  readonly other: string
  readonly weight: number
  readonly text: string
}

/** What removing a primitive would do. `affected`: the primitives that rest on it, nearest first. */
export interface RemovalSimulation {
  readonly kind: 'removal'
  readonly target: string
  readonly affected: readonly string[]
  readonly impact: ImpactLevel
  readonly description: string
  readonly cascadeDepth: number
  readonly brokenDependencies: number
}

/** What merging two primitives would do. `affected`: the primitives that refer to one of the two. */
export interface MergeSimulation {
  readonly kind: 'merge'
  readonly target: string
  readonly other: string
  readonly affected: readonly string[]
  readonly impact: ImpactLevel
  readonly description: string
  readonly mergedName: string
  readonly dependsOn: readonly string[]
  readonly eliminatedDependencies: number
}

/** What moving a primitive to another level would do. `affected`: whose level order it breaks. */
export interface RestructureSimulation {
  readonly kind: 'restructure'
  readonly target: string
  readonly affected: readonly string[]
  readonly impact: ImpactLevel
  readonly description: string
  readonly fromLevel: number
  readonly toLevel: number
  readonly rules: readonly string[]
}

export type Simulation = RemovalSimulation | MergeSimulation | RestructureSimulation

/** One change of a proposal. */
export type Change =
  | { readonly kind: 'removal'; readonly target: string }
  | { readonly kind: 'merge'; readonly target: string; readonly other: string }
  | { readonly kind: 'restructure'; readonly target: string; readonly toLevel: number }

/** A proposal: its changes, the simulation of each, the worst impact among them, what is recommended. */
export interface Proposal {
  readonly id: string
  readonly title: string
  readonly changes: readonly Change[]
  readonly simulations: readonly Simulation[]
  readonly impact: ImpactLevel
  readonly recommendation: Recommendation
  readonly description: string
  readonly createdAt: number
}

/** The counts. */
export interface PhilosopherStatus {
  readonly loaded: boolean
  readonly systemName: string
  readonly primitives: number
  readonly rules: number
  readonly questions: number
  readonly simulations: number
  readonly proposals: number
}

export interface PhilosopherEventMap {
  'system:loaded': { name: string; primitives: number; rules: number }
  'question:generated': { question: Question }
  'simulation:complete': { simulation: Simulation }
  'proposal:created': { proposal: Proposal }
}

type PhilosopherEventName = keyof PhilosopherEventMap
type Unsubscribe = () => void

export interface Philosopher {
  /** Load a system description; it replaces the one before. The philosopher keeps its own copy. */
  loadSystem(system: SystemDescription): void
  /** Ask the questions that weigh most, heaviest first. They replace those of the call before. */
  generateQuestions(): readonly Question[]
  /** What removing a primitive would do. */
  simulateRemoval(primitiveName: string): RemovalSimulation
  /** What merging two primitives into one would do. */
  simulateMerge(nameA: string, nameB: string): MergeSimulation
  /** What moving a primitive to another level would do. */
  simulateRestructure(primitiveName: string, toLevel: number): RestructureSimulation
  /** Make a proposal from changes: each is simulated, the worst impact decides the recommendation. */
  propose(title: string, changes: readonly Change[]): Proposal
  /** The questions of the last generateQuestions(). */
  questions(): readonly Question[]
  /** Every simulation run, oldest first. */
  simulations(): readonly Simulation[]
  /** Every proposal, oldest first. */
  proposals(): readonly Proposal[]
  /** Current status. */
  status(): PhilosopherStatus
  /** Subscribe to events. */
  on<E extends PhilosopherEventName>(event: E, fn: (data: PhilosopherEventMap[E]) => void): Unsubscribe
  /** Forget the system, the questions, the simulations, the proposals and the listeners. */
  destroy(): void
}

export interface PhilosopherConfig {
  /** How many steps of dependents a simulation follows. Default 5. */
  readonly maxSimulationDepth?: number
  /** How many questions are asked at most. Default 10. */
  readonly maxQuestions?: number
}

// ---- The model (Level9.lean) ----------------------------------------------

const IMPACTS: readonly ImpactLevel[] = ['none', 'low', 'medium', 'high', 'critical']

const whole = (value: unknown, least: number): value is number =>
  typeof value === 'number' && Number.isInteger(value) && value >= least

const distinct = (names: readonly string[]): string[] => {
  const out: string[] = []
  for (const n of names) if (!out.includes(n)) out.push(n)
  return out
}

/**
 * What rests on `target`, step by step (`phLayers`): the first list is the primitives that depend
 * on the target, the next those that depend on one of the first and were not met yet, and so on for
 * at most `depth` steps. Each list is in the order of the system; the target is in none.
 */
export const cascadeLayers = (
  primitives: readonly SystemPrimitive[], target: string, depth: number,
): string[][] => {
  const seen = new Set<string>([target])
  let frontier = new Set<string>([target])
  const layers: string[][] = []
  for (let i = 0; i < depth; i++) {
    const next = primitives
      .filter(p => !seen.has(p.name) && p.dependsOn.some(d => frontier.has(d)))
      .map(p => p.name)
    if (next.length === 0) break
    layers.push(next)
    for (const n of next) seen.add(n)
    frontier = new Set(next)
  }
  return layers
}

/**
 * How much `affected` of `total` primitives is (`phImpact`): none for 0, low below a tenth, medium
 * below three tenths, high below six tenths, critical from there. Whole numbers only, so that every
 * language draws the lines at the same place.
 */
export const impactLevel = (affected: number, total: number): ImpactLevel => {
  if (affected <= 0) return 'none'
  if (10 * affected < total) return 'low'
  if (10 * affected < 3 * total) return 'medium'
  if (10 * affected < 6 * total) return 'high'
  return 'critical'
}

/** The worst of some impacts (`phWorst`); none when there is none. */
export const worstImpact = (impacts: readonly ImpactLevel[]): ImpactLevel =>
  IMPACTS[impacts.reduce((m, i) => Math.max(m, IMPACTS.indexOf(i)), 0)]

/** Proceed on none or low, defer on medium, reject on high or critical (`phRecommend`). */
export const recommend = (impact: ImpactLevel): Recommendation => {
  const rank = IMPACTS.indexOf(impact)
  return rank <= 1 ? 'proceed' : rank === 2 ? 'defer' : 'reject'
}

/**
 * Every question the system raises (`phCandidates`), before ranking: what rests on each primitive,
 * each primitive nothing depends on, each pair of one level sharing two dependencies or more, each
 * dependency that is not in the system, each rule about a name that is not.
 */
export const candidateQuestions = (system: SystemDescription, depth: number): Question[] => {
  const prims = system.primitives
  const names = new Set(prims.map(p => p.name))
  const total = prims.length
  const reach = new Map<string, number>()
  for (const p of prims) {
    reach.set(p.name, cascadeLayers(prims, p.name, depth).reduce((n, layer) => n + layer.length, 0))
  }
  const out: Question[] = []
  for (const p of prims) {
    const n = reach.get(p.name)!
    if (n >= 1) {
      out.push({
        kind: 'foundation', target: p.name, other: '', weight: n,
        text: `What would break if ${p.name} were removed? ${n} of ${total} primitives rest on it.`,
      })
    }
  }
  for (const p of prims) {
    if (!p.essential && !prims.some(q => q.name !== p.name && q.dependsOn.includes(p.name))) {
      out.push({
        kind: 'necessity', target: p.name, other: '', weight: 1,
        text: `Is ${p.name} necessary? Nothing depends on it.`,
      })
    }
  }
  for (let i = 0; i < prims.length; i++) {
    for (let j = i + 1; j < prims.length; j++) {
      const p = prims[i]
      const q = prims[j]
      if (p.level !== q.level) continue
      const shared = distinct(p.dependsOn).filter(d => q.dependsOn.includes(d))
      if (shared.length >= 2) {
        out.push({
          kind: 'redundancy', target: p.name, other: q.name, weight: shared.length,
          text: `Are ${p.name} and ${q.name} redundant? They share ${shared.length} dependencies.`,
        })
      }
    }
  }
  for (const p of prims) {
    for (const d of distinct(p.dependsOn)) {
      if (!names.has(d)) {
        out.push({
          kind: 'missing', target: p.name, other: d, weight: 1 + reach.get(p.name)!,
          text: `${p.name} depends on ${d}, which is not in the system.`,
        })
      }
    }
  }
  for (const rule of system.rules ?? []) {
    for (const t of distinct(rule.appliesTo)) {
      if (!names.has(t)) {
        out.push({
          kind: 'coherence', target: rule.name, other: t, weight: 1,
          text: `Rule "${rule.name}" applies to ${t}, which is not in the system.`,
        })
      }
    }
  }
  return out
}

/**
 * The `budget` heaviest candidates, heaviest first, those of one weight in the order they came
 * (`phRank`).
 */
export const rankQuestions = (candidates: readonly Question[], budget: number): Question[] =>
  candidates
    .map((q, i) => ({ q, i }))
    .sort((a, b) => b.q.weight - a.q.weight || a.i - b.i)
    .slice(0, budget)
    .map(x => x.q)

// ---- Implementation -------------------------------------------------------

/** Create a philosopher for foundation questioning. */
export const createPhilosopher = (config: PhilosopherConfig = {}): Philosopher => {
  const depth = whole(config.maxSimulationDepth, 1) ? config.maxSimulationDepth : 5
  const budget = whole(config.maxQuestions, 1) ? config.maxQuestions : 10

  let system: SystemDescription | null = null
  let lastQuestions: Question[] = []
  const allSimulations: Simulation[] = []
  const allProposals: Proposal[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()
  let nextId = 0

  const emit = <E extends PhilosopherEventName>(event: E, data: PhilosopherEventMap[E]): void => {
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

  const ensureLoaded = (): SystemDescription => {
    if (!system) throw new Error('No system loaded. Call loadSystem() first.')
    return system
  }

  const find = (sys: SystemDescription, name: string): SystemPrimitive => {
    const prim = sys.primitives.find(p => p.name === name)
    if (!prim) throw new Error(`Primitive '${name}' not found in system`)
    return prim
  }

  const checkLevel = (level: unknown): void => {
    if (!whole(level, 0)) throw new Error('Level must be a whole number of 0 or more')
  }

  const removal = (sys: SystemDescription, name: string): RemovalSimulation => {
    const layers = cascadeLayers(sys.primitives, name, depth)
    const affected = layers.flat()
    const total = sys.primitives.length
    return {
      kind: 'removal',
      target: name,
      affected,
      impact: impactLevel(affected.length, total),
      description: `Removing ${name} affects ${affected.length}/${total} primitives`,
      cascadeDepth: layers.length,
      brokenDependencies: layers.length > 0 ? layers[0].length : 0,
    }
  }

  const merge = (sys: SystemDescription, a: SystemPrimitive, b: SystemPrimitive): MergeSimulation => {
    const affected = sys.primitives
      .filter(p => p.name !== a.name && p.name !== b.name
        && (p.dependsOn.includes(a.name) || p.dependsOn.includes(b.name)))
      .map(p => p.name)
    const total = sys.primitives.length
    return {
      kind: 'merge',
      target: a.name,
      other: b.name,
      affected,
      impact: impactLevel(affected.length, total),
      description: `Merging ${a.name} and ${b.name}: ${affected.length}/${total} primitives refer to them`,
      mergedName: `${a.name}-${b.name}`,
      dependsOn: distinct([...a.dependsOn, ...b.dependsOn]).filter(d => d !== a.name && d !== b.name),
      eliminatedDependencies:
        (a.dependsOn.includes(b.name) ? 1 : 0) + (b.dependsOn.includes(a.name) ? 1 : 0),
    }
  }

  const restructure = (
    sys: SystemDescription, prim: SystemPrimitive, toLevel: number,
  ): RestructureSimulation => {
    const affected = sys.primitives
      .filter(p => p.name !== prim.name && (
        (prim.dependsOn.includes(p.name) && p.level >= toLevel)
        || (p.dependsOn.includes(prim.name) && p.level <= toLevel)))
      .map(p => p.name)
    return {
      kind: 'restructure',
      target: prim.name,
      affected,
      impact: affected.length > 0 ? 'high' : toLevel !== prim.level ? 'low' : 'none',
      description: `Moving ${prim.name} from level ${prim.level} to level ${toLevel} breaks the level order with ${affected.length} primitives`,
      fromLevel: prim.level,
      toLevel,
      rules: (sys.rules ?? []).filter(r => r.appliesTo.includes(prim.name)).map(r => r.name),
    }
  }

  const record = <S extends Simulation>(sim: S): S => {
    allSimulations.push(sim)
    emit('simulation:complete', { simulation: sim })
    return sim
  }

  const instance: Philosopher = {
    loadSystem(desc: SystemDescription): void {
      if (!desc || typeof desc.name !== 'string' || desc.name.trim().length === 0) {
        throw new Error('System name must be a non-empty string')
      }
      const seen = new Set<string>()
      const prims: SystemPrimitive[] = []
      for (const p of desc.primitives ?? []) {
        if (!p || typeof p.name !== 'string' || p.name.trim().length === 0) {
          throw new Error('Primitive name must be a non-empty string')
        }
        if (seen.has(p.name)) throw new Error(`Primitive '${p.name}' is in the system twice`)
        if (!whole(p.level, 0)) {
          throw new Error(`Level of '${p.name}' must be a whole number of 0 or more`)
        }
        seen.add(p.name)
        prims.push({
          name: p.name,
          level: p.level,
          dependsOn: [...(p.dependsOn ?? [])],
          tags: [...(p.tags ?? [])],
          essential: p.essential === true,
          description: p.description ?? '',
        })
      }
      const rules: SystemRule[] = (desc.rules ?? []).map(r => ({
        name: r.name, description: r.description ?? '', appliesTo: [...(r.appliesTo ?? [])],
      }))
      system = { name: desc.name, primitives: prims, rules }
      emit('system:loaded', { name: desc.name, primitives: prims.length, rules: rules.length })
    },

    generateQuestions(): readonly Question[] {
      const sys = ensureLoaded()
      const asked = rankQuestions(candidateQuestions(sys, depth), budget)
      lastQuestions = [...asked]
      for (const q of asked) emit('question:generated', { question: q })
      return asked
    },

    simulateRemoval(primitiveName: string): RemovalSimulation {
      const sys = ensureLoaded()
      find(sys, primitiveName)
      return record(removal(sys, primitiveName))
    },

    simulateMerge(nameA: string, nameB: string): MergeSimulation {
      const sys = ensureLoaded()
      const a = find(sys, nameA)
      const b = find(sys, nameB)
      if (a.name === b.name) throw new Error('A primitive cannot be merged with itself')
      return record(merge(sys, a, b))
    },

    simulateRestructure(primitiveName: string, toLevel: number): RestructureSimulation {
      const sys = ensureLoaded()
      const prim = find(sys, primitiveName)
      checkLevel(toLevel)
      return record(restructure(sys, prim, toLevel))
    },

    propose(title: string, changes: readonly Change[]): Proposal {
      const sys = ensureLoaded()
      if (typeof title !== 'string' || title.trim().length === 0) {
        throw new Error('Proposal title must be a non-empty string')
      }
      if (!Array.isArray(changes) || changes.length === 0) {
        throw new Error('A proposal needs at least one change')
      }
      const kept: Change[] = []
      const sims: Simulation[] = []
      for (const c of changes) { // every change is checked and worked out before anything is kept
        if (c && c.kind === 'removal') {
          find(sys, c.target)
          sims.push(removal(sys, c.target))
          kept.push({ kind: 'removal', target: c.target })
        } else if (c && c.kind === 'merge') {
          const a = find(sys, c.target)
          const b = find(sys, c.other)
          if (a.name === b.name) throw new Error('A primitive cannot be merged with itself')
          sims.push(merge(sys, a, b))
          kept.push({ kind: 'merge', target: c.target, other: c.other })
        } else if (c && c.kind === 'restructure') {
          const prim = find(sys, c.target)
          checkLevel(c.toLevel)
          sims.push(restructure(sys, prim, c.toLevel))
          kept.push({ kind: 'restructure', target: c.target, toLevel: c.toLevel })
        } else {
          throw new Error(`Unknown kind of change: ${String((c as { kind?: unknown } | null)?.kind)}`)
        }
      }
      for (const sim of sims) record(sim)
      const impact = worstImpact(sims.map(s => s.impact))
      const proposal: Proposal = {
        id: `proposal-${++nextId}`,
        title,
        changes: kept,
        simulations: sims,
        impact,
        recommendation: recommend(impact),
        description: `${sims.length} changes, worst impact ${impact}`,
        createdAt: Date.now(),
      }
      allProposals.push(proposal)
      emit('proposal:created', { proposal })
      return proposal
    },

    questions(): readonly Question[] {
      return [...lastQuestions]
    },

    simulations(): readonly Simulation[] {
      return [...allSimulations]
    },

    proposals(): readonly Proposal[] {
      return [...allProposals]
    },

    status(): PhilosopherStatus {
      return {
        loaded: system !== null,
        systemName: system?.name ?? '',
        primitives: system?.primitives.length ?? 0,
        rules: system?.rules?.length ?? 0,
        questions: lastQuestions.length,
        simulations: allSimulations.length,
        proposals: allProposals.length,
      }
    },

    on<E extends PhilosopherEventName>(event: E, fn: (data: PhilosopherEventMap[E]) => void): Unsubscribe {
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
      lastQuestions = []
      allSimulations.length = 0
      allProposals.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
