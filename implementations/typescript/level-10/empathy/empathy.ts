/**
 * empathy --- Level 10 Primitive (Conscience)
 *
 * User modeling engine. Observes interactions, builds user profiles
 * (expertise level, preferences, goals, frustrations), anticipates needs
 * based on patterns, and generates adaptation recommendations.
 *
 * Composes from:
 *   - Level-9 philosopher   (deep questioning of user needs)
 */

// ---- Types ----------------------------------------------------------------

/** Expertise levels for user profiling. */
export type ExpertiseLevel = 'novice' | 'intermediate' | 'advanced' | 'expert'

/** Discriminated union for interaction types. */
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
  readonly complexity: 'simple' | 'moderate' | 'complex'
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
  readonly sentiment: 'positive' | 'neutral' | 'negative'
  readonly content: string
}

/** A user preference inferred from interactions. */
export interface UserPreference {
  readonly category: string
  readonly value: string
  readonly confidence: number
  readonly observedCount: number
}

/** A user goal inferred from interaction patterns. */
export interface UserGoal {
  readonly id: string
  readonly description: string
  readonly progress: number
  readonly relatedInteractions: number
}

/** A user frustration detected from error/feedback patterns. */
export interface UserFrustration {
  readonly id: string
  readonly description: string
  readonly severity: 'low' | 'medium' | 'high'
  readonly occurrences: number
  readonly lastSeen: number
}

/** Full user profile built from observations. */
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

/** Discriminated union for anticipated need types. */
export type AnticipatedNeed =
  | GuidanceNeed
  | SimplificationNeed
  | AdvancedNeed
  | RecoveryNeed

export interface GuidanceNeed {
  readonly kind: 'guidance'
  readonly userId: string
  readonly area: string
  readonly confidence: number
  readonly reason: string
}

export interface SimplificationNeed {
  readonly kind: 'simplification'
  readonly userId: string
  readonly area: string
  readonly confidence: number
  readonly reason: string
}

export interface AdvancedNeed {
  readonly kind: 'advanced'
  readonly userId: string
  readonly area: string
  readonly confidence: number
  readonly reason: string
}

export interface RecoveryNeed {
  readonly kind: 'recovery'
  readonly userId: string
  readonly area: string
  readonly confidence: number
  readonly reason: string
}

/** An adaptation recommendation for a user. */
export interface AdaptationRecommendation {
  readonly id: string
  readonly userId: string
  readonly title: string
  readonly description: string
  readonly priority: 'low' | 'medium' | 'high' | 'critical'
  readonly need: AnticipatedNeed
}

/** Status summary of the empathy engine. */
export interface EmpathyStatus {
  readonly usersTracked: number
  readonly totalInteractions: number
  readonly profilesBuilt: number
  readonly needsAnticipated: number
  readonly recommendationsGenerated: number
}

/** Event map for empathy events. */
export interface EmpathyEventMap {
  'interaction:observed': { interaction: Interaction }
  'profile:updated': { profile: UserProfile }
  'need:anticipated': { need: AnticipatedNeed }
  'recommendation:generated': { recommendation: AdaptationRecommendation }
}

type EmpathyEventName = keyof EmpathyEventMap
type Unsubscribe = () => void

/** Configuration for the empathy engine. */
export interface EmpathyConfig {
  /** Minimum interactions before building a profile. Default 3. */
  readonly profileThreshold?: number
  /** Maximum recommendations per anticipation run. Default 10. */
  readonly maxRecommendations?: number
}

/** The Empathy interface -- user modeling engine. */
export interface Empathy {
  /** Observe a user interaction. */
  observe(interaction: Interaction): void
  /** Build or update a user profile. */
  buildProfile(userId: string): UserProfile
  /** Anticipate user needs based on observed patterns. */
  anticipateNeeds(userId: string): readonly AnticipatedNeed[]
  /** Generate adaptation recommendations for a user. */
  generateRecommendations(userId: string): readonly AdaptationRecommendation[]
  /** Get a user's profile if built. */
  profile(userId: string): UserProfile | null
  /** Get all observed interactions for a user. */
  interactions(userId: string): readonly Interaction[]
  /** Get all profiles. */
  profiles(): readonly UserProfile[]
  /** Current status. */
  status(): EmpathyStatus
  /** Subscribe to events. */
  on<E extends EmpathyEventName>(event: E, fn: (data: EmpathyEventMap[E]) => void): Unsubscribe
  /** Tear down. */
  destroy(): void
}

