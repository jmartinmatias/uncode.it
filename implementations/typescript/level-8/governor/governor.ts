/**
 * governor --- Level 8 Primitive
 *
 * Meta-governance and rule evolution. Governs a federation of factories,
 * evolves evaluation rules based on observed outcomes, resolves conflicts
 * between ecosystems, runs systemic audits, and detects cascade breakage
 * from lower-level changes.
 *
 * Composes from:
 *   - Level-7 federation          (factory pool management)
 *   - Level-7 registry            (primitive catalog)
 *   - Level-8 observer            (ecosystem intelligence)
 *   - Level-6 council             (evaluation rule templates)
 */

// ---- Types ----------------------------------------------------------------

/** A governed factory entry. */
export interface GovernedFactory {
  readonly id: string
  readonly name: string
  readonly ecosystemId: string
  readonly languages: readonly string[]
  readonly levels: readonly number[]
}

/** An evaluation rule that can evolve. */
export interface EvaluationRule {
  readonly id: string
  readonly name: string
  readonly description: string
  weight: number
  readonly minWeight: number
  readonly maxWeight: number
  readonly dimension: string
  successCount: number
  failureCount: number
  readonly createdAt: number
  evolvedAt: number
}

/** A conflict between ecosystems. */
export interface Conflict {
  readonly id: string
  readonly type: 'naming' | 'level-assignment' | 'composition-overlap' | 'standard-violation'
  readonly ecosystemA: string
  readonly ecosystemB: string
  readonly description: string
  readonly primitives: readonly string[]
  resolution?: string
  resolved: boolean
}

/** Audit finding from a systemic check. */
export interface AuditFinding {
  readonly severity: 'info' | 'warning' | 'error' | 'critical'
  readonly category: string
  readonly description: string
  readonly primitives: readonly string[]
  readonly ecosystemId?: string
}

/** Result of a systemic audit. */
export interface AuditReport {
  readonly timestamp: number
  readonly factoriesAudited: number
  readonly findings: readonly AuditFinding[]
  readonly score: number
}

/** A cascade breakage detection result. */
export interface CascadeBreakage {
  readonly source: string
  readonly sourceLevel: number
  readonly affected: readonly CascadeAffectedPrimitive[]
  readonly totalImpact: number
}

export interface CascadeAffectedPrimitive {
  readonly name: string
  readonly level: number
  readonly distance: number
  readonly ecosystemId: string
}

/** Minimal primitive shape for governor analysis. */
export interface GovernedPrimitive {
  readonly name: string
  readonly level: number
  readonly lang: string
  readonly composesFrom: readonly string[]
  readonly score?: number
  readonly ecosystemId: string
}

/** Ecosystem data source for the governor. */
export interface GovernedEcosystem {
  readonly id: string
  readonly name: string
  list(): readonly GovernedPrimitive[]
}

// ---- Governance rules, registered conflicts and rule audits ---------------
// Added 7 Dec 2026: the part of the governor that is the same in Python, TypeScript and Go, proved
// on a model in Lean (Level8.lean, `governor_*`) and compared by scripts/governor_diff.py. Until
// then this governor had none of it.

export type RuleStatus = 'active' | 'deprecated' | 'superseded'
export type AuditSeverity = 'info' | 'warning' | 'error' | 'critical'
export type ConflictSeverity = 'low' | 'medium' | 'high' | 'critical'

/** What a rule check is shown of a primitive. */
export interface PrimitiveView {
  readonly name: string
  readonly level: number
  readonly lang: string
  readonly score?: number
  readonly composesFrom?: readonly string[]
  readonly deprecated?: boolean
}

/** What a check answers when the primitive breaks the rule. */
export interface RuleViolation {
  readonly description: string
  readonly severity: AuditSeverity
}

/** A rule's check: null or undefined when the primitive passes, a violation when it does not. */
export type RuleCheck = (primitive: PrimitiveView) => RuleViolation | null | undefined

/** A governance rule. Every rule handed out is a frozen copy. */
export interface GovernanceRule {
  readonly id: string
  readonly name: string
  readonly description: string
  readonly check: RuleCheck
  readonly status: RuleStatus
  readonly version: number
  readonly createdAt: number
  readonly updatedAt: number
}

