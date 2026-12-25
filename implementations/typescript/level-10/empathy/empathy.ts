/**
 * empathy: level 10 primitive.
 *
 * A model of each user, built from what the user was seen to do and from nothing else. The engine
 * observes interactions (queries, navigations, errors, feedback), keeps the newest of each user,
 * and from those works out a profile (expertise, preferences, goals, frustrations), the needs the
 * profile points to, most certain first, and one recommendation for each of the most certain needs.
 *
 * One design in TypeScript, Python and Go since 7 Dec 2026 (specs/level-10/empathy/SPEC.md). The
 * rules are proved in Lean on a model (proofs/lean/Uncode/Level10.lean, `empathy_*`).
 *
 * Imports no other brick.
 */

// ---- Types ----------------------------------------------------------------

/** Expertise levels, lowest first. */
export type ExpertiseLevel = 'novice' | 'intermediate' | 'advanced' | 'expert'

export type Complexity = 'simple' | 'moderate' | 'complex'
export type Sentiment = 'positive' | 'neutral' | 'negative'
export type Severity = 'low' | 'medium' | 'high'
export type Priority = 'low' | 'medium' | 'high' | 'critical'

/** What a user was seen to do. */
export type Interaction =
  | QueryInteraction
  | NavigationInteraction
  | ErrorInteraction
  | FeedbackInteraction

export interface QueryInteraction {
  readonly kind: 'query'
  readonly userId: string
  readonly timestamp: number
  readonly content: string
  readonly complexity: Complexity
}

export interface NavigationInteraction {
  readonly kind: 'navigation'
  readonly userId: string
  readonly timestamp: number
  readonly from: string
  readonly to: string
  readonly duration: number
}

export interface ErrorInteraction {
  readonly kind: 'error'
  readonly userId: string
  readonly timestamp: number
  readonly errorType: string
  readonly context: string
  readonly recovered: boolean
}

export interface FeedbackInteraction {
  readonly kind: 'feedback'
  readonly userId: string
  readonly timestamp: number
  readonly sentiment: Sentiment
  readonly content: string
}

/** A preference read from the interactions. */
export interface UserPreference {
  readonly category: 'navigation' | 'query-complexity'
  readonly value: string
  readonly confidence: number
  readonly observedCount: number
}

/** A goal read from the interactions. */
export interface UserGoal {
  readonly id: string
  readonly description: string
  readonly progress: number
  readonly relatedInteractions: number
}

/** A frustration read from repeated errors or negative feedback. */
export interface UserFrustration {
  readonly id: string
  readonly description: string
  readonly severity: Severity
  readonly occurrences: number
  readonly lastSeen: number
}

/** The profile of a user: what the kept interactions say and nothing more. */
export interface UserProfile {
  readonly userId: string
  readonly expertise: ExpertiseLevel
  readonly preferences: readonly UserPreference[]
  readonly goals: readonly UserGoal[]
  readonly frustrations: readonly UserFrustration[]
  readonly interactionCount: number
  readonly firstSeen: number
  readonly lastSeen: number
}

/** A need the profile points to. */
export interface AnticipatedNeed {
  readonly kind: 'guidance' | 'recovery' | 'advanced' | 'simplification'
  readonly userId: string
  readonly area: string
  readonly confidence: number
  readonly reason: string
}

/** One recommendation, made from one need. */
export interface AdaptationRecommendation {
  readonly id: string
  readonly userId: string
  readonly title: string
  readonly description: string
  readonly priority: Priority
  readonly need: AnticipatedNeed
}

export interface EmpathyStatus {
  readonly usersTracked: number
  readonly totalInteractions: number
  readonly profilesBuilt: number
  readonly needsAnticipated: number
  readonly recommendationsGenerated: number
}

export interface EmpathyEventMap {
  'interaction:observed': { interaction: Interaction }
  'profile:updated': { profile: UserProfile }
  'need:anticipated': { need: AnticipatedNeed }
  'recommendation:generated': { recommendation: AdaptationRecommendation }
}

