/**
 * narrative --- Level 10 Primitive
 *
 * Keeps the story of a system: the events chronicled, the chapters they fall into, the arcs that
 * say where the system came from, where it is heading and where it means to go, the arcs whose
 * heading has left their mission (drift), and a report of how much of a period fits an arc.
 *
 * Rewritten 7 Dec 2026 to the one design of the three languages
 * (specs/level-10/narrative/SPEC.md). This file had the shape that is now common. What changed
 * here: the chapters were cut every ten events and are now cut where a shift event comes; they
 * went stale after a chronicle and got new ids on every call; a drift was counted again on every
 * detectDrift; an event could be put on an arc twice; the words of a heading were cut at spaces
 * only, so `Fast, reliable database.` shared nothing with `fast reliable database`; a report of an
 * empty period said `High value delivery`; and the progress of an arc, a number that rose with
 * every call and measured nothing, is gone with the scope drift made from it.
 *
 * The rules are proved in Lean on a small model (proofs/lean/Uncode/Level10.lean, `narrative_*`).
 * This code is tested against them and compared with the Lean definitions; it is not proved.
 */

// ---- Types ----------------------------------------------------------------

export const EVENT_KINDS = ['milestone', 'incident', 'shift', 'discovery'] as const

export const DEFAULT_CHAPTER_MIN_EVENTS = 10

export const DEFAULT_DRIFT_THRESHOLD = 0.3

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
  readonly description?: string
  readonly significance?: 'minor' | 'moderate' | 'major'
}

export interface IncidentEvent {
  readonly kind: 'incident'
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly description?: string
  readonly severity?: 'low' | 'medium' | 'high' | 'critical'
  /** An incident counts as unresolved unless this is true. */
  readonly resolved?: boolean
}

/** A shift says that the story turns to something else. It is where a chapter can end. */
export interface ShiftEvent {
  readonly kind: 'shift'
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly description?: string
  readonly from?: string
  readonly to?: string
}

export interface DiscoveryEvent {
  readonly kind: 'discovery'
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly description?: string
  readonly impact?: 'low' | 'medium' | 'high'
}

/** A stretch of the story between two shifts. */
export interface Chapter {
  /** `ch-1`, `ch-2`, ... by its place. */
  readonly id: string
  readonly title: string
  readonly startTime: number
  readonly endTime: number
  readonly events: readonly ChronicleEvent[]
  readonly summary: string
  readonly theme: string
  /** True for the last chapter: the next event joins it or follows it. */
  readonly open: boolean
}

/** One event put on an arc, and where the arc was heading after it. */
export interface ArcStep {
  readonly eventId: string
  readonly trajectory: string
}

/** An arc: where it started, where it is heading now, and where it means to go. */
export interface NarrativeArc {
  readonly id: string
  readonly name: string
  readonly origin: string
  /** The heading given with the last event, or the origin when there is none. */
  readonly trajectory: string
  readonly destination: string
  readonly events: readonly string[]
  readonly steps: readonly ArcStep[]
  readonly status: 'active' | 'completed' | 'abandoned'
  /** The share of the words of the trajectory that are words of the origin or the destination. */
  readonly coherence: number
}

/** An active arc whose heading has left its mission. */
export interface MissionDrift {
  readonly arcId: string
  readonly description: string
  /** The share of the words of the trajectory that are not words of the origin or the destination. */
  readonly deviation: number
  readonly severity: 'low' | 'medium' | 'high'
  /** Those words: what the arc is drifting toward. */
  readonly direction: readonly string[]
  /** The events of the last unbroken run of steps that deviate: since when the arc is off its mission. */
  readonly causes: readonly string[]
}

/** How much of a period fits an arc. */
export interface MeaningReport {
  readonly id: string
  readonly timestamp: number
  readonly title: string
  readonly period: { readonly start: number; readonly end: number }
  readonly eventsReviewed: number
  readonly chaptersReviewed: number
  readonly arcsTracked: number
  readonly driftsDetected: number
  /** 'unknown' when the period has no event. */
  readonly value: 'high' | 'moderate' | 'low' | 'unknown'
  readonly valueAssessment: string
  /** The share of the events of the period that are on an arc not abandoned; 0 with no event. */
  readonly coherenceScore: number
  /** The events of the period that are on no such arc. */
  readonly unaligned: readonly string[]
  readonly insights: readonly string[]
}