// ---- Pure helpers ---------------------------------------------------------

let goalCounter = 0
const nextGoalId = (): string => `goal-${++goalCounter}-${Date.now()}`

let frustrationCounter = 0
const nextFrustrationId = (): string => `frus-${++frustrationCounter}-${Date.now()}`

let recCounter = 0
const nextRecId = (): string => `rec-${++recCounter}-${Date.now()}`

/**
 * Infer expertise level from interaction patterns.
 */
const inferExpertise = (interactions: readonly Interaction[]): ExpertiseLevel => {
  const queries = interactions.filter((i): i is QueryInteraction => i.kind === 'query')
  const errors = interactions.filter((i): i is ErrorInteraction => i.kind === 'error')

  const complexCount = queries.filter(q => q.complexity === 'complex').length
  const simpleCount = queries.filter(q => q.complexity === 'simple').length
  const errorRate = interactions.length > 0 ? errors.length / interactions.length : 0

  if (complexCount > simpleCount && errorRate < 0.1) return 'expert'
  if (complexCount >= simpleCount && errorRate < 0.2) return 'advanced'
  if (errorRate > 0.4) return 'novice'
  return 'intermediate'
}

/**
 * Extract preferences from interaction patterns.
 */
const extractPreferences = (interactions: readonly Interaction[]): UserPreference[] => {
  const preferences: UserPreference[] = []

  // Navigation preferences
  const navs = interactions.filter((i): i is NavigationInteraction => i.kind === 'navigation')
  const destinations = new Map<string, number>()
  for (const nav of navs) {
    destinations.set(nav.to, (destinations.get(nav.to) ?? 0) + 1)
  }
  for (const [dest, count] of destinations) {
    if (count >= 2) {
      preferences.push({
        category: 'navigation',
        value: dest,
        confidence: Math.min(count / navs.length, 1),
        observedCount: count,
      })
    }
  }

  // Query complexity preference
  const queries = interactions.filter((i): i is QueryInteraction => i.kind === 'query')
  if (queries.length > 0) {
    const complexities = new Map<string, number>()
    for (const q of queries) {
      complexities.set(q.complexity, (complexities.get(q.complexity) ?? 0) + 1)
    }
    let maxComplexity = 'simple'
    let maxCount = 0
    for (const [c, count] of complexities) {
      if (count > maxCount) {
        maxComplexity = c
        maxCount = count
      }
    }
    preferences.push({
      category: 'query-complexity',
      value: maxComplexity,
      confidence: maxCount / queries.length,
      observedCount: maxCount,
    })
  }

  return preferences
}

/**
 * Infer user goals from interaction patterns.
 */
const inferGoals = (interactions: readonly Interaction[]): UserGoal[] => {
  const goals: UserGoal[] = []

  // Navigation patterns suggest exploration goals
  const navs = interactions.filter((i): i is NavigationInteraction => i.kind === 'navigation')
  const uniqueDestinations = new Set(navs.map(n => n.to))
  if (uniqueDestinations.size >= 3) {
    goals.push({
      id: nextGoalId(),
      description: `Exploring multiple areas: ${[...uniqueDestinations].slice(0, 3).join(', ')}`,
      progress: Math.min(uniqueDestinations.size / 5, 1),
      relatedInteractions: navs.length,
    })
  }

  // Complex queries suggest learning goals
  const complexQueries = interactions.filter(
    (i): i is QueryInteraction => i.kind === 'query' && i.complexity === 'complex',
  )
  if (complexQueries.length >= 2) {
    goals.push({
      id: nextGoalId(),
      description: 'Deepening understanding through complex queries',
      progress: Math.min(complexQueries.length / 5, 1),
      relatedInteractions: complexQueries.length,
    })
  }

  return goals
}