/** A conflict between primitives, registered by hand. */
export interface RegisteredConflict {
  readonly id: string
  readonly primitives: readonly string[]
  readonly description: string
  readonly severity: ConflictSeverity
  readonly resolution?: string
  readonly resolved: boolean
}

export interface RuleAuditFinding {
  readonly ruleId: string
  readonly primitive: string
  readonly description: string
  readonly severity: AuditSeverity
}

export interface RuleAuditReport {
  readonly findings: readonly RuleAuditFinding[]
  readonly rulesChecked: number
  readonly primitivesChecked: number
  readonly passed: number
  readonly failed: number
  readonly runAt: number
}

export interface GovernorStatus {
  readonly factories: number
  readonly ecosystems: number
  readonly rules: number
  readonly conflicts: number
  readonly resolvedConflicts: number
  readonly audits: number
  readonly cascadesDetected: number
  /** Governance rules that are active. */
  readonly rulesActive: number
  /** Governance rules, whatever their state. */
  readonly rulesTotal: number
  /** Registered conflicts. */
  readonly conflictsTotal: number
  /** Registered conflicts that are resolved. */
  readonly conflictsResolved: number
  /** Rule audits run. */
  readonly auditsRun: number
}

export interface GovernorEventMap {
  'rule:evolved': { rule: EvaluationRule; oldWeight: number; newWeight: number }
  'conflict:detected': { conflict: Conflict }
  'conflict:resolved': { conflict: Conflict | RegisteredConflict }
  'audit:complete': { report: AuditReport }
  'rule:added': { id: string; name: string }
  /** A governance rule evolved. Python and Go call it rule:evolved, a name taken here by the weights. */
  'rule:superseded': { oldId: string; newId: string; version: number }
  'rule:deprecated': { id: string; name: string }
  'conflict:registered': { id: string; primitives: readonly string[]; severity: ConflictSeverity }
  'audit:completed': { findings: number; passed: number; failed: number }
  'audit:finding': { ruleId: string; primitive: string; severity: AuditSeverity }
  'cascade:detected': { breakage: CascadeBreakage }
  'factory:registered': { factory: GovernedFactory }
  'factory:removed': { factoryId: string }
}

type GovernorEventName = keyof GovernorEventMap
type Unsubscribe = () => void

export interface Governor {
  /** Register a factory under governance. */
  registerFactory(factory: GovernedFactory): void
  /** Remove a factory from governance. */
  removeFactory(id: string): boolean
  /** Add an ecosystem data source. */
  addEcosystem(ecosystem: GovernedEcosystem): void
  /** Remove an ecosystem. */
  removeEcosystem(id: string): boolean
  /** Add an evaluation rule. */
  addRule(rule: EvaluationRule): void
  /** Evolve rules based on observed outcomes. */
  evolveRules(outcomes: readonly RuleOutcome[]): readonly EvaluationRule[]
  /** Detect conflicts between ecosystems. */
  detectConflicts(): readonly Conflict[]
  /** Resolve a conflict, detected or registered, by id with a resolution description. Final. */
  resolveConflict(conflictId: string, resolution: string): Conflict | RegisteredConflict
  /** Add a governance rule: a name, a description and a check. It is active, version 1. */
  addGovernanceRule(name: string, description: string, check: RuleCheck): GovernanceRule
  /** Replace an active rule's check: the old rule is superseded, the new one has a new id and the next version. */
  evolveRule(ruleId: string, check: RuleCheck, description?: string): GovernanceRule
  /** Deprecate an active rule. Final. */
  deprecateRule(ruleId: string): GovernanceRule
  /** The governance rules in the order they were made; only the active ones when asked. */
  governanceRules(activeOnly?: boolean): readonly GovernanceRule[]
  /** Register a conflict between at least two different primitives. */
  registerConflict(primitives: readonly string[], description: string, severity?: ConflictSeverity): RegisteredConflict
  /** The registered conflicts in the order they were made; only the unresolved ones when asked. */
  registeredConflicts(unresolvedOnly?: boolean): readonly RegisteredConflict[]
  /** Run every active governance rule on every primitive given. */
  auditRules(primitives: readonly PrimitiveView[]): RuleAuditReport
  /** Every rule audit report, oldest first. */
  ruleAuditReports(): readonly RuleAuditReport[]
  /** Run a systemic audit across all governed ecosystems. */
  audit(): AuditReport
  /** Detect cascade breakage from a change to a specific primitive. */
  detectCascade(primitiveName: string): CascadeBreakage
  /** Get all rules. */
  rules(): readonly EvaluationRule[]
  /** Get all conflicts. */
  conflicts(): readonly Conflict[]
  /** Current status. */
  status(): GovernorStatus
  /** Subscribe to events. */
  on<E extends GovernorEventName>(event: E, fn: (data: GovernorEventMap[E]) => void): Unsubscribe
  /** Tear down. */
  destroy(): void
}