/** Counts of what the narrative holds. */
export interface NarrativeStatus {
  readonly eventsChronicled: number
  readonly chaptersFormed: number
  readonly arcsTracked: number
  readonly arcsDrifting: number
  readonly reportsGenerated: number
}

export interface NarrativeEventMap {
  'event:chronicled': { event: ChronicleEvent }
  'chapter:formed': { chapter: Chapter }
  'arc:updated': { arc: NarrativeArc }
  'drift:detected': { drift: MissionDrift }
  'report:generated': { report: MeaningReport }
}

type NarrativeEventName = keyof NarrativeEventMap
type Unsubscribe = () => void

export interface NarrativeConfig {
  /** A shift ends a chapter only when the chapter has at least this many events. Default 10. */
  readonly chapterMinEvents?: number
  /** An arc drifts when its deviation is above this, 0 to 1. Default 0.3. */
  readonly driftThreshold?: number
}

export interface Narrative {
  /** Record an event. Refuses an empty id or title, an unknown kind, a time that is not a number, and an id already there. */
  chronicle(event: ChronicleEvent): void
  /** The chapters as they are now, and `chapter:formed` for each. */
  formChapters(): readonly Chapter[]
  /** Start an arc. Refuses an empty name, origin or destination. */
  trackArc(name: string, origin: string, destination: string): NarrativeArc
  /** Put an event on an active arc, with where the arc is heading now. */
  advanceArc(arcId: string, eventId: string, trajectory: string): NarrativeArc
  /** Close an active arc as completed. */
  completeArc(arcId: string): NarrativeArc
  /** Close an active arc as abandoned. */
  abandonArc(arcId: string): NarrativeArc
  /** The active arcs that drift now, and `drift:detected` for each. */
  detectDrift(): readonly MissionDrift[]
  /** Report on the events from `start` to `end`, both counted. */
  generateReport(title: string, start: number, end: number): MeaningReport
  /** The events, in the order they were chronicled. */
  events(): readonly ChronicleEvent[]
  /** The chapters as they are now, the oldest first. */
  chapters(): readonly Chapter[]
  arcs(): readonly NarrativeArc[]
  status(): NarrativeStatus
  on<E extends NarrativeEventName>(event: E, fn: (data: NarrativeEventMap[E]) => void): Unsubscribe
  /** Forget everything. The narrative can be used again. */
  destroy(): void
}

// ---- Pure helpers ---------------------------------------------------------

const blank = (text: unknown): boolean => typeof text !== 'string' || /^[ \t\n\r]*$/.test(text)

/** The text with the letters A to Z made small. No other letter is changed. */
const fold = (text: string): string => text.replace(/[A-Z]/g, (ch) => String.fromCharCode(ch.charCodeAt(0) + 32))

/**
 * The different words of a text, in the order they first come: letters A to Z are made small, and
 * every other character below U+0080 that is not a letter or a digit ends a word. The rule of the
 * transcender (level 9).
 */