/**
 * Detect user frustrations from error and feedback patterns.
 */
const detectFrustrations = (interactions: readonly Interaction[]): UserFrustration[] => {
  const frustrations: UserFrustration[] = []

  // Repeated errors
  const errors = interactions.filter((i): i is ErrorInteraction => i.kind === 'error')
  const errorTypes = new Map<string, ErrorInteraction[]>()
  for (const e of errors) {
    const list = errorTypes.get(e.errorType) ?? []
    list.push(e)
    errorTypes.set(e.errorType, list)
  }
  for (const [type, errs] of errorTypes) {
    if (errs.length >= 2) {
      frustrations.push({
        id: nextFrustrationId(),
        description: `Repeated ${type} errors (${errs.length} occurrences)`,
        severity: errs.length >= 4 ? 'high' : errs.length >= 3 ? 'medium' : 'low',
        occurrences: errs.length,
        lastSeen: errs[errs.length - 1].timestamp,
      })
    }
  }

  // Negative feedback
  const negFeedback = interactions.filter(
    (i): i is FeedbackInteraction => i.kind === 'feedback' && i.sentiment === 'negative',
  )
  if (negFeedback.length >= 1) {
    frustrations.push({
      id: nextFrustrationId(),
      description: `Negative feedback: ${negFeedback[0].content}`,
      severity: negFeedback.length >= 3 ? 'high' : negFeedback.length >= 2 ? 'medium' : 'low',
      occurrences: negFeedback.length,
      lastSeen: negFeedback[negFeedback.length - 1].timestamp,
    })
  }

  return frustrations
}

// ---- Implementation -------------------------------------------------------

