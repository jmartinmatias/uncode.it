/**
 * observer --- Level 8 Primitive
 *
 * Meta-analysis across ecosystems. Monitors registries for composition
 * patterns, detects anomalies, generates insights (merge candidates,
 * deprecation candidates, quality trends), and emits structured events.
 *
 * Composes from:
 *   - Level-7 registry            (ecosystem data source)
 *   - Level-7 federation          (factory health data)
 *   - Level-2 emitter pattern     (event emission)
 */

// ---- Types ----------------------------------------------------------------

/** A primitive entry as seen by the observer -- language-agnostic. */
export interface ObservedPrimitive {
  readonly name: string
  readonly level: number
  readonly lang: string
  readonly composesFrom: readonly string[]
  readonly tags: readonly string[]
  readonly score?: number
  readonly deprecated?: boolean
}

/** An ecosystem (registry) that the observer can monitor. */
export interface Ecosystem {
  readonly id: string
  readonly name: string
  list(): ObservedPrimitive[]
}

/** Discriminated union for insight types. */
export type Insight =
  | MergeCandidateInsight
  | DeprecationCandidateInsight
  | QualityTrendInsight
  | CompositionPatternInsight

export interface MergeCandidateInsight {
  readonly kind: 'merge-candidate'
  readonly primitives: readonly string[]
  readonly reason: string
  readonly confidence: number
}

export interface DeprecationCandidateInsight {
  readonly kind: 'deprecation-candidate'
  readonly primitive: string
  readonly reason: string
  readonly confidence: number
}

export interface QualityTrendInsight {
  readonly kind: 'quality-trend'
  readonly direction: 'improving' | 'declining' | 'stable'
  readonly averageScore: number
  readonly sampleSize: number
}

export interface CompositionPatternInsight {
  readonly kind: 'composition-pattern'
  readonly pattern: readonly string[]
  readonly frequency: number
  readonly ecosystems: readonly string[]
}

/** A detected composition pattern: a pair of primitives commonly used together. */
export interface CompositionPattern {
  readonly pair: readonly [string, string]
  readonly frequency: number
  readonly ecosystems: readonly string[]
}

/** An anomaly detected across ecosystems. */
export interface Anomaly {
  readonly type: 'score-outlier' | 'orphan-primitive' | 'circular-composition' | 'cross-ecosystem-drift'
  readonly description: string
  readonly primitives: readonly string[]
  readonly severity: 'low' | 'medium' | 'high'
}

/** Snapshot of a single analysis run. */
export interface ObserverSnapshot {
  readonly timestamp: number
  readonly ecosystems: number
  readonly primitivesAnalyzed: number
  readonly patterns: readonly CompositionPattern[]
  readonly insights: readonly Insight[]
  readonly anomalies: readonly Anomaly[]
}

export interface ObserverStatus {
  readonly running: boolean
  readonly ecosystems: number
  readonly snapshots: number
  readonly totalInsights: number
  readonly totalAnomalies: number
}

export interface ObserverEventMap {
  'pattern:detected': { pattern: CompositionPattern }
  'insight:new': { insight: Insight }
  'anomaly:detected': { anomaly: Anomaly }
  'analysis:complete': { snapshot: ObserverSnapshot }
  'observer:started': { ecosystems: number }
  'observer:stopped': {}
}

type ObserverEventName = keyof ObserverEventMap
type Unsubscribe = () => void

export interface Observer {
  /** Add an ecosystem to monitor. */
  addEcosystem(ecosystem: Ecosystem): void
  /** Remove an ecosystem by id. */
  removeEcosystem(id: string): boolean
  /** Run a single analysis pass across all ecosystems. */
  analyze(): ObserverSnapshot
  /** Start periodic analysis (returns immediately). */
  start(intervalMs?: number): void
  /** Stop periodic analysis. */
  stop(): void
  /** Get all snapshots collected so far. */
  snapshots(): readonly ObserverSnapshot[]
  /** Current status. */
  status(): ObserverStatus
  /** Subscribe to events. */
  on<E extends ObserverEventName>(event: E, fn: (data: ObserverEventMap[E]) => void): Unsubscribe
  /** Tear down -- clears all state. */
  destroy(): void
}

export interface ObserverConfig {
  /** Minimum co-occurrence count to consider a composition pattern. Default 2. */
  readonly patternThreshold?: number
  /** Score below which a primitive is flagged for deprecation. Default 0.3. */
  readonly deprecationScoreThreshold?: number
  /** Maximum snapshots to retain. Default 100. */
  readonly maxSnapshots?: number
}

// ---- Pure helpers ---------------------------------------------------------

/**
 * Count how often each pair of primitives appears together in composesFrom
 * across all ecosystems. Returns sorted by frequency descending.
 */