type EmpathyEventName = keyof EmpathyEventMap
type Unsubscribe = () => void

export interface EmpathyConfig {
  /** The fewest kept interactions a user needs to have a profile. Default 3. */
  readonly profileThreshold?: number
  /** The most recommendations of one call. Default 10. */
  readonly maxRecommendations?: number
  /** How many interactions are kept for each user, the newest. Default 200. */
  readonly profileDepth?: number
}

export interface Empathy {
  /** Record one interaction. Throws on one that is not well formed; nothing is kept of it. */
  observe(interaction: Interaction): void
  /** The profile of a user. Throws when the user has fewer kept interactions than the threshold. */
  buildProfile(userId: string): UserProfile
  /** The needs of a user, most certain first. Throws when the user has no profile. */
  anticipateNeeds(userId: string): readonly AnticipatedNeed[]
  /** One recommendation for each of the most certain needs. Throws when the user has no profile. */
  generateRecommendations(userId: string): readonly AdaptationRecommendation[]
  /** The profile of a user, or null when the user has none. */
  profile(userId: string): UserProfile | null
  /** The kept interactions of a user, oldest first. */
  interactions(userId: string): readonly Interaction[]
  /** Every profile, the user seen last first. */
  profiles(): readonly UserProfile[]
  status(): EmpathyStatus
  on<E extends EmpathyEventName>(event: E, fn: (data: EmpathyEventMap[E]) => void): Unsubscribe
  /** Forget everything. The engine can be used again. */
  destroy(): void
}

// ---- Pure helpers ---------------------------------------------------------

export const DEFAULT_PROFILE_THRESHOLD = 3
export const DEFAULT_MAX_RECOMMENDATIONS = 10
export const DEFAULT_PROFILE_DEPTH = 200

const KINDS = ['query', 'navigation', 'error', 'feedback']
const COMPLEXITIES = ['simple', 'moderate', 'complex']
const SENTIMENTS = ['positive', 'neutral', 'negative']

/** Not a text, or nothing but spaces, tabs and line ends. */
const blank = (text: unknown): boolean => typeof text !== 'string' || /^[ \t\n\r]*$/.test(text)

/** A whole number of at least 1, or the fallback. */
const atLeastOne = (x: unknown, fallback: number): number =>
  typeof x === 'number' && Number.isInteger(x) && x >= 1 ? x : fallback

/** Why an interaction cannot be observed, or null when it can. */
export const refusal = (i: unknown): string | null => {
  if (i === null || typeof i !== 'object') return 'Interaction must be an object'
  const x = i as Record<string, unknown>
  if (blank(x.userId)) return 'Interaction must have a non-empty userId'
  if (typeof x.kind !== 'string' || !KINDS.includes(x.kind)) return 'Interaction kind must be query, navigation, error or feedback'
  if (typeof x.timestamp !== 'number' || !Number.isFinite(x.timestamp)) return 'Interaction timestamp must be a finite number'
  if (x.kind === 'query' && (typeof x.complexity !== 'string' || !COMPLEXITIES.includes(x.complexity))) {
    return 'Query complexity must be simple, moderate or complex'
  }
  if (x.kind === 'feedback' && (typeof x.sentiment !== 'string' || !SENTIMENTS.includes(x.sentiment))) {
    return 'Feedback sentiment must be positive, neutral or negative'
  }
  return null
}

/** The different texts of a list, in the order they first come, each with how often it comes. */
const tally = (xs: readonly string[]): Array<[string, number]> => {
  const counts = new Map<string, number>()
  for (const x of xs) counts.set(x, (counts.get(x) ?? 0) + 1)
  return [...counts]
}

const queriesOf = (ints: readonly Interaction[]): QueryInteraction[] =>
  ints.filter((i): i is QueryInteraction => i.kind === 'query')