/** Outcome of applying a rule -- used for rule evolution. */
export interface RuleOutcome {
  readonly ruleId: string
  readonly success: boolean
}

export interface GovernorConfig {
  /** Learning rate for rule weight evolution. Default 0.1. */
  readonly learningRate?: number
  /** Maximum number of audit reports to retain. Default 50. */
  readonly maxAuditReports?: number
  /** How many steps deep a change is followed for cascades. Default 3. */
  readonly cascadeDepth?: number
}

// ---- Pure helpers ---------------------------------------------------------

/**
 * Detect naming conflicts: same primitive name in different ecosystems
 * with different composition structures.
 */
const detectNamingConflicts = (
  ecosystems: ReadonlyMap<string, GovernedEcosystem>,
): Conflict[] => {
  const conflicts: Conflict[] = []
  const nameToPrimitives = new Map<string, GovernedPrimitive[]>()

  for (const eco of ecosystems.values()) {
    for (const prim of eco.list()) {
      const existing = nameToPrimitives.get(prim.name) ?? []
      existing.push(prim)
      nameToPrimitives.set(prim.name, existing)
    }
  }

  let conflictCounter = 0
  for (const [name, prims] of nameToPrimitives) {
    // Group by ecosystem
    const ecoGroups = new Map<string, GovernedPrimitive[]>()
    for (const p of prims) {
      const group = ecoGroups.get(p.ecosystemId) ?? []
      group.push(p)
      ecoGroups.set(p.ecosystemId, group)
    }

    if (ecoGroups.size < 2) continue

    const ecoIds = Array.from(ecoGroups.keys())
    // Compare first two ecosystems for conflicts
    for (let i = 0; i < ecoIds.length; i++) {
      for (let j = i + 1; j < ecoIds.length; j++) {
        const primsA = ecoGroups.get(ecoIds[i])!
        const primsB = ecoGroups.get(ecoIds[j])!
        const levelA = primsA[0].level
        const levelB = primsB[0].level
        const composesA = [...primsA[0].composesFrom].sort().join(',')
        const composesB = [...primsB[0].composesFrom].sort().join(',')

        if (levelA !== levelB) {
          conflicts.push({
            id: `conflict-${++conflictCounter}-${Date.now()}`,
            type: 'level-assignment',
            ecosystemA: ecoIds[i],
            ecosystemB: ecoIds[j],
            description: `Primitive '${name}' is L${levelA} in '${ecoIds[i]}' but L${levelB} in '${ecoIds[j]}'`,
            primitives: [name],
            resolved: false,
          })
        }

        if (composesA !== composesB && composesA.length > 0 && composesB.length > 0) {
          conflicts.push({
            id: `conflict-${++conflictCounter}-${Date.now()}`,
            type: 'composition-overlap',
            ecosystemA: ecoIds[i],
            ecosystemB: ecoIds[j],
            description: `Primitive '${name}' has different composition in '${ecoIds[i]}' vs '${ecoIds[j]}'`,
            primitives: [name],
            resolved: false,
          })
        }
      }
    }
  }

  return conflicts
}

/**
 * Build a dependency graph and walk it to find all primitives affected
 * by a change to the source primitive.
 */
