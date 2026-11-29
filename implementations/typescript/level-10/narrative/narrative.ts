/**
 * narrative --- Level 10 Primitive (Conscience)
 *
 * Temporal coherence engine. Chronicles system events, organizes into
 * chapters, tracks narrative arcs (origin -> trajectory -> destination),
 * detects mission drift, and generates meaning reports (value assessment
 * for stakeholders).
 *
 * Composes from:
 *   - Level-9 philosopher   (structural questioning and impact analysis)
 */

// ---- Types ----------------------------------------------------------------

/** Discriminated union for chronicle event types. */
export type ChronicleEvent =
  | MilestoneEvent
  | IncidentEvent
  | ShiftEvent
  | DiscoveryEvent

export interface MilestoneEvent {
  readonly kind: 'milestone'
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly description: string
  readonly significance: 'minor' | 'moderate' | 'major'
}

export interface IncidentEvent {
  readonly kind: 'incident'
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly description: string
  readonly severity: 'low' | 'medium' | 'high' | 'critical'
  readonly resolved: boolean
}

export interface ShiftEvent {
  readonly kind: 'shift'
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly description: string
  readonly from: string
  readonly to: string
}

export interface DiscoveryEvent {
  readonly kind: 'discovery'
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly description: string
  readonly impact: 'low' | 'medium' | 'high'
}

/** A chapter grouping related events. */
export interface Chapter {
  readonly id: string
  readonly title: string
  readonly startTime: number
  readonly endTime: number
  readonly events: readonly ChronicleEvent[]
  readonly summary: string
  readonly theme: string
}

/** A narrative arc tracking trajectory from origin to destination. */
export interface NarrativeArc {
  readonly id: string
  readonly name: string
  readonly origin: string
  readonly trajectory: string
  readonly destination: string
  readonly progress: number
  readonly events: readonly string[]
  readonly status: 'active' | 'completed' | 'abandoned' | 'drifted'
}

/** Discriminated union for drift types. */
export type MissionDrift =
  | GradualDrift
  | SuddenDrift
  | ScopeDrift

export interface GradualDrift {
  readonly kind: 'gradual'
  readonly arcId: string
  readonly description: string
  readonly severity: 'low' | 'medium' | 'high'
  readonly eventCount: number
}

export interface SuddenDrift {
  readonly kind: 'sudden'
  readonly arcId: string
  readonly description: string
  readonly severity: 'low' | 'medium' | 'high'
  readonly triggerEvent: string
}

export interface ScopeDrift {
  readonly kind: 'scope'
  readonly arcId: string
  readonly description: string
  readonly severity: 'low' | 'medium' | 'high'
  readonly originalScope: string
  readonly currentScope: string
}

/** A meaning report assessing value for stakeholders. */
export interface MeaningReport {
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly period: { readonly start: number; readonly end: number }
  readonly chaptersReviewed: number
  readonly arcsTracked: number
  readonly driftsDetected: number
  readonly valueAssessment: string
  readonly coherenceScore: number
  readonly insights: readonly string[]
}

/** Status summary of the narrative engine. */
export interface NarrativeStatus {
  readonly eventsChronicled: number
  readonly chaptersFormed: number
  readonly arcsTracked: number
  readonly driftsDetected: number
  readonly reportsGenerated: number
}

/** Event map for narrative events. */
export interface NarrativeEventMap {
  'event:chronicled': { event: ChronicleEvent }
  'chapter:formed': { chapter: Chapter }
  'arc:updated': { arc: NarrativeArc }
  'drift:detected': { drift: MissionDrift }
  'report:generated': { report: MeaningReport }
}

type NarrativeEventName = keyof NarrativeEventMap
type Unsubscribe = () => void

/** Configuration for the narrative engine. */
export interface NarrativeConfig {
  /** Maximum events per chapter before auto-splitting. Default 10. */
  readonly maxEventsPerChapter?: number
  /** Drift detection sensitivity (0-1). Default 0.5. */
  readonly driftSensitivity?: number
}