const navsOf = (ints: readonly Interaction[]): NavigationInteraction[] =>
  ints.filter((i): i is NavigationInteraction => i.kind === 'navigation')
const errorsOf = (ints: readonly Interaction[]): ErrorInteraction[] =>
  ints.filter((i): i is ErrorInteraction => i.kind === 'error')

/**
 * The expertise the interactions show. Whole numbers only, so that every language draws the line
 * at the same place: errors are under a tenth of all when `errors * 10 < all`.
 * Without a complex query nobody is advanced or expert: there is nothing to show it.
 */
export const inferExpertise = (ints: readonly Interaction[]): ExpertiseLevel => {
  const queries = queriesOf(ints)
  const complex = queries.filter(q => q.complexity === 'complex').length
  const simple = queries.filter(q => q.complexity === 'simple').length
  const errors = errorsOf(ints).length
  const all = ints.length
  if (complex > simple && errors * 10 < all) return 'expert'
  if (complex >= simple && complex > 0 && errors * 5 < all) return 'advanced'
  if (errors * 5 > all * 2) return 'novice'
  return 'intermediate'
}

/** A destination gone to at least twice is a preference; so is the complexity asked most often. */
export const extractPreferences = (ints: readonly Interaction[]): UserPreference[] => {
  const preferences: UserPreference[] = []
  const navs = navsOf(ints)
  for (const [dest, count] of tally(navs.map(n => n.to))) {
    if (count >= 2) {
      preferences.push({ category: 'navigation', value: dest, confidence: count / navs.length, observedCount: count })
    }
  }
  const queries = queriesOf(ints)
  let best: [string, number] | null = null
  for (const entry of tally(queries.map(q => q.complexity))) {
    // the first seen among equals
    if (best === null || entry[1] > best[1]) best = entry
  }
  if (best !== null) {
    preferences.push({ category: 'query-complexity', value: best[0], confidence: best[1] / queries.length, observedCount: best[1] })
  }
  return preferences
}

/** Three different destinations make an exploring goal; two complex queries make a learning goal. */
export const inferGoals = (ints: readonly Interaction[]): UserGoal[] => {
  const goals: UserGoal[] = []
  const navs = navsOf(ints)
  const destinations = tally(navs.map(n => n.to)).map(([d]) => d)
  if (destinations.length >= 3) {
    goals.push({
      id: 'goal:explore',
      description: `Exploring multiple areas: ${destinations.slice(0, 3).join(', ')}`,
      progress: Math.min(destinations.length, 5) / 5,
      relatedInteractions: navs.length,
    })
  }
  const complex = queriesOf(ints).filter(q => q.complexity === 'complex').length
  if (complex >= 2) {
    goals.push({
      id: 'goal:learn',
      description: 'Deepening understanding through complex queries',
      progress: Math.min(complex, 5) / 5,
      relatedInteractions: complex,
    })
  }
  return goals
}

const latest = (xs: readonly { timestamp: number }[]): number =>
  xs.reduce((m, x) => (x.timestamp > m ? x.timestamp : m), xs[0].timestamp)
const earliest = (xs: readonly { timestamp: number }[]): number =>
  xs.reduce((m, x) => (x.timestamp < m ? x.timestamp : m), xs[0].timestamp)

/** An error type seen at least twice is a frustration; so is any negative feedback. */
export const detectFrustrations = (ints: readonly Interaction[]): UserFrustration[] => {
  const frustrations: UserFrustration[] = []
  const errors = errorsOf(ints)
  for (const [type, n] of tally(errors.map(e => e.errorType))) {
    if (n >= 2) {
      frustrations.push({
        id: `frustration:error:${type}`,
        description: `Repeated ${type} errors (${n} occurrences)`,
        severity: n >= 4 ? 'high' : n >= 3 ? 'medium' : 'low',
        occurrences: n,
        lastSeen: latest(errors.filter(e => e.errorType === type)),
      })
    }
  }
  const negative = ints.filter((i): i is FeedbackInteraction => i.kind === 'feedback' && i.sentiment === 'negative')
  if (negative.length >= 1) {
    frustrations.push({
      id: 'frustration:feedback',
      description: `Negative feedback: ${negative[0].content}`,
      severity: negative.length >= 3 ? 'high' : negative.length >= 2 ? 'medium' : 'low',
      occurrences: negative.length,
      lastSeen: latest(negative),
    })
  }
  return frustrations
}

