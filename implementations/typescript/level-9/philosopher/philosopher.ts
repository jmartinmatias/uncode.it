/**
 * philosopher --- Level 9 Primitive
 *
 * Foundation questioning engine. Loads a system description and generates
 * deep structural questions, runs what-if simulations (removal, merge,
 * restructuring), and produces proposals with impact analysis. Challenges
 * assumptions at every level of the hierarchy.
 *
 * Composes from:
 *   - Level-8 governor             (rule analysis and impact tracing)
 *   - Level-8 observer             (pattern and anomaly awareness)
 *   - Level-8 discoverer           (gap detection)
 */

// ---- Types ----------------------------------------------------------------

/** A primitive within the system description. */
export interface SystemPrimitive {
  readonly name: string
  readonly level: number
  readonly description: string
  readonly composesFrom: readonly string[]
  readonly tags: readonly string[]
}

/** A rule / invariant of the system. */
export interface SystemRule {
  readonly id: string
  readonly name: string
  readonly description: string
  readonly appliesTo: readonly string[]
}

/** A dependency between two primitives. */
export interface SystemDependency {
  readonly from: string
  readonly to: string
  readonly type: 'composition' | 'runtime' | 'conceptual'
}

/** The full system description loaded into the philosopher. */
export interface SystemDescription {
  readonly name: string
  readonly primitives: readonly SystemPrimitive[]
  readonly rules: readonly SystemRule[]
  readonly dependencies: readonly SystemDependency[]
  readonly hierarchy: readonly HierarchyLevel[]
}

/** A level in the hierarchy. */
export interface HierarchyLevel {
  readonly level: number
  readonly name: string
  readonly primitiveCount: number
}

/** Discriminated union for question types. */
export type Question =
  | ExistenceQuestion
  | StructureQuestion
  | NecessityQuestion
  | AlternativeQuestion

export interface ExistenceQuestion {
  readonly kind: 'existence'
  readonly target: string
  readonly question: string
  readonly depth: 'surface' | 'deep' | 'foundational'
}

export interface StructureQuestion {
  readonly kind: 'structure'
  readonly target: string
  readonly question: string
  readonly depth: 'surface' | 'deep' | 'foundational'
}

export interface NecessityQuestion {
  readonly kind: 'necessity'
  readonly target: string
  readonly question: string
  readonly depth: 'surface' | 'deep' | 'foundational'
}

export interface AlternativeQuestion {
  readonly kind: 'alternative'
  readonly target: string
  readonly question: string
  readonly depth: 'surface' | 'deep' | 'foundational'
}

/** Discriminated union for simulation types. */
export type Simulation =
  | RemovalSimulation
  | MergeSimulation
  | RestructureSimulation

export interface RemovalSimulation {
  readonly kind: 'removal'
  readonly target: string
  readonly affectedPrimitives: readonly string[]
  readonly brokenDependencies: number
  readonly cascadeDepth: number
  readonly severity: 'low' | 'medium' | 'high' | 'critical'
  readonly description: string
}

export interface MergeSimulation {
  readonly kind: 'merge'
  readonly targets: readonly [string, string]
  readonly mergedName: string
  readonly eliminatedDependencies: number
  readonly newDependencies: number
  readonly complexity: 'low' | 'medium' | 'high'
  readonly description: string
}

export interface RestructureSimulation {
  readonly kind: 'restructure'
  readonly target: string
  readonly fromLevel: number
  readonly toLevel: number
  readonly affectedPrimitives: readonly string[]
  readonly brokenRules: readonly string[]
  readonly description: string
}

/** A proposal from the philosopher with impact analysis. */
export interface PhilosophyProposal {
  readonly id: string
  readonly title: string
  readonly description: string
  readonly simulation: Simulation
  readonly questions: readonly Question[]
  readonly impactScore: number
  readonly riskScore: number
  readonly benefitScore: number
}

/** Status summary of the philosopher. */
export interface PhilosopherStatus {
  readonly loaded: boolean
  readonly systemName: string
  readonly primitives: number
  readonly rules: number
  readonly dependencies: number
  readonly questionsGenerated: number
  readonly simulationsRun: number
  readonly proposalsGenerated: number
}

export interface PhilosopherEventMap {
  'system:loaded': { name: string; primitives: number }
  'question:generated': { question: Question }
  'simulation:complete': { simulation: Simulation }
  'proposal:generated': { proposal: PhilosophyProposal }
}

type PhilosopherEventName = keyof PhilosopherEventMap
type Unsubscribe = () => void