/** Create an empathy engine for user modeling. */
export const createEmpathy = (config: EmpathyConfig = {}): Empathy => {
  const {
    profileThreshold = 3,
    maxRecommendations = 10,
  } = config

  const userInteractions = new Map<string, Interaction[]>()
  const userProfiles = new Map<string, UserProfile>()
  const allNeeds: AnticipatedNeed[] = []
  const allRecommendations: AdaptationRecommendation[] = []
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  const emit = <E extends EmpathyEventName>(event: E, data: EmpathyEventMap[E]): void => {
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

  const totalInteractionCount = (): number => {
    let count = 0
    for (const [, list] of userInteractions) {
      count += list.length
    }
    return count
  }

  const instance: Empathy = {
    observe(interaction: Interaction): void {
      if (!interaction.userId || interaction.userId.length === 0) {
        throw new Error('Interaction must have a non-empty userId')
      }
      const list = userInteractions.get(interaction.userId) ?? []
      list.push(interaction)
      userInteractions.set(interaction.userId, list)
      emit('interaction:observed', { interaction })
    },

    buildProfile(userId: string): UserProfile {
      const ints = userInteractions.get(userId)
      if (!ints || ints.length === 0) {
        throw new Error(`No interactions observed for user '${userId}'`)
      }
      if (ints.length < profileThreshold) {
        throw new Error(`Not enough interactions for user '${userId}' (need ${profileThreshold}, have ${ints.length})`)
      }

      const expertise = inferExpertise(ints)
      const preferences = extractPreferences(ints)
      const goals = inferGoals(ints)
      const frustrations = detectFrustrations(ints)

      const profile: UserProfile = {
        userId,
        expertise,
        preferences,
        goals,
        frustrations,
        interactionCount: ints.length,
        firstSeen: ints[0].timestamp,
        lastSeen: ints[ints.length - 1].timestamp,
      }

      userProfiles.set(userId, profile)
      emit('profile:updated', { profile })
      return profile
    },

    anticipateNeeds(userId: string): readonly AnticipatedNeed[] {
      const profile = userProfiles.get(userId)
      if (!profile) {
        throw new Error(`No profile built for user '${userId}'. Call buildProfile() first.`)
      }

      const needs: AnticipatedNeed[] = []

      // Novice users need guidance
      if (profile.expertise === 'novice') {
        needs.push({
          kind: 'guidance',
          userId,
          area: 'general',
          confidence: 0.9,
          reason: 'User expertise level is novice, likely needs step-by-step guidance',
        })
      }

      // Users with frustrations need recovery
      for (const f of profile.frustrations) {
        if (f.severity === 'high' || f.severity === 'medium') {
          needs.push({
            kind: 'recovery',
            userId,
            area: f.description,
            confidence: f.severity === 'high' ? 0.9 : 0.7,
            reason: `User frustrated by: ${f.description}`,
          })
        }
      }

      // Expert users may need advanced features
      if (profile.expertise === 'expert' || profile.expertise === 'advanced') {
        const complexQueries = (userInteractions.get(userId) ?? []).filter(
          (i): i is QueryInteraction => i.kind === 'query' && i.complexity === 'complex',
        )
        if (complexQueries.length >= 2) {
          needs.push({
            kind: 'advanced',
            userId,
            area: 'complex-queries',
            confidence: 0.8,
            reason: 'User frequently makes complex queries, may benefit from advanced tools',
          })
        }
      }

      // Users with simple queries may need simplification
      const simpleQueries = (userInteractions.get(userId) ?? []).filter(
        (i): i is QueryInteraction => i.kind === 'query' && i.complexity === 'simple',
      )
      if (simpleQueries.length >= 3 && profile.expertise === 'intermediate') {
        needs.push({
          kind: 'simplification',
          userId,
          area: 'interface',
          confidence: 0.6,
          reason: 'User makes many simple queries despite intermediate expertise',
        })
      }

      for (const need of needs) {
        allNeeds.push(need)
        emit('need:anticipated', { need })
      }

      return needs
    },

    generateRecommendations(userId: string): readonly AdaptationRecommendation[] {
      const profile = userProfiles.get(userId)
      if (!profile) {
        throw new Error(`No profile built for user '${userId}'. Call buildProfile() first.`)
      }

      const needs = instance.anticipateNeeds(userId)
      const recs: AdaptationRecommendation[] = []

      for (const need of needs) {
        if (recs.length >= maxRecommendations) break

        const priority: 'low' | 'medium' | 'high' | 'critical' =
          need.confidence >= 0.9 ? 'critical' :
          need.confidence >= 0.7 ? 'high' :
          need.confidence >= 0.5 ? 'medium' : 'low'

        const titleMap: Record<AnticipatedNeed['kind'], string> = {
          guidance: 'Provide guided onboarding',
          simplification: 'Simplify interface for user',
          advanced: 'Unlock advanced features',
          recovery: 'Address user frustration',
        }

        recs.push({
          id: nextRecId(),
          userId,
          title: titleMap[need.kind],
          description: need.reason,
          priority,
          need,
        })
      }

      for (const rec of recs) {
        allRecommendations.push(rec)
        emit('recommendation:generated', { recommendation: rec })
      }

      return recs
    },

    profile(userId: string): UserProfile | null {
      return userProfiles.get(userId) ?? null
    },

    interactions(userId: string): readonly Interaction[] {
      return [...(userInteractions.get(userId) ?? [])]
    },

    profiles(): readonly UserProfile[] {
      return [...userProfiles.values()]
    },

    status(): EmpathyStatus {
      return {
        usersTracked: userInteractions.size,
        totalInteractions: totalInteractionCount(),
        profilesBuilt: userProfiles.size,
        needsAnticipated: allNeeds.length,
        recommendationsGenerated: allRecommendations.length,
      }
    },

    on<E extends EmpathyEventName>(event: E, fn: (data: EmpathyEventMap[E]) => void): Unsubscribe {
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
      userInteractions.clear()
      userProfiles.clear()
      allNeeds.length = 0
      allRecommendations.length = 0
      eventHandlers.clear()
    },
  }

  return instance
}