/** The profile of a user from the kept interactions, which must not be empty. */
export const profileOf = (userId: string, ints: readonly Interaction[]): UserProfile => ({
  userId,
  expertise: inferExpertise(ints),
  preferences: extractPreferences(ints),
  goals: inferGoals(ints),
  frustrations: detectFrustrations(ints),
  interactionCount: ints.length,
  firstSeen: earliest(ints),
  lastSeen: latest(ints),
})

/** The needs the interactions point to, most certain first; equals in the order they are found. */
export const needsOf = (userId: string, ints: readonly Interaction[]): AnticipatedNeed[] => {
  const expertise = inferExpertise(ints)
  const needs: AnticipatedNeed[] = []
  if (expertise === 'novice') {
    needs.push({
      kind: 'guidance', userId, area: 'general', confidence: 0.9,
      reason: 'User expertise level is novice, likely needs step-by-step guidance',
    })
  }
  for (const f of detectFrustrations(ints)) {
    if (f.severity !== 'low') {
      needs.push({
        kind: 'recovery', userId, area: f.description, confidence: f.severity === 'high' ? 0.9 : 0.7,
        reason: `User frustrated by: ${f.description}`,
      })
    }
  }
  const queries = queriesOf(ints)
  if ((expertise === 'expert' || expertise === 'advanced') && queries.filter(q => q.complexity === 'complex').length >= 2) {
    needs.push({
      kind: 'advanced', userId, area: 'complex-queries', confidence: 0.8,
      reason: 'User frequently makes complex queries, may benefit from advanced tools',
    })
  }
  if (expertise === 'intermediate' && queries.filter(q => q.complexity === 'simple').length >= 3) {
    needs.push({
      kind: 'simplification', userId, area: 'interface', confidence: 0.6,
      reason: 'User makes many simple queries despite intermediate expertise',
    })
  }
  // Array.prototype.sort is stable: equals stay in the order found
  return needs.sort((a, b) => b.confidence - a.confidence)
}

/** The priority of a need of that confidence. */
export const priorityOf = (confidence: number): Priority =>
  confidence >= 0.9 ? 'critical' : confidence >= 0.7 ? 'high' : confidence >= 0.5 ? 'medium' : 'low'

const TITLES: Record<AnticipatedNeed['kind'], string> = {
  guidance: 'Provide guided onboarding',
  simplification: 'Simplify interface for user',
  advanced: 'Unlock advanced features',
  recovery: 'Address user frustration',
}

// ---- Implementation -------------------------------------------------------