export interface Philosopher {
  /** Load a system description for analysis. */
  loadSystem(system: SystemDescription): void
  /** Generate questions about structural aspects. */
  generateQuestions(): readonly Question[]
  /** Run a what-if removal simulation. */
  simulateRemoval(primitiveName: string): RemovalSimulation
  /** Run a what-if merge simulation. */
  simulateMerge(nameA: string, nameB: string): MergeSimulation
  /** Run a what-if restructuring simulation (move primitive to different level). */
  simulateRestructure(primitiveName: string, toLevel: number): RestructureSimulation
  /** Generate proposals with impact analysis. */
  generateProposals(): readonly PhilosophyProposal[]
  /** Get all generated questions. */
  questions(): readonly Question[]
  /** Get all simulations. */
  simulations(): readonly Simulation[]
  /** Get all proposals. */
  proposals(): readonly PhilosophyProposal[]
  /** Current status. */
  status(): PhilosopherStatus
  /** Subscribe to events. */
  on<E extends PhilosopherEventName>(event: E, fn: (data: PhilosopherEventMap[E]) => void): Unsubscribe
  /** Tear down. */
  destroy(): void
}

export interface PhilosopherConfig {
  /** Minimum cascade depth to flag a removal as critical. Default 3. */
  readonly criticalCascadeDepth?: number
  /** Maximum proposals to generate per run. Default 20. */
  readonly maxProposals?: number
}

// ---- Pure helpers ---------------------------------------------------------

/**
 * Build a reverse dependency map: for each primitive, which others depend on it.
 */
const buildDependents = (
  dependencies: readonly SystemDependency[],
): Map<string, readonly string[]> => {
  const result = new Map<string, string[]>()
  for (const dep of dependencies) {
    const list = result.get(dep.to) ?? []
    list.push(dep.from)
    result.set(dep.to, list)
  }
  return result
}

/**
 * Trace cascade from a removal using BFS.
 */
const traceCascade = (
  target: string,
  dependents: ReadonlyMap<string, readonly string[]>,
): { affected: readonly string[]; depth: number } => {
  const visited = new Set<string>()
  const queue: Array<{ name: string; depth: number }> = [{ name: target, depth: 0 }]
  let maxDepth = 0

  while (queue.length > 0) {
    const { name, depth } = queue.shift()!
    const deps = dependents.get(name) ?? []
    for (const dep of deps) {
      if (!visited.has(dep)) {
        visited.add(dep)
        maxDepth = Math.max(maxDepth, depth + 1)
        queue.push({ name: dep, depth: depth + 1 })
      }
    }
  }

  return { affected: Array.from(visited), depth: maxDepth }
}

/**
 * Generate structural questions about the system.
 */
const generateSystemQuestions = (system: SystemDescription): Question[] => {
  const questions: Question[] = []
  const primsByLevel = new Map<number, SystemPrimitive[]>()

  for (const p of system.primitives) {
    const list = primsByLevel.get(p.level) ?? []
    list.push(p)
    primsByLevel.set(p.level, list)
  }

  // Existence questions for each primitive
  for (const p of system.primitives) {
    questions.push({
      kind: 'existence',
      target: p.name,
      question: `Why does '${p.name}' exist as a separate primitive at level ${p.level}?`,
      depth: p.level <= 1 ? 'foundational' : p.level <= 4 ? 'deep' : 'surface',
    })
  }

  // Structure questions about levels with many primitives
  for (const [level, prims] of primsByLevel) {
    if (prims.length >= 3) {
      questions.push({
        kind: 'structure',
        target: `level-${level}`,
        question: `Level ${level} has ${prims.length} primitives. Could some be merged or factored differently?`,
        depth: 'deep',
      })
    }
  }

  // Necessity questions for rules
  for (const rule of system.rules) {
    questions.push({
      kind: 'necessity',
      target: rule.id,
      question: `Is rule '${rule.name}' still necessary? What would happen if it were removed?`,
      depth: 'deep',
    })
  }

  // Alternative questions for high-level primitives
  for (const p of system.primitives) {
    if (p.level >= 3 && p.composesFrom.length >= 2) {
      questions.push({
        kind: 'alternative',
        target: p.name,
        question: `Could '${p.name}' be composed differently? It currently depends on [${p.composesFrom.join(', ')}].`,
        depth: 'surface',
      })
    }
  }

  // Questions about dependency patterns
  const depCounts = new Map<string, number>()
  for (const dep of system.dependencies) {
    depCounts.set(dep.to, (depCounts.get(dep.to) ?? 0) + 1)
  }
  for (const [name, count] of depCounts) {
    if (count >= 3) {
      questions.push({
        kind: 'structure',
        target: name,
        question: `'${name}' is depended upon by ${count} other primitives. Is this coupling appropriate?`,
        depth: 'deep',
      })
    }
  }

  return questions
}