const traceCascade = (
  sourceName: string,
  ecosystems: ReadonlyMap<string, GovernedEcosystem>,
  depth: number,
): CascadeBreakage => {
  // The rules proved in Lean (Level8.lean, `governor_*`). Until 29 Nov 2026 the cascade had no
  // depth (the spec's cascadeDepth, default 3); a loop back to the changed primitive counted it as
  // affected; a primitive in two ecosystems counted twice; the order was the order found.
  const allPrims: GovernedPrimitive[] = []
  const dependents = new Map<string, GovernedPrimitive[]>()
  let sourceLevel = 0
  for (const eco of ecosystems.values()) {
    for (const prim of eco.list()) {
      allPrims.push(prim)
      if (prim.name === sourceName) sourceLevel = prim.level
      for (const dep of prim.composesFrom) {
        const list = dependents.get(dep) ?? []
        list.push(prim)
        dependents.set(dep, list)
      }
    }
  }
  if (!allPrims.some((p) => p.name === sourceName)) {
    throw new Error(`Primitive '${sourceName}' not found`)
  }

  // Breadth first, one step at a time, at most `depth` steps; each name once, at its fewest steps.
  const affected: CascadeAffectedPrimitive[] = []
  const seen = new Set<string>([sourceName])
  let frontier = [sourceName]
  for (let distance = 1; distance <= depth && frontier.length > 0; distance++) {
    const next: string[] = []
    for (const name of frontier) {
      for (const dep of dependents.get(name) ?? []) {
        if (!seen.has(dep.name)) {
          seen.add(dep.name)
          next.push(dep.name)
          affected.push({ name: dep.name, level: dep.level, distance, ecosystemId: dep.ecosystemId })
        }
      }
    }
    frontier = next
  }
  affected.sort((a, b) => a.distance - b.distance || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0))

  return {
    source: sourceName,
    sourceLevel,
    affected,
    totalImpact: affected.length,
  }
}

/**
 * Run audit checks across all ecosystems.
 */
const runAuditChecks = (
  ecosystems: ReadonlyMap<string, GovernedEcosystem>,
  factories: ReadonlyMap<string, GovernedFactory>,
): AuditFinding[] => {
  const findings: AuditFinding[] = []
  const allPrims: GovernedPrimitive[] = []

  for (const eco of ecosystems.values()) {
    const prims = eco.list()
    allPrims.push(...prims)

    // Check: primitives with empty composesFrom above level 0
    for (const p of prims) {
      if (p.level > 0 && p.composesFrom.length === 0) {
        findings.push({
          severity: 'warning',
          category: 'composition',
          description: `Primitive '${p.name}' (L${p.level}) has no composesFrom -- higher-level primitives should compose from lower ones`,
          primitives: [p.name],
          ecosystemId: eco.id,
        })
      }
    }

    // Check: very low scores
    for (const p of prims) {
      if (typeof p.score === 'number' && p.score < 0.3) {
        findings.push({
          severity: 'error',
          category: 'quality',
          description: `Primitive '${p.name}' has critically low score: ${p.score.toFixed(2)}`,
          primitives: [p.name],
          ecosystemId: eco.id,
        })
      }
    }

    // Check: self-composition
    for (const p of prims) {
      if (p.composesFrom.includes(p.name)) {
        findings.push({
          severity: 'critical',
          category: 'composition',
          description: `Primitive '${p.name}' composes from itself`,
          primitives: [p.name],
          ecosystemId: eco.id,
        })
      }
    }
  }

  // Check: unresolved composition references
  const allNames = new Set(allPrims.map(p => p.name))
  for (const p of allPrims) {
    for (const dep of p.composesFrom) {
      if (!allNames.has(dep)) {
        findings.push({
          severity: 'warning',
          category: 'dependency',
          description: `Primitive '${p.name}' references '${dep}' which does not exist in any ecosystem`,
          primitives: [p.name, dep],
          ecosystemId: p.ecosystemId,
        })
      }
    }
  }

  // Check: ungoverned ecosystems (ecosystems without factories)
  const governedEcosystems = new Set(Array.from(factories.values()).map(f => f.ecosystemId))
  for (const eco of ecosystems.values()) {
    if (!governedEcosystems.has(eco.id)) {
      findings.push({
        severity: 'info',
        category: 'governance',
        description: `Ecosystem '${eco.id}' has no registered factory`,
        primitives: [],
        ecosystemId: eco.id,
      })
    }
  }

  return findings
}

// Ids are counted for the whole process, as in Python and Go: no two rules, and no two registered
// conflicts, of one process share an id.
let ruleCounter = 0
let registeredConflictCounter = 0
const nextId = (prefix: string, n: number): string => `${prefix}-${String(n).padStart(4, '0')}`