const detectPatterns = (
  ecosystems: ReadonlyMap<string, Ecosystem>,
  threshold: number,
): CompositionPattern[] => {
  const pairCounts = new Map<string, { count: number; ecos: Set<string> }>()

  for (const [ecoId, eco] of ecosystems) {
    const prims = eco.list()
    for (const prim of prims) {
      const deps = [...prim.composesFrom].sort()
      for (let i = 0; i < deps.length; i++) {
        for (let j = i + 1; j < deps.length; j++) {
          const key = `${deps[i]}::${deps[j]}`
          const entry = pairCounts.get(key) ?? { count: 0, ecos: new Set<string>() }
          entry.count++
          entry.ecos.add(ecoId)
          pairCounts.set(key, entry)
        }
      }
    }
  }

  const patterns: CompositionPattern[] = []
  for (const [key, entry] of pairCounts) {
    if (entry.count >= threshold) {
      const [a, b] = key.split('::')
      patterns.push({
        pair: [a, b] as const,
        frequency: entry.count,
        ecosystems: Array.from(entry.ecos),
      })
    }
  }

  return patterns.sort((a, b) => b.frequency - a.frequency)
}

/**
 * Detect anomalies: orphan primitives (composed by nothing, compose nothing),
 * score outliers, and circular compositions.
 */
const detectAnomalies = (
  ecosystems: ReadonlyMap<string, Ecosystem>,
): Anomaly[] => {
  const anomalies: Anomaly[] = []
  const allPrims: ObservedPrimitive[] = []
  const composedBy = new Set<string>()
  const composes = new Set<string>()

  for (const eco of ecosystems.values()) {
    const prims = eco.list()
    allPrims.push(...prims)
    for (const p of prims) {
      if (p.composesFrom.length > 0) composes.add(p.name)
      for (const dep of p.composesFrom) composedBy.add(dep)
    }
  }

  // Orphan detection: level > 0 primitives that are neither composed-by nor compose-from
  for (const p of allPrims) {
    if (p.level > 0 && !composedBy.has(p.name) && p.composesFrom.length === 0) {
      anomalies.push({
        type: 'orphan-primitive',
        description: `Primitive '${p.name}' (L${p.level}) has no composition relationships`,
        primitives: [p.name],
        severity: 'medium',
      })
    }
  }

  // Score outlier detection
  const scored = allPrims.filter(p => typeof p.score === 'number')
  if (scored.length > 2) {
    const mean = scored.reduce((s, p) => s + (p.score ?? 0), 0) / scored.length
    const stdDev = Math.sqrt(
      scored.reduce((s, p) => s + Math.pow((p.score ?? 0) - mean, 2), 0) / scored.length,
    )
    if (stdDev > 0) {
      for (const p of scored) {
        const z = Math.abs((p.score ?? 0) - mean) / stdDev
        if (z > 2) {
          anomalies.push({
            type: 'score-outlier',
            description: `Primitive '${p.name}' score ${p.score?.toFixed(2)} is ${z.toFixed(1)} std devs from mean`,
            primitives: [p.name],
            severity: z > 3 ? 'high' : 'medium',
          })
        }
      }
    }
  }

  // Circular composition detection (depth-limited BFS)
  const nameToComposesFrom = new Map<string, readonly string[]>()
  for (const p of allPrims) {
    nameToComposesFrom.set(p.name, p.composesFrom)
  }
  for (const p of allPrims) {
    const visited = new Set<string>()
    const queue = [...p.composesFrom]
    while (queue.length > 0) {
      const current = queue.shift()!
      if (current === p.name) {
        anomalies.push({
          type: 'circular-composition',
          description: `Circular composition detected involving '${p.name}'`,
          primitives: [p.name],
          severity: 'high',
        })
        break
      }
      if (!visited.has(current)) {
        visited.add(current)
        const deps = nameToComposesFrom.get(current)
        if (deps) queue.push(...deps)
      }
    }
  }

  return anomalies
}

/**
 * Generate insights from patterns, anomalies, and raw primitive data.
 */