/** The Narrative interface -- temporal coherence engine. */
export interface Narrative {
  /** Chronicle a system event. */
  chronicle(event: ChronicleEvent): void
  /** Organize events into chapters. */
  formChapters(): readonly Chapter[]
  /** Define or update a narrative arc. */
  trackArc(name: string, origin: string, destination: string): NarrativeArc
  /** Advance an arc with a new event. */
  advanceArc(arcId: string, eventId: string, trajectory: string): NarrativeArc
  /** Complete an arc. */
  completeArc(arcId: string): NarrativeArc
  /** Detect mission drift across active arcs. */
  detectDrift(): readonly MissionDrift[]
  /** Generate a meaning report for a time period. */
  generateReport(title: string, start: number, end: number): MeaningReport
  /** Get all chronicled events. */
  events(): readonly ChronicleEvent[]
  /** Get all chapters. */
  chapters(): readonly Chapter[]
  /** Get all arcs. */
  arcs(): readonly NarrativeArc[]
  /** Current status. */
  status(): NarrativeStatus
  /** Subscribe to events. */
  on<E extends NarrativeEventName>(event: E, fn: (data: NarrativeEventMap[E]) => void): Unsubscribe
  /** Tear down. */
  destroy(): void
}

// ---- Pure helpers ---------------------------------------------------------

let chapterCounter = 0
const nextChapterId = (): string => `ch-${++chapterCounter}-${Date.now()}`

let arcCounter = 0
const nextArcId = (): string => `arc-${++arcCounter}-${Date.now()}`

let reportCounter = 0
const nextReportId = (): string => `rpt-${++reportCounter}-${Date.now()}`

/**
 * Derive a theme from a set of events based on their dominant kind.
 */
const deriveTheme = (events: readonly ChronicleEvent[]): string => {
  const counts = new Map<string, number>()
  for (const e of events) {
    counts.set(e.kind, (counts.get(e.kind) ?? 0) + 1)
  }
  let dominant = 'mixed'
  let maxCount = 0
  for (const [kind, count] of counts) {
    if (count > maxCount) {
      dominant = kind
      maxCount = count
    }
  }
  const themeMap: Record<string, string> = {
    milestone: 'Progress and Achievement',
    incident: 'Challenges and Resolution',
    shift: 'Transition and Change',
    discovery: 'Exploration and Learning',
    mixed: 'Diverse Activity',
  }
  return themeMap[dominant] ?? 'Diverse Activity'
}

/**
 * Generate a chapter summary from its events.
 */
const summarizeChapter = (events: readonly ChronicleEvent[]): string => {
  const milestones = events.filter(e => e.kind === 'milestone').length
  const incidents = events.filter(e => e.kind === 'incident').length
  const shifts = events.filter(e => e.kind === 'shift').length
  const discoveries = events.filter(e => e.kind === 'discovery').length

  const parts: string[] = []
  if (milestones > 0) parts.push(`${milestones} milestone(s)`)
  if (incidents > 0) parts.push(`${incidents} incident(s)`)
  if (shifts > 0) parts.push(`${shifts} shift(s)`)
  if (discoveries > 0) parts.push(`${discoveries} discovery(ies)`)

  return `${events.length} events chronicled: ${parts.join(', ')}.`
}

/**
 * Compute coherence score: how well events align with active arcs.
 */
const computeCoherence = (
  events: readonly ChronicleEvent[],
  arcs: readonly NarrativeArc[],
): number => {
  if (events.length === 0) return 1
  const arcEventIds = new Set(arcs.flatMap(a => a.events))
  const alignedCount = events.filter(e => arcEventIds.has(e.id)).length
  return Math.round((alignedCount / events.length) * 100) / 100
}

// ---- Implementation -------------------------------------------------------