const blank = (text: unknown): boolean => typeof text !== 'string' || text.trim().length === 0
const AUDIT_SEVERITIES: readonly string[] = ['info', 'warning', 'error', 'critical']
const CONFLICT_SEVERITIES: readonly string[] = ['low', 'medium', 'high', 'critical']

// ---- Implementation -------------------------------------------------------

/** Create a governor for meta-governance and rule evolution. */
export function governor(config: GovernorConfig = {}): Governor {
  const {
    learningRate = 0.1,
    maxAuditReports = 50,
  } = config
  // A depth that is not a whole number of steps, 0 or more, is the default. Until 7 Dec 2026 a
  // negative depth or NaN reached nothing (in Go it gave 3) and 1.5 was taken as 1.
  const cascadeDepth = Number.isInteger(config.cascadeDepth) && (config.cascadeDepth as number) >= 0
    ? (config.cascadeDepth as number) : 3

  const factories = new Map<string, GovernedFactory>()
  const ecosystems = new Map<string, GovernedEcosystem>()
  const ruleMap = new Map<string, EvaluationRule>()
  const allConflicts: Conflict[] = []
  const conflictMap = new Map<string, Conflict>()
  const auditReports: AuditReport[] = []
  let cascadesDetected = 0
  const govRules = new Map<string, GovernanceRule>()
  const regConflicts = new Map<string, RegisteredConflict>()
  const ruleAudits: RuleAuditReport[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends GovernorEventName>(event: E, data: GovernorEventMap[E]): void => {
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

  const ruleOf = (ruleId: string): GovernanceRule => {
    const rule = govRules.get(ruleId)
    if (!rule) throw new Error(`Rule '${ruleId}' not found`)
    return rule
  }
  const handOut = <T extends object>(x: T): T => Object.freeze({ ...x })

  const instance: Governor = {
    registerFactory(factory: GovernedFactory): void {
      if (!factory.id || factory.id.length === 0) {
        throw new Error('Factory id must be a non-empty string')
      }
      if (factories.has(factory.id)) {
        throw new Error(`Factory '${factory.id}' already registered`)
      }
      factories.set(factory.id, factory)
      emit('factory:registered', { factory })
    },

    removeFactory(id: string): boolean {
      const existed = factories.delete(id)
      if (existed) {
        emit('factory:removed', { factoryId: id })
      }
      return existed
    },

    addEcosystem(ecosystem: GovernedEcosystem): void {
      if (!ecosystem.id || ecosystem.id.length === 0) {
        throw new Error('Ecosystem id must be a non-empty string')
      }
      if (ecosystems.has(ecosystem.id)) {
        throw new Error(`Ecosystem '${ecosystem.id}' already registered`)
      }
      ecosystems.set(ecosystem.id, ecosystem)
    },

    removeEcosystem(id: string): boolean {
      return ecosystems.delete(id)
    },

    addRule(rule: EvaluationRule): void {
      if (!rule.id || rule.id.length === 0) {
        throw new Error('Rule id must be a non-empty string')
      }
      if (ruleMap.has(rule.id)) {
        throw new Error(`Rule '${rule.id}' already exists`)
      }
      ruleMap.set(rule.id, rule)
    },

    evolveRules(outcomes: readonly RuleOutcome[]): readonly EvaluationRule[] {
      const evolved: EvaluationRule[] = []

      for (const outcome of outcomes) {
        const rule = ruleMap.get(outcome.ruleId)
        if (!rule) continue

        const oldWeight = rule.weight

        if (outcome.success) {
          rule.successCount++
          // Increase weight towards max
          rule.weight = Math.min(
            rule.maxWeight,
            rule.weight + learningRate * (rule.maxWeight - rule.weight),
          )
        } else {
          rule.failureCount++
          // Decrease weight towards min
          rule.weight = Math.max(
            rule.minWeight,
            rule.weight - learningRate * (rule.weight - rule.minWeight),
          )
        }

        rule.evolvedAt = Date.now()
        evolved.push(rule)
        emit('rule:evolved', { rule, oldWeight, newWeight: rule.weight })
      }

      return evolved
    },

    detectConflicts(): readonly Conflict[] {
      const newConflicts = detectNamingConflicts(ecosystems)
      const existingKeys = new Set(
        allConflicts.map(c => `${c.type}:${c.ecosystemA}:${c.ecosystemB}:${c.primitives.join(',')}`),
      )

      const fresh: Conflict[] = []
      for (const conflict of newConflicts) {
        const key = `${conflict.type}:${conflict.ecosystemA}:${conflict.ecosystemB}:${conflict.primitives.join(',')}`
        if (!existingKeys.has(key)) {
          allConflicts.push(conflict)
          conflictMap.set(conflict.id, conflict)
          fresh.push(conflict)
          emit('conflict:detected', { conflict })
        }
      }

      return fresh
    },

    resolveConflict(conflictId: string, resolution: string): Conflict | RegisteredConflict {
      const registered = regConflicts.get(conflictId)
      const conflict = conflictMap.get(conflictId)
      if (!registered && !conflict) {
        throw new Error(`Conflict '${conflictId}' not found`)
      }
      if ((registered ?? conflict)!.resolved) {
        throw new Error(`Conflict '${conflictId}' already resolved`)
      }
      // Until 7 Dec 2026 a conflict could be resolved with no words at all.
      if (blank(resolution)) {
        throw new Error('A resolution must say how the conflict was resolved')
      }
      if (registered) {
        const done = handOut({ ...registered, primitives: Object.freeze([...registered.primitives]), resolution, resolved: true })
        regConflicts.set(conflictId, done)
        emit('conflict:resolved', { conflict: done })
        return done
      }
      conflict!.resolution = resolution
      conflict!.resolved = true
      emit('conflict:resolved', { conflict: conflict! })
      return conflict!
    },

    addGovernanceRule(name: string, description: string, check: RuleCheck): GovernanceRule {
      if (blank(name)) throw new Error('Rule name must not be empty')
      if (typeof check !== 'function') throw new Error('Rule check must be a function')
      const now = Date.now()
      const rule = handOut<GovernanceRule>({
        id: nextId('rule', ++ruleCounter), name, description, check, status: 'active', version: 1, createdAt: now, updatedAt: now,
      })
      govRules.set(rule.id, rule)
      emit('rule:added', { id: rule.id, name })
      return rule
    },

    evolveRule(ruleId: string, check: RuleCheck, description?: string): GovernanceRule {
      const old = ruleOf(ruleId)
      if (old.status !== 'active') throw new Error(`Rule '${ruleId}' is ${old.status}, only an active rule evolves`)
      if (typeof check !== 'function') throw new Error('Rule check must be a function')
      const now = Date.now()
      govRules.set(ruleId, handOut({ ...old, status: 'superseded' as const, updatedAt: now }))
      const rule = handOut<GovernanceRule>({
        id: nextId('rule', ++ruleCounter), name: old.name, description: description || old.description, check,
        status: 'active', version: old.version + 1, createdAt: now, updatedAt: now,
      })
      govRules.set(rule.id, rule)
      emit('rule:superseded', { oldId: ruleId, newId: rule.id, version: rule.version })
      return rule
    },

    deprecateRule(ruleId: string): GovernanceRule {
      const old = ruleOf(ruleId)
      if (old.status !== 'active') throw new Error(`Rule '${ruleId}' is ${old.status}, only an active rule is deprecated`)
      const rule = handOut({ ...old, status: 'deprecated' as const, updatedAt: Date.now() })
      govRules.set(ruleId, rule)
      emit('rule:deprecated', { id: ruleId, name: rule.name })
      return rule
    },

    governanceRules(activeOnly = false): readonly GovernanceRule[] {
      return Array.from(govRules.values()).filter((r) => !activeOnly || r.status === 'active')
    },

    registerConflict(primitives: readonly string[], description: string, severity: ConflictSeverity = 'medium'): RegisteredConflict {
      if (!Array.isArray(primitives) || new Set(primitives).size < 2) {
        throw new Error('A conflict must involve at least 2 different primitives')
      }
      if (blank(description)) throw new Error('A conflict must have a description')
      if (!CONFLICT_SEVERITIES.includes(severity)) throw new Error(`Unknown conflict severity: ${String(severity)}`)
      const conflict = handOut<RegisteredConflict>({
        id: nextId('conflict', ++registeredConflictCounter), primitives: Object.freeze([...primitives]), description, severity, resolved: false,
      })
      regConflicts.set(conflict.id, conflict)
      emit('conflict:registered', { id: conflict.id, primitives: conflict.primitives, severity })
      return conflict
    },

    registeredConflicts(unresolvedOnly = false): readonly RegisteredConflict[] {
      return Array.from(regConflicts.values()).filter((c) => !unresolvedOnly || !c.resolved)
    },

    auditRules(primitives: readonly PrimitiveView[]): RuleAuditReport {
      const prims = [...primitives]
      const active = Array.from(govRules.values()).filter((r) => r.status === 'active')
      const findings: RuleAuditFinding[] = []
      let passedCount = 0
      for (const prim of prims) {
        for (const rule of active) {
          // A check that throws, or answers with something that is neither nothing nor a violation
          // with a text and one of the four severities, has not passed: a finding of severity error.
          let verdict: unknown
          try {
            verdict = rule.check(prim)
          } catch (err) {
            verdict = { description: `the check failed: ${err instanceof Error ? err.message : String(err)}`, severity: 'error' }
          }
          if (verdict === null || verdict === undefined) { passedCount++; continue }
          const v = verdict as Partial<RuleViolation>
          const sound = typeof verdict === 'object' && typeof v.description === 'string' && AUDIT_SEVERITIES.includes(v.severity as string)
          findings.push(Object.freeze({
            ruleId: rule.id,
            primitive: prim.name,
            description: sound ? v.description! : 'the check gave no verdict',
            severity: sound ? v.severity! : 'error',
          }))
        }
      }
      const report: RuleAuditReport = Object.freeze({
        findings: Object.freeze(findings), rulesChecked: active.length, primitivesChecked: prims.length,
        passed: passedCount, failed: findings.length, runAt: Date.now(),
      })
      ruleAudits.push(report)
      emit('audit:completed', { findings: findings.length, passed: passedCount, failed: findings.length })
      for (const f of findings) emit('audit:finding', { ruleId: f.ruleId, primitive: f.primitive, severity: f.severity })
      return report
    },

    ruleAuditReports(): readonly RuleAuditReport[] {
      return [...ruleAudits]
    },

    audit(): AuditReport {
      const findings = runAuditChecks(ecosystems, factories)

      // Compute score: start at 1.0, deduct for findings
      const deductions: Record<string, number> = {
        info: 0.01,
        warning: 0.05,
        error: 0.15,
        critical: 0.3,
      }
      let score = 1.0
      for (const f of findings) {
        score -= deductions[f.severity] ?? 0
      }
      score = Math.max(0, Math.round(score * 100) / 100)

      const report: AuditReport = {
        timestamp: Date.now(),
        factoriesAudited: factories.size,
        findings,
        score,
      }

      auditReports.push(report)
      if (auditReports.length > maxAuditReports) {
        auditReports.shift()
      }

      emit('audit:complete', { report })
      return report
    },

    detectCascade(primitiveName: string): CascadeBreakage {
      const breakage = traceCascade(primitiveName, ecosystems, cascadeDepth)
      if (breakage.totalImpact > 0) {
        cascadesDetected++
        emit('cascade:detected', { breakage })
      }
      return breakage
    },

    rules(): readonly EvaluationRule[] {
      return Array.from(ruleMap.values())
    },

    conflicts(): readonly Conflict[] {
      return [...allConflicts]
    },

    status(): GovernorStatus {
      const resolvedConflicts = allConflicts.filter(c => c.resolved).length
      return {
        factories: factories.size,
        ecosystems: ecosystems.size,
        rules: ruleMap.size,
        conflicts: allConflicts.length,
        resolvedConflicts,
        audits: auditReports.length,
        cascadesDetected,
        rulesActive: Array.from(govRules.values()).filter((r) => r.status === 'active').length,
        rulesTotal: govRules.size,
        conflictsTotal: regConflicts.size,
        conflictsResolved: Array.from(regConflicts.values()).filter((c) => c.resolved).length,
        auditsRun: ruleAudits.length,
      }
    },

    on<E extends GovernorEventName>(event: E, fn: (data: GovernorEventMap[E]) => void): Unsubscribe {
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
      factories.clear()
      ecosystems.clear()
      ruleMap.clear()
      allConflicts.length = 0
      conflictMap.clear()
      auditReports.length = 0
      cascadesDetected = 0
      govRules.clear()
      regConflicts.clear()
      ruleAudits.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