const generateInsights = (
  ecosystems: ReadonlyMap<string, Ecosystem>,
  patterns: readonly CompositionPattern[],
  deprecationThreshold: number,
): Insight[] => {
  const insights: Insight[] = []

  // Composition pattern insights
  for (const pattern of patterns) {
    insights.push({
      kind: 'composition-pattern',
      pattern: pattern.pair,
      frequency: pattern.frequency,
      ecosystems: pattern.ecosystems,
    })
  }

  // Merge candidates: pairs that appear together very frequently across multiple ecosystems
  for (const pattern of patterns) {
    if (pattern.frequency >= 3 && pattern.ecosystems.length >= 2) {
      insights.push({
        kind: 'merge-candidate',
        primitives: pattern.pair,
        reason: `Co-occur ${pattern.frequency} times across ${pattern.ecosystems.length} ecosystems`,
        confidence: Math.min(pattern.frequency / 5, 1),
      })
    }
  }

  // Deprecation candidates: low-score, deprecated, or unused primitives
  const allPrims: ObservedPrimitive[] = []
  for (const eco of ecosystems.values()) {
    allPrims.push(...eco.list())
  }

  for (const p of allPrims) {
    if (typeof p.score === 'number' && p.score < deprecationThreshold && !p.deprecated) {
      insights.push({
        kind: 'deprecation-candidate',
        primitive: p.name,
        reason: `Score ${p.score.toFixed(2)} below threshold ${deprecationThreshold}`,
        confidence: 1 - p.score / deprecationThreshold,
      })
    }
  }

  // Quality trend insight
  const scored = allPrims.filter(p => typeof p.score === 'number')
  if (scored.length > 0) {
    const avg = scored.reduce((s, p) => s + (p.score ?? 0), 0) / scored.length
    const direction: 'improving' | 'declining' | 'stable' =
      avg >= 0.8 ? 'improving' : avg <= 0.4 ? 'declining' : 'stable'
    insights.push({
      kind: 'quality-trend',
      direction,
      averageScore: avg,
      sampleSize: scored.length,
    })
  }

  return insights
}

// ---- Implementation -------------------------------------------------------

/** Create an observer that performs meta-analysis across ecosystems. */
export function observer(config: ObserverConfig = {}): Observer {
  const {
    patternThreshold = 2,
    deprecationScoreThreshold = 0.3,
    maxSnapshots = 100,
  } = config

  const ecosystems = new Map<string, Ecosystem>()
  const collectedSnapshots: ObserverSnapshot[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()
  let intervalHandle: ReturnType<typeof setInterval> | null = null
  let running = false

  const emit = <E extends ObserverEventName>(event: E, data: ObserverEventMap[E]): void => {
    const handlers = eventHandlers.get(event)
    if (handlers) {
      for (const h of handlers) h(data)
    }
  }

  const instance: Observer = {
    addEcosystem(ecosystem: Ecosystem): void {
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

    analyze(): ObserverSnapshot {
      // Gather all primitives count
      let primitivesAnalyzed = 0
      for (const eco of ecosystems.values()) {
        primitivesAnalyzed += eco.list().length
      }

      // Pure analysis functions
      const patterns = detectPatterns(ecosystems, patternThreshold)
      const anomalies = detectAnomalies(ecosystems)
      const insights = generateInsights(ecosystems, patterns, deprecationScoreThreshold)

      const snapshot: ObserverSnapshot = {
        timestamp: Date.now(),
        ecosystems: ecosystems.size,
        primitivesAnalyzed,
        patterns,
        insights,
        anomalies,
      }

      collectedSnapshots.push(snapshot)
      if (collectedSnapshots.length > maxSnapshots) {
        collectedSnapshots.shift()
      }

      // Emit events for each detected item
      for (const pattern of patterns) {
        emit('pattern:detected', { pattern })
      }
      for (const insight of insights) {
        emit('insight:new', { insight })
      }
      for (const anomaly of anomalies) {
        emit('anomaly:detected', { anomaly })
      }
      emit('analysis:complete', { snapshot })

      return snapshot
    },

    start(intervalMs = 60_000): void {
      if (running) return
      running = true
      emit('observer:started', { ecosystems: ecosystems.size })
      // Run once immediately, then on interval
      instance.analyze()
      intervalHandle = setInterval(() => instance.analyze(), intervalMs)
    },

    stop(): void {
      if (!running) return
      running = false
      if (intervalHandle !== null) {
        clearInterval(intervalHandle)
        intervalHandle = null
      }
      emit('observer:stopped', {})
    },

    snapshots(): readonly ObserverSnapshot[] {
      return [...collectedSnapshots]
    },

    status(): ObserverStatus {
      return {
        running,
        ecosystems: ecosystems.size,
        snapshots: collectedSnapshots.length,
        totalInsights: collectedSnapshots.reduce((s, snap) => s + snap.insights.length, 0),
        totalAnomalies: collectedSnapshots.reduce((s, snap) => s + snap.anomalies.length, 0),
      }
    },

    on<E extends ObserverEventName>(event: E, fn: (data: ObserverEventMap[E]) => void): Unsubscribe {
      if (!eventHandlers.has(event)) {
        eventHandlers.set(event, [])
      }
      const handlers = eventHandlers.get(event)!
      handlers.push(fn as (data: unknown) => void)
      return () => {
        const idx = handlers.indexOf(fn as (data: unknown) => void)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },

    destroy(): void {
      instance.stop()
      ecosystems.clear()
      collectedSnapshots.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