export const tokens = (text: string): string[] => {
  const out: string[] = []
  for (const w of fold(text).split(/[\u0000-/:-`{-\u007f]+/)) {
    if (w !== '' && !out.includes(w)) out.push(w)
  }
  return out
}

/** The words of `trajectory` that are neither of `origin` nor of `destination`. */
export const strayWords = (origin: string, destination: string, trajectory: string): string[] => {
  const mission = [...tokens(origin), ...tokens(destination)]
  return tokens(trajectory).filter((w) => !mission.includes(w))
}

/** The share of the words of `trajectory` that are stray, 0 to 1; 0 when it has no word. */
export const deviation = (origin: string, destination: string, trajectory: string): number => {
  const total = tokens(trajectory).length
  return total === 0 ? 0 : strayWords(origin, destination, trajectory).length / total
}

/** The events in the order of their time; those of the same time in the order given. */
export const byTime = (events: readonly ChronicleEvent[]): ChronicleEvent[] =>
  events.map((e, i) => ({ e, i })).sort((a, b) => a.e.timestamp - b.e.timestamp || a.i - b.i).map((x) => x.e)

/**
 * The events, already in the order of their time, cut into chapters: a shift event starts a new
 * chapter when the chapter before it has at least `minEvents` events, and joins it otherwise.
 */
export const splitChapters = (sorted: readonly ChronicleEvent[], minEvents: number): ChronicleEvent[][] => {
  const out: ChronicleEvent[][] = []
  let current: ChronicleEvent[] = []
  for (const e of sorted) {
    if (e.kind === 'shift' && current.length > 0 && current.length >= minEvents) {
      out.push(current)
      current = []
    }
    current.push(e)
  }
  if (current.length > 0) out.push(current)
  return out
}

const THEMES: Record<string, string> = {
  milestone: 'Progress and Achievement',
  incident: 'Challenges and Resolution',
  shift: 'Transition and Change',
  discovery: 'Exploration and Learning',
}

/** The theme of the kind most events have; among equals, the kind that comes first in the chapter. */
const deriveTheme = (events: readonly ChronicleEvent[]): string => {
  let dominant = ''
  let most = 0
  for (const e of events) {
    const count = events.filter((x) => x.kind === e.kind).length
    if (count > most) {
      dominant = e.kind
      most = count
    }
  }
  return THEMES[dominant] ?? 'Diverse Activity'
}

const summarizeChapter = (events: readonly ChronicleEvent[]): string => {
  const count = (kind: string): number => events.filter((e) => e.kind === kind).length
  const parts: string[] = []
  if (count('milestone') > 0) parts.push(`${count('milestone')} milestone(s)`)
  if (count('incident') > 0) parts.push(`${count('incident')} incident(s)`)
  if (count('shift') > 0) parts.push(`${count('shift')} shift(s)`)
  if (count('discovery') > 0) parts.push(`${count('discovery')} discovery(ies)`)
  return `${events.length} events chronicled: ${parts.join(', ')}.`
}

const minEventsOf = (value: unknown): number =>
  typeof value === 'number' && Number.isInteger(value) && value >= 1 ? value : DEFAULT_CHAPTER_MIN_EVENTS

const thresholdOf = (value: unknown): number =>
  typeof value === 'number' && value >= 0 && value <= 1 ? value : DEFAULT_DRIFT_THRESHOLD

const severityOf = (dev: number): 'low' | 'medium' | 'high' => (dev > 0.8 ? 'high' : dev > 0.6 ? 'medium' : 'low')

// ---- Implementation -------------------------------------------------------

interface ArcRecord {
  id: string
  name: string
  origin: string
  destination: string
  steps: ArcStep[]
  status: 'active' | 'completed' | 'abandoned'
}

/** Create a narrative. */
export const createNarrative = (config: NarrativeConfig = {}): Narrative => {
  const minEvents = minEventsOf(config?.chapterMinEvents)
  const threshold = thresholdOf(config?.driftThreshold)

  let allEvents: ChronicleEvent[] = []
  let allArcs: ArcRecord[] = []
  let reportCount = 0
  // The numbers of the arcs and reports go on after destroy(), so that an id is never given twice.
  let arcCounter = 0
  let reportCounter = 0
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends NarrativeEventName>(event: E, data: NarrativeEventMap[E]): void => {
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

  const trajectoryOf = (a: ArcRecord): string => (a.steps.length === 0 ? a.origin : a.steps[a.steps.length - 1].trajectory)

  const view = (a: ArcRecord): NarrativeArc => {
    const trajectory = trajectoryOf(a)
    const total = tokens(trajectory).length
    return {
      id: a.id,
      name: a.name,
      origin: a.origin,
      trajectory,
      destination: a.destination,
      events: a.steps.map((s) => s.eventId),
      steps: [...a.steps],
      status: a.status,
      coherence: total === 0 ? 1 : (total - strayWords(a.origin, a.destination, trajectory).length) / total,
    }
  }

  const currentChapters = (): Chapter[] => {
    const groups = splitChapters(byTime(allEvents), minEvents)
    return groups.map((group, i) => ({
      id: `ch-${i + 1}`,
      title: `Chapter ${i + 1}`,
      startTime: group[0].timestamp,
      endTime: group[group.length - 1].timestamp,
      events: group,
      summary: summarizeChapter(group),
      theme: deriveTheme(group),
      open: i === groups.length - 1,
    }))
  }

  const currentDrifts = (): MissionDrift[] => {
    const drifts: MissionDrift[] = []
    for (const a of allArcs) {
      if (a.status !== 'active') continue
      const trajectory = trajectoryOf(a)
      const dev = deviation(a.origin, a.destination, trajectory)
      if (!(dev > threshold)) continue
      let from = a.steps.length
      while (from > 0 && deviation(a.origin, a.destination, a.steps[from - 1].trajectory) > threshold) from--
      const direction = strayWords(a.origin, a.destination, trajectory)
      drifts.push({
        arcId: a.id,
        description: `Arc '${a.name}' is heading to '${trajectory}', away from '${a.destination}': ${direction.length} of its ${tokens(trajectory).length} word(s) are not of its mission`,
        deviation: dev,
        severity: severityOf(dev),
        direction,
        causes: a.steps.slice(from).map((s) => s.eventId),
      })
    }
    return drifts
  }

  const find = (arcId: string): ArcRecord => {
    const arc = allArcs.find((a) => a.id === arcId)
    if (!arc) throw new Error(`Arc '${arcId}' not found`)
    return arc
  }

  const active = (arcId: string): ArcRecord => {
    const arc = find(arcId)
    if (arc.status !== 'active') throw new Error(`Arc '${arcId}' is not active (status: ${arc.status})`)
    return arc
  }

  const close = (arcId: string, status: 'completed' | 'abandoned'): NarrativeArc => {
    const arc = active(arcId)
    arc.status = status
    const updated = view(arc)
    emit('arc:updated', { arc: updated })
    return updated
  }

  const instance: Narrative = {
    chronicle(event: ChronicleEvent): void {
      if (event === null || typeof event !== 'object') throw new Error('Event must be an object')
      if (blank(event.id)) throw new Error('Event must have a non-empty id')
      if (blank(event.title)) throw new Error('Event must have a non-empty title')
      if (!(EVENT_KINDS as readonly string[]).includes(event.kind)) throw new Error(`Event kind '${String(event.kind)}' is not known`)
      if (typeof event.timestamp !== 'number' || !Number.isFinite(event.timestamp)) throw new Error('Event must have a timestamp that is a number')
      if (allEvents.some((e) => e.id === event.id)) throw new Error(`Event with id '${event.id}' already chronicled`)
      // A copy that cannot be changed: what the caller does to its own object afterwards changes no history.
      const kept = Object.freeze({ ...event })
      allEvents.push(kept)
      emit('event:chronicled', { event: kept })
    },

    formChapters(): readonly Chapter[] {
      const chapters = currentChapters()
      for (const chapter of chapters) emit('chapter:formed', { chapter })
      return chapters
    },

    trackArc(name: string, origin: string, destination: string): NarrativeArc {
      if (blank(name)) throw new Error('Arc name must be a non-empty string')
      if (blank(origin)) throw new Error('Arc origin must be a non-empty string')
      if (blank(destination)) throw new Error('Arc destination must be a non-empty string')
      const record: ArcRecord = { id: `arc-${++arcCounter}`, name, origin, destination, steps: [], status: 'active' }
      allArcs.push(record)
      const arc = view(record)
      emit('arc:updated', { arc })
      return arc
    },

    advanceArc(arcId: string, eventId: string, trajectory: string): NarrativeArc {
      const arc = active(arcId)
      if (!allEvents.some((e) => e.id === eventId)) throw new Error(`Event '${eventId}' not found in chronicle`)
      if (arc.steps.some((s) => s.eventId === eventId)) throw new Error(`Event '${eventId}' is already on arc '${arcId}'`)
      if (blank(trajectory)) throw new Error('Trajectory must be a non-empty string')
      arc.steps.push({ eventId, trajectory })
      const updated = view(arc)
      emit('arc:updated', { arc: updated })
      return updated
    },

    completeArc(arcId: string): NarrativeArc {
      return close(arcId, 'completed')
    },

    abandonArc(arcId: string): NarrativeArc {
      return close(arcId, 'abandoned')
    },

    detectDrift(): readonly MissionDrift[] {
      const drifts = currentDrifts()
      for (const drift of drifts) emit('drift:detected', { drift })
      return drifts
    },

    generateReport(title: string, start: number, end: number): MeaningReport {
      if (blank(title)) throw new Error('Report title must be a non-empty string')
      if (typeof start !== 'number' || typeof end !== 'number' || !Number.isFinite(start) || !Number.isFinite(end)) {
        throw new Error('Report start and end must be numbers')
      }
      if (start >= end) throw new Error('Report start must be before end')

      const period = allEvents.filter((e) => e.timestamp >= start && e.timestamp <= end)
      const kept = allArcs.filter((a) => a.status !== 'abandoned')
      const onArc = (id: string): boolean => kept.some((a) => a.steps.some((s) => s.eventId === id))
      const unaligned = period.filter((e) => !onArc(e.id)).map((e) => e.id)
      const aligned = period.length - unaligned.length
      const coherenceScore = period.length === 0 ? 0 : aligned / period.length
      const drifts = currentDrifts().length

      const insights: string[] = []
      const milestones = period.filter((e) => e.kind === 'milestone').length
      if (milestones > 0) insights.push(`${milestones} milestone(s) achieved in period`)
      const unresolved = period.filter((e) => e.kind === 'incident' && e.resolved !== true).length
      if (unresolved > 0) insights.push(`${unresolved} unresolved incident(s) require attention`)
      if (unaligned.length > 0) insights.push(`${unaligned.length} event(s) of the period fit no arc`)
      const completed = allArcs.filter((a) => a.status === 'completed').length
      if (completed > 0) insights.push(`${completed} narrative arc(s) completed`)
      if (drifts > 0) insights.push(`${drifts} arc(s) drifting -- review mission alignment`)
      if (period.length === 0) insights.push('Nothing was chronicled in the period')
      if (insights.length === 0) insights.push('System is operating within expected narrative bounds')

      const value = period.length === 0 ? 'unknown' : coherenceScore >= 0.7 ? 'high' : coherenceScore >= 0.4 ? 'moderate' : 'low'
      const valueAssessment = {
        unknown: 'Unknown value: nothing was chronicled in the period',
        high: 'High value delivery: system narrative is coherent and progressing',
        moderate: 'Moderate value delivery: some narrative fragmentation detected',
        low: 'Low value delivery: significant narrative fragmentation, recommend review',
      }[value]

      const report: MeaningReport = {
        id: `rpt-${++reportCounter}`,
        timestamp: Date.now(),
        title,
        period: { start, end },
        eventsReviewed: period.length,
        chaptersReviewed: currentChapters().filter((c) => c.startTime >= start && c.endTime <= end).length,
        arcsTracked: kept.length,
        driftsDetected: drifts,
        value,
        valueAssessment,
        coherenceScore,
        unaligned,
        insights,
      }
      reportCount++
      emit('report:generated', { report })
      return report
    },

    events(): readonly ChronicleEvent[] {
      return [...allEvents]
    },

    chapters(): readonly Chapter[] {
      return currentChapters()
    },

    arcs(): readonly NarrativeArc[] {
      return allArcs.map(view)
    },

    status(): NarrativeStatus {
      return {
        eventsChronicled: allEvents.length,
        chaptersFormed: splitChapters(byTime(allEvents), minEvents).length,
        arcsTracked: allArcs.length,
        arcsDrifting: currentDrifts().length,
        reportsGenerated: reportCount,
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
      allEvents = []
      allArcs = []
      reportCount = 0
      eventHandlers.clear()
    },
  }

  return instance
}