/** Create a narrative engine for temporal coherence. */
export const createNarrative = (config: NarrativeConfig = {}): Narrative => {
  const {
    maxEventsPerChapter = 10,
    driftSensitivity = 0.5,
  } = config

  const allEvents: ChronicleEvent[] = []
  const allChapters: Chapter[] = []
  const allArcs: NarrativeArc[] = []
  const allDrifts: MissionDrift[] = []
  const allReports: MeaningReport[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends NarrativeEventName>(event: E, data: NarrativeEventMap[E]): void => {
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

  const instance: Narrative = {
    chronicle(event: ChronicleEvent): void {
      if (!event.id || event.id.length === 0) {
        throw new Error('Event must have a non-empty id')
      }
      if (!event.title || event.title.length === 0) {
        throw new Error('Event must have a non-empty title')
      }
      if (allEvents.some(e => e.id === event.id)) {
        throw new Error(`Event with id '${event.id}' already chronicled`)
      }
      allEvents.push(event)
      emit('event:chronicled', { event })
    },

    formChapters(): readonly Chapter[] {
      if (allEvents.length === 0) return []

      const sorted = [...allEvents].sort((a, b) => a.timestamp - b.timestamp)
      const newChapters: Chapter[] = []

      for (let i = 0; i < sorted.length; i += maxEventsPerChapter) {
        const chunk = sorted.slice(i, i + maxEventsPerChapter)
        const chapterNum = Math.floor(i / maxEventsPerChapter) + 1
        const chapter: Chapter = {
          id: nextChapterId(),
          title: `Chapter ${chapterNum}`,
          startTime: chunk[0].timestamp,
          endTime: chunk[chunk.length - 1].timestamp,
          events: chunk,
          summary: summarizeChapter(chunk),
          theme: deriveTheme(chunk),
        }
        newChapters.push(chapter)
        emit('chapter:formed', { chapter })
      }

      allChapters.length = 0
      allChapters.push(...newChapters)
      return newChapters
    },

    trackArc(name: string, origin: string, destination: string): NarrativeArc {
      if (!name || name.length === 0) {
        throw new Error('Arc name must be a non-empty string')
      }
      const arc: NarrativeArc = {
        id: nextArcId(),
        name,
        origin,
        trajectory: origin,
        destination,
        progress: 0,
        events: [],
        status: 'active',
      }
      allArcs.push(arc)
      emit('arc:updated', { arc })
      return arc
    },

    advanceArc(arcId: string, eventId: string, trajectory: string): NarrativeArc {
      const idx = allArcs.findIndex(a => a.id === arcId)
      if (idx === -1) throw new Error(`Arc '${arcId}' not found`)

      const existing = allArcs[idx]
      if (existing.status !== 'active') {
        throw new Error(`Arc '${arcId}' is not active (status: ${existing.status})`)
      }

      const eventExists = allEvents.some(e => e.id === eventId)
      if (!eventExists) throw new Error(`Event '${eventId}' not found in chronicle`)

      const newProgress = Math.min(existing.progress + (1 / Math.max(allEvents.length, 5)), 1)

      const updated: NarrativeArc = {
        ...existing,
        trajectory,
        progress: Math.round(newProgress * 100) / 100,
        events: [...existing.events, eventId],
      }

      allArcs[idx] = updated
      emit('arc:updated', { arc: updated })
      return updated
    },

    completeArc(arcId: string): NarrativeArc {
      const idx = allArcs.findIndex(a => a.id === arcId)
      if (idx === -1) throw new Error(`Arc '${arcId}' not found`)

      const updated: NarrativeArc = {
        ...allArcs[idx],
        progress: 1,
        status: 'completed',
      }
      allArcs[idx] = updated
      emit('arc:updated', { arc: updated })
      return updated
    },

    detectDrift(): readonly MissionDrift[] {
      const drifts: MissionDrift[] = []
      const activeArcs = allArcs.filter(a => a.status === 'active')

      for (const arc of activeArcs) {
        // Gradual drift: trajectory diverged significantly from origin->destination line
        if (arc.events.length >= 3 && arc.trajectory !== arc.origin && arc.trajectory !== arc.destination) {
          const originWords = new Set(arc.origin.toLowerCase().split(/\s+/))
          const destWords = new Set(arc.destination.toLowerCase().split(/\s+/))
          const trajWords = arc.trajectory.toLowerCase().split(/\s+/)
          const relevantWords = trajWords.filter(w => originWords.has(w) || destWords.has(w))
          const relevance = trajWords.length > 0 ? relevantWords.length / trajWords.length : 0

          if (relevance < driftSensitivity) {
            drifts.push({
              kind: 'gradual',
              arcId: arc.id,
              description: `Arc '${arc.name}' trajectory '${arc.trajectory}' has drifted from origin '${arc.origin}' toward '${arc.destination}'`,
              severity: relevance < 0.2 ? 'high' : relevance < 0.4 ? 'medium' : 'low',
              eventCount: arc.events.length,
            })
          }
        }

        // Shift events on an arc may indicate sudden drift
        const arcEventObjects = allEvents.filter(e => arc.events.includes(e.id))
        const shifts = arcEventObjects.filter(e => e.kind === 'shift')
        if (shifts.length > 0) {
          drifts.push({
            kind: 'sudden',
            arcId: arc.id,
            description: `Arc '${arc.name}' experienced ${shifts.length} shift event(s)`,
            severity: shifts.length >= 2 ? 'high' : 'medium',
            triggerEvent: shifts[shifts.length - 1].id,
          })
        }

        // Scope drift: many events but low progress
        if (arc.events.length >= 4 && arc.progress < 0.3) {
          drifts.push({
            kind: 'scope',
            arcId: arc.id,
            description: `Arc '${arc.name}' has ${arc.events.length} events but only ${Math.round(arc.progress * 100)}% progress`,
            severity: 'medium',
            originalScope: arc.origin,
            currentScope: arc.trajectory,
          })
        }
      }

      for (const drift of drifts) {
        allDrifts.push(drift)
        emit('drift:detected', { drift })
      }

      return drifts
    },

    generateReport(title: string, start: number, end: number): MeaningReport {
      if (!title || title.length === 0) {
        throw new Error('Report title must be a non-empty string')
      }
      if (start >= end) {
        throw new Error('Report start must be before end')
      }

      const periodEvents = allEvents.filter(e => e.timestamp >= start && e.timestamp <= end)
      const periodChapters = allChapters.filter(c => c.startTime >= start && c.endTime <= end)
      const activeArcs = allArcs.filter(a => a.status === 'active' || a.status === 'completed')
      const coherenceScore = computeCoherence(periodEvents, activeArcs)

      const insights: string[] = []

      const milestones = periodEvents.filter(e => e.kind === 'milestone')
      if (milestones.length > 0) {
        insights.push(`${milestones.length} milestone(s) achieved in period`)
      }

      const incidents = periodEvents.filter(e => e.kind === 'incident')
      const unresolvedIncidents = incidents.filter(e => e.kind === 'incident' && !e.resolved)
      if (unresolvedIncidents.length > 0) {
        insights.push(`${unresolvedIncidents.length} unresolved incident(s) require attention`)
      }

      const completedArcs = allArcs.filter(a => a.status === 'completed')
      if (completedArcs.length > 0) {
        insights.push(`${completedArcs.length} narrative arc(s) completed`)
      }

      if (allDrifts.length > 0) {
        insights.push(`${allDrifts.length} drift(s) detected -- review mission alignment`)
      }

      if (insights.length === 0) {
        insights.push('System is operating within expected narrative bounds')
      }

      const valueAssessment = coherenceScore >= 0.7
        ? 'High value delivery: system narrative is coherent and progressing'
        : coherenceScore >= 0.4
        ? 'Moderate value delivery: some narrative fragmentation detected'
        : 'Low value delivery: significant narrative fragmentation, recommend review'

      const report: MeaningReport = {
        id: nextReportId(),
        timestamp: Date.now(),
        title,
        period: { start, end },
        chaptersReviewed: periodChapters.length,
        arcsTracked: activeArcs.length,
        driftsDetected: allDrifts.length,
        valueAssessment,
        coherenceScore,
        insights,
      }

      allReports.push(report)
      emit('report:generated', { report })
      return report
    },

    events(): readonly ChronicleEvent[] {
      return [...allEvents]
    },

    chapters(): readonly Chapter[] {
      return [...allChapters]
    },

    arcs(): readonly NarrativeArc[] {
      return [...allArcs]
    },

    status(): NarrativeStatus {
      return {
        eventsChronicled: allEvents.length,
        chaptersFormed: allChapters.length,
        arcsTracked: allArcs.length,
        driftsDetected: allDrifts.length,
        reportsGenerated: allReports.length,
      }
    },

    on<E extends NarrativeEventName>(event: E, fn: (data: NarrativeEventMap[E]) => void): Unsubscribe {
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
      allEvents.length = 0
      allChapters.length = 0
      allArcs.length = 0
      allDrifts.length = 0
      allReports.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