/** Create an empathy engine. */
export const createEmpathy = (config: EmpathyConfig = {}): Empathy => {
  const cfg = config === null || typeof config !== 'object' ? {} : config
  const profileThreshold = atLeastOne(cfg.profileThreshold, DEFAULT_PROFILE_THRESHOLD)
  const maxRecommendations = atLeastOne(cfg.maxRecommendations, DEFAULT_MAX_RECOMMENDATIONS)
  const profileDepth = atLeastOne(cfg.profileDepth, DEFAULT_PROFILE_DEPTH)

  // users in the order they were first seen; a Map keeps that order
  const userInteractions = new Map<string, Interaction[]>()
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()
  let needsAnticipated = 0
  let recommendationsGenerated = 0

  const emit = <E extends EmpathyEventName>(event: E, data: EmpathyEventMap[E]): void => {
    const handlers = eventHandlers.get(event)
    if (handlers) {
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make the
      // next one skipped.
      for (const h of [...handlers]) {
        try { Promise.resolve(h(data)).catch(() => {}) } catch { /* dropped, as the emitter does without onError, an async listener's error too */ }
      }
    }
  }

  /** The kept interactions of a user who has a profile; throws otherwise. */
  const profiled = (userId: string): Interaction[] => {
    const ints = userInteractions.get(userId)
    if (!ints || ints.length === 0) {
      throw new Error(`No interactions observed for user '${userId}'`)
    }
    if (ints.length < profileThreshold) {
      throw new Error(`Not enough interactions for user '${userId}' (need ${profileThreshold}, have ${ints.length})`)
    }
    return ints
  }

  const needsFor = (userId: string): AnticipatedNeed[] => {
    const needs = needsOf(userId, profiled(userId))
    needsAnticipated += needs.length
    for (const need of needs) emit('need:anticipated', { need })
    return needs
  }

  return {
    observe(interaction: Interaction): void {
      const why = refusal(interaction)
      if (why !== null) throw new Error(why)
      // a copy: what the caller does with its object afterwards changes nothing here
      const kept: Interaction = { ...interaction }
      let list = userInteractions.get(kept.userId)
      if (!list) {
        list = []
        userInteractions.set(kept.userId, list)
      }
      list.push(kept)
      if (list.length > profileDepth) list.splice(0, list.length - profileDepth)
      emit('interaction:observed', { interaction: { ...kept } })
      if (list.length >= profileThreshold) {
        emit('profile:updated', { profile: profileOf(kept.userId, list) })
      }
    },

    buildProfile(userId: string): UserProfile {
      return profileOf(userId, profiled(userId))
    },

    anticipateNeeds(userId: string): readonly AnticipatedNeed[] {
      return needsFor(userId)
    },

    generateRecommendations(userId: string): readonly AdaptationRecommendation[] {
      const recs: AdaptationRecommendation[] = needsFor(userId).slice(0, maxRecommendations).map(need => ({
        id: `rec-${++recommendationsGenerated}`,
        userId,
        title: TITLES[need.kind],
        description: need.reason,
        priority: priorityOf(need.confidence),
        need,
      }))
      for (const rec of recs) emit('recommendation:generated', { recommendation: rec })
      return recs
    },

    profile(userId: string): UserProfile | null {
      const ints = userInteractions.get(userId)
      return ints && ints.length >= profileThreshold ? profileOf(userId, ints) : null
    },

    interactions(userId: string): readonly Interaction[] {
      return (userInteractions.get(userId) ?? []).map(i => ({ ...i }))
    },

    profiles(): readonly UserProfile[] {
      const all: UserProfile[] = []
      for (const [userId, ints] of userInteractions) {
        if (ints.length >= profileThreshold) all.push(profileOf(userId, ints))
      }
      // stable: users seen last at the same time stay in the order they were first seen
      return all.sort((a, b) => b.lastSeen - a.lastSeen)
    },

    status(): EmpathyStatus {
      let total = 0
      let built = 0
      for (const [, list] of userInteractions) {
        total += list.length
        if (list.length >= profileThreshold) built++
      }
      return {
        usersTracked: userInteractions.size,
        totalInteractions: total,
        profilesBuilt: built,
        needsAnticipated,
        recommendationsGenerated,
      }
    },

    on<E extends EmpathyEventName>(event: E, fn: (data: EmpathyEventMap[E]) => void): Unsubscribe {
      if (!eventHandlers.has(event)) {
        eventHandlers.set(event, [])
      }
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes
      // it and no other, and a second call does nothing.
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      eventHandlers.get(event)!.push(entry)
      return () => {
        const handlers = eventHandlers.get(event)
        const idx = handlers ? handlers.indexOf(entry) : -1
        if (idx !== -1) handlers!.splice(idx, 1)
      }
    },

    destroy(): void {
      userInteractions.clear()
      eventHandlers.clear()
      needsAnticipated = 0
      recommendationsGenerated = 0
    },
  }
}
