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

/** The longest wait one JavaScript timer can hold (about 24.8 days). A longer one counts as this one:
 *  given to the timer as it is, it would fire after 1 ms. */
const MAX_TIMER_MS = 2147483647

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
  /** The spec's name for addEcosystem (added 30 Nov 2026, beside the names the code already had). */
  observe(ecosystem: Ecosystem): void
  /** The spec's name for removeEcosystem. */
  unobserve(id: string): boolean
  /** The patterns of the last analysis; none before the first. */
  patterns(): readonly CompositionPattern[]
  /** The insights of the last analysis; none before the first. */
  insights(): readonly Insight[]
  /** Subscribe to events. */
  on<E extends ObserverEventName>(event: E, fn: (data: ObserverEventMap[E]) => void): Unsubscribe
  /** Tear down -- clears all state. */
  destroy(): void
}

export interface ObserverConfig {
  /** Contexts (observed primitives) a pair must be composed together in to be a pattern. Default 3. */
  readonly patternThreshold?: number
  /** A live primitive used by fewer observed primitives than this is a deprecation candidate. Default 1. */
  readonly deprecationThreshold?: number
  /** Maximum snapshots to retain. Default 100. */
  readonly maxSnapshots?: number
}

// ---- Pure helpers ---------------------------------------------------------

// The rules proved in Lean (Level8.lean, `observer_*`). Until 29 Nov 2026: a pair was counted once
// for each time it came in a composition, so a primitive listed twice made a "pair" with itself;
// the threshold was 2, not the spec's 3, and patterns of the same frequency came in no set order;
// merge candidates were any pattern seen 3 times in 2 ecosystems, whatever the threshold and with
// no shared responsibility; deprecation candidates were primitives with a low score, not little
// used; a score outlier was found in floating point; observing an ecosystem twice was an error.

const contexts = (ecosystems: ReadonlyMap<string, Ecosystem>): Array<[string, ObservedPrimitive]> => {
  const out: Array<[string, ObservedPrimitive]> = []
  for (const [ecoId, eco] of ecosystems) for (const p of eco.list()) out.push([ecoId, p])
  return out
}

const byText = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0)

/** The pairs of different primitives that at least `threshold` contexts compose from, most
 * frequent first, ties in the order of the names. */
const detectPatterns = (
  ecosystems: ReadonlyMap<string, Ecosystem>,
  threshold: number,
): CompositionPattern[] => {
  const pairs = new Map<string, { a: string; b: string; count: number; ecos: Set<string> }>()
  for (const [ecoId, prim] of contexts(ecosystems)) {
    const deps = [...new Set(prim.composesFrom)].sort(byText)
    for (let i = 0; i < deps.length; i++) {
      for (let j = i + 1; j < deps.length; j++) {
        const key = JSON.stringify([deps[i], deps[j]])
        const entry = pairs.get(key) ?? { a: deps[i], b: deps[j], count: 0, ecos: new Set<string>() }
        entry.count++
        entry.ecos.add(ecoId)
        pairs.set(key, entry)
      }
    }
  }
  return [...pairs.values()]
    .filter((e) => e.count >= threshold)
    .sort((x, y) => y.count - x.count || byText(x.a, y.a) || byText(x.b, y.b))
    .map((e) => ({ pair: [e.a, e.b] as const, frequency: e.count, ecosystems: [...e.ecos].sort(byText) }))
}

/** The primitives whose score is more than two standard deviations from the mean, in context order.
 * Three is the fewest scores it computes for, six the fewest it can flag one among: of n scores none
 * is more than sqrt(n - 1) deviations from their mean, which is two at n = 5. Compared as
 * (n x - S)^2 > 4 (n Q - S^2), exact on whole numbers from 0 to 1,000, up to 500 of them. On
 * fractions rounding can flag a score at exactly two, as the last of 0.4, 0.4, 0.4, 0.4, 0.41. A
 * deviation of about 1/30,000 of the scores or less counts as none: 12001 after five of 12000 is
 * not flagged. */