let proposalCounter = 0
const nextProposalId = (): string => `phil-${++proposalCounter}-${Date.now()}`

// ---- Implementation -------------------------------------------------------

/** Create a philosopher for foundation questioning. */
export const createPhilosopher = (config: PhilosopherConfig = {}): Philosopher => {
  const {
    criticalCascadeDepth = 3,
    maxProposals = 20,
  } = config

  let system: SystemDescription | null = null
  const allQuestions: Question[] = []
  const allSimulations: Simulation[] = []
  const allProposals: PhilosophyProposal[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends PhilosopherEventName>(event: E, data: PhilosopherEventMap[E]): void => {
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

  const ensureLoaded = (): SystemDescription => {
    if (!system) throw new Error('No system loaded. Call loadSystem() first.')
    return system
  }

  const instance: Philosopher = {
    loadSystem(desc: SystemDescription): void {
      if (!desc.name || desc.name.length === 0) {
        throw new Error('System name must be a non-empty string')
      }
      system = desc
      emit('system:loaded', { name: desc.name, primitives: desc.primitives.length })
    },

    generateQuestions(): readonly Question[] {
      const sys = ensureLoaded()
      const questions = generateSystemQuestions(sys)
      for (const q of questions) {
        allQuestions.push(q)
        emit('question:generated', { question: q })
      }
      return questions
    },

    simulateRemoval(primitiveName: string): RemovalSimulation {
      const sys = ensureLoaded()
      const prim = sys.primitives.find(p => p.name === primitiveName)
      if (!prim) throw new Error(`Primitive '${primitiveName}' not found in system`)

      const dependents = buildDependents(sys.dependencies)
      const { affected, depth } = traceCascade(primitiveName, dependents)

      const brokenDeps = sys.dependencies.filter(
        d => d.to === primitiveName || affected.includes(d.to),
      ).length

      const severity: 'low' | 'medium' | 'high' | 'critical' =
        depth >= criticalCascadeDepth ? 'critical' :
        depth >= 2 ? 'high' :
        affected.length >= 2 ? 'medium' : 'low'

      const sim: RemovalSimulation = {
        kind: 'removal',
        target: primitiveName,
        affectedPrimitives: affected,
        brokenDependencies: brokenDeps,
        cascadeDepth: depth,
        severity,
        description: `Removing '${primitiveName}' would affect ${affected.length} primitives with cascade depth ${depth}`,
      }

      allSimulations.push(sim)
      emit('simulation:complete', { simulation: sim })
      return sim
    },

    simulateMerge(nameA: string, nameB: string): MergeSimulation {
      const sys = ensureLoaded()
      const primA = sys.primitives.find(p => p.name === nameA)
      const primB = sys.primitives.find(p => p.name === nameB)
      if (!primA) throw new Error(`Primitive '${nameA}' not found in system`)
      if (!primB) throw new Error(`Primitive '${nameB}' not found in system`)

      const depsToA = sys.dependencies.filter(d => d.to === nameA).length
      const depsToB = sys.dependencies.filter(d => d.to === nameB).length
      const depsFromA = sys.dependencies.filter(d => d.from === nameA).length
      const depsFromB = sys.dependencies.filter(d => d.from === nameB).length

      // Merging eliminates cross-dependencies between A and B
      const crossDeps = sys.dependencies.filter(
        d => (d.from === nameA && d.to === nameB) || (d.from === nameB && d.to === nameA),
      ).length

      // New dependencies: union of both, minus cross-dependencies
      const totalDeps = depsToA + depsToB + depsFromA + depsFromB
      const complexity: 'low' | 'medium' | 'high' =
        totalDeps >= 8 ? 'high' : totalDeps >= 4 ? 'medium' : 'low'

      const sim: MergeSimulation = {
        kind: 'merge',
        targets: [nameA, nameB],
        mergedName: `${nameA}-${nameB}`,
        eliminatedDependencies: crossDeps,
        newDependencies: totalDeps - crossDeps * 2,
        complexity,
        description: `Merging '${nameA}' and '${nameB}' into '${nameA}-${nameB}' with complexity: ${complexity}`,
      }

      allSimulations.push(sim)
      emit('simulation:complete', { simulation: sim })
      return sim
    },

    simulateRestructure(primitiveName: string, toLevel: number): RestructureSimulation {
      const sys = ensureLoaded()
      const prim = sys.primitives.find(p => p.name === primitiveName)
      if (!prim) throw new Error(`Primitive '${primitiveName}' not found in system`)

      // Find primitives affected by the level change
      const affected: string[] = []
      for (const p of sys.primitives) {
        if (p.composesFrom.includes(primitiveName) && p.level <= toLevel) {
          affected.push(p.name)
        }
      }

      // Find rules that would be broken
      const brokenRules: string[] = []
      for (const rule of sys.rules) {
        if (rule.appliesTo.includes(primitiveName)) {
          brokenRules.push(rule.id)
        }
      }

      const sim: RestructureSimulation = {
        kind: 'restructure',
        target: primitiveName,
        fromLevel: prim.level,
        toLevel,
        affectedPrimitives: affected,
        brokenRules,
        description: `Moving '${primitiveName}' from L${prim.level} to L${toLevel} affects ${affected.length} primitives and breaks ${brokenRules.length} rules`,
      }

      allSimulations.push(sim)
      emit('simulation:complete', { simulation: sim })
      return sim
    },

    generateProposals(): readonly PhilosophyProposal[] {
      const sys = ensureLoaded()
      const proposals: PhilosophyProposal[] = []
      const dependents = buildDependents(sys.dependencies)

      // Generate removal proposals for primitives with low dependency counts
      for (const p of sys.primitives) {
        if (proposals.length >= maxProposals) break
        const depCount = (dependents.get(p.name) ?? []).length

        if (depCount === 0 && p.level > 0) {
          const sim = instance.simulateRemoval(p.name)
          const questions = allQuestions.filter(q => q.target === p.name)
          const impactScore = sim.affectedPrimitives.length / Math.max(sys.primitives.length, 1)
          const riskScore = sim.severity === 'critical' ? 1 : sim.severity === 'high' ? 0.7 : sim.severity === 'medium' ? 0.4 : 0.1
          const benefitScore = 1 - impactScore

          proposals.push({
            id: nextProposalId(),
            title: `Consider removing '${p.name}'`,
            description: `'${p.name}' at level ${p.level} has no dependents. ${sim.description}`,
            simulation: sim,
            questions,
            impactScore: Math.round(impactScore * 1000) / 1000,
            riskScore: Math.round(riskScore * 1000) / 1000,
            benefitScore: Math.round(benefitScore * 1000) / 1000,
          })
        }
      }

      // Generate merge proposals for primitives at same level with similar compositions
      const byLevel = new Map<number, SystemPrimitive[]>()
      for (const p of sys.primitives) {
        const list = byLevel.get(p.level) ?? []
        list.push(p)
        byLevel.set(p.level, list)
      }

      for (const [, prims] of byLevel) {
        for (let i = 0; i < prims.length; i++) {
          for (let j = i + 1; j < prims.length; j++) {
            if (proposals.length >= maxProposals) break
            const sharedDeps = prims[i].composesFrom.filter(
              d => prims[j].composesFrom.includes(d),
            )
            if (sharedDeps.length >= 2) {
              const sim = instance.simulateMerge(prims[i].name, prims[j].name)
              const questions = allQuestions.filter(
                q => q.target === prims[i].name || q.target === prims[j].name,
              )
              const impactScore = sim.newDependencies / Math.max(sys.dependencies.length, 1)
              const riskScore = sim.complexity === 'high' ? 0.8 : sim.complexity === 'medium' ? 0.5 : 0.2
              const benefitScore = sim.eliminatedDependencies > 0 ? 0.7 : 0.4

              proposals.push({
                id: nextProposalId(),
                title: `Consider merging '${prims[i].name}' and '${prims[j].name}'`,
                description: `Both share dependencies on [${sharedDeps.join(', ')}]. ${sim.description}`,
                simulation: sim,
                questions,
                impactScore: Math.round(impactScore * 1000) / 1000,
                riskScore: Math.round(riskScore * 1000) / 1000,
                benefitScore: Math.round(benefitScore * 1000) / 1000,
              })
            }
          }
        }
      }

      for (const prop of proposals) {
        allProposals.push(prop)
        emit('proposal:generated', { proposal: prop })
      }

      return proposals
    },

    questions(): readonly Question[] {
      return [...allQuestions]
    },

    simulations(): readonly Simulation[] {
      return [...allSimulations]
    },

    proposals(): readonly PhilosophyProposal[] {
      return [...allProposals]
    },

    status(): PhilosopherStatus {
      return {
        loaded: system !== null,
        systemName: system?.name ?? '',
        primitives: system?.primitives.length ?? 0,
        rules: system?.rules.length ?? 0,
        dependencies: system?.dependencies.length ?? 0,
        questionsGenerated: allQuestions.length,
        simulationsRun: allSimulations.length,
        proposalsGenerated: allProposals.length,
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
      allQuestions.length = 0
      allSimulations.length = 0
      allProposals.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