export const scoreOutliers = (prims: readonly ObservedPrimitive[]): ObservedPrimitive[] => {
  const scored = prims.filter((p) => typeof p.score === 'number')
  const n = scored.length
  const s = scored.reduce((a, p) => a + (p.score ?? 0), 0)
  const q = scored.reduce((a, p) => a + (p.score ?? 0) ** 2, 0)
  const spread = n * q - s * s
  if (n < 3 || spread <= 1e-9 * Math.max(1, n * q)) return []
  return scored.filter((p) => (n * (p.score ?? 0) - s) ** 2 > 4 * spread * (1 + 1e-12))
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

  // Score outliers: more than two standard deviations from the mean
  for (const p of scoreOutliers(allPrims)) {
    anomalies.push({
      type: 'score-outlier',
      description: `Primitive '${p.name}' score ${p.score} is more than 2 std devs from the mean`,
      primitives: [p.name],
      severity: 'medium',
    })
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
  patternThreshold: number,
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

  const allPrims = contexts(ecosystems).map(([, p]) => p)
  const tags = new Map<string, Set<string>>()
  for (const p of allPrims) {
    const s = tags.get(p.name) ?? new Set<string>()
    for (const t of p.tags) s.add(t)
    tags.set(p.name, s)
  }

  // Merge candidates: patterns seen in more than twice the threshold whose primitives share a tag
  for (const pattern of patterns) {
    const [a, b] = pattern.pair
    const shared = [...(tags.get(a) ?? [])].some((t) => tags.get(b)?.has(t))
    if (pattern.frequency > 2 * patternThreshold && shared) {
      insights.push({
        kind: 'merge-candidate',
        primitives: pattern.pair,
        reason: `Composed together ${pattern.frequency} times and share a tag`,
        confidence: Math.min(pattern.frequency / (4 * Math.max(1, patternThreshold)), 1),
      })
    }
  }

  // Deprecation candidates: live primitives that fewer observed primitives use than the threshold
  const live = [...new Set(allPrims.filter((p) => !p.deprecated).map((p) => p.name))].sort(byText)
  for (const name of live) {
    const usage = allPrims.filter((p) => p.composesFrom.includes(name)).length
    if (usage < deprecationThreshold) {
      insights.push({
        kind: 'deprecation-candidate',
        primitive: name,
        reason: `Used by ${usage} observed primitives, fewer than ${deprecationThreshold}`,
        confidence: 1,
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
    patternThreshold = 3,
    deprecationThreshold = 1,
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
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make the
      // next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
      for (const h of [...handlers]) {
        try { Promise.resolve(h(data)).catch(() => {}) } catch { /* dropped, as the emitter does without onError, an async listener's error too */ }
      }
    }
  }

  const instance: Observer = {
    addEcosystem(ecosystem: Ecosystem): void {
      if (!ecosystem.id || ecosystem.id.length === 0) {
        throw new Error('Ecosystem id must be a non-empty string')
      }
      // Observing the same ecosystem again changes nothing (until 29 Nov 2026 it was an error).
      if (ecosystems.has(ecosystem.id)) return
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
      const insights = generateInsights(ecosystems, patterns, patternThreshold, deprecationThreshold)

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
      intervalHandle = setInterval(() => instance.analyze(), Math.min(intervalMs, MAX_TIMER_MS))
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

    observe(ecosystem: Ecosystem): void { instance.addEcosystem(ecosystem) },
    unobserve(id: string): boolean { return instance.removeEcosystem(id) },
    patterns(): readonly CompositionPattern[] {
      return collectedSnapshots.length ? [...collectedSnapshots[collectedSnapshots.length - 1].patterns] : []
    },
    insights(): readonly Insight[] {
      return collectedSnapshots.length ? [...collectedSnapshots[collectedSnapshots.length - 1].insights] : []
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
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      handlers.push(entry)
      return () => {
        const idx = handlers.indexOf(entry)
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
