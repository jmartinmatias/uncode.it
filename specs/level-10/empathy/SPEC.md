# SPEC: empathy

## Purpose
User modeling. Models the intention behind requests, not just the request itself. Builds rich profiles of users over time — their expertise, preferences, goals, and frustrations. Anticipates future needs before users articulate them. Generates adaptation recommendations so the entire system reshapes itself around each user.

## Composed From (Level 9)
- `transcender` — paradigm detection used to understand the mental models users operate within

## Composed From (Level 8)
- `observer` — pattern detection used to identify recurring behaviors and preferences across interactions
- `discoverer` — autonomous exploration used to probe the space of possible user needs

## Interface (pseudocode)
```
createEmpathy(options) -> Empathy

Options:
  profileDepth: number                   (how many interactions to retain per user for modeling, default 200)
  anticipationHorizon: number           (how many steps ahead to predict needs, default 3)
  adaptationAggression: number          (0-1, how strongly to recommend system changes, default 0.5)
  minInteractions: number               (minimum interactions before generating predictions, default 5)
  decayRate: number                      (0-1, how quickly old interactions lose influence, default 0.1)

empathy.observe(interaction)            -> void
empathy.profile(userId)                 -> UserProfile
empathy.anticipate(userId)             -> Promise<Anticipation[]>
empathy.adapt(userId, system)          -> Promise<Adaptation[]>
empathy.profiles()                      -> UserProfile[]
empathy.on(event, handler)             -> unsubscribe
empathy.destroy()                       -> void

Interaction:
  userId: string
  timestamp: number
  request: string                        (what the user asked for)
  context: Record<string, any>          (environment at the time of the request)
  outcome: 'success' | 'partial' | 'failure' | 'abandoned'
  satisfaction: number | null           (0-1, explicit user feedback if available)
  duration: number                       (ms, how long the interaction took)

UserProfile:
  userId: string
  interactionCount: number
  expertise: ExpertiseMap               (topic -> proficiency level)
  preferences: Preference[]            (detected behavioral preferences)
  goals: Goal[]                         (inferred long-term objectives)
  frustrations: Frustration[]          (recurring pain points)
  patterns: string[]                    (behavioral patterns observed)
  lastSeen: number                      (timestamp)

ExpertiseMap:
  Record<string, ExpertiseLevel>
  where ExpertiseLevel: 'novice' | 'intermediate' | 'advanced' | 'expert'

Preference:
  id: string
  description: string                    (e.g. "prefers concise responses", "avoids configuration files")
  confidence: number                     (0-1, how confident the inference is)
  evidence: string[]                    (interaction summaries that support this)

Goal:
  id: string
  description: string                    (e.g. "building a real-time data pipeline")
  confidence: number                     (0-1)
  progress: number                       (0-1, estimated completion toward this goal)
  active: boolean                        (whether this goal appears to still be pursued)

Frustration:
  id: string
  description: string                    (e.g. "error messages are unhelpful", "too many steps to do X")
  frequency: number                      (how often this frustration surfaces)
  severity: number                       (0-1, how much it impedes the user)
  unresolved: boolean

Anticipation:
  need: string                           (predicted next need)
  confidence: number                     (0-1, likelihood of this prediction)
  reasoning: string                      (why this need is expected)
  timeframe: 'immediate' | 'soon' | 'eventual'
  prerequisites: string[]              (what must happen before this need arises)

Adaptation:
  id: string
  target: string                         (which part of the system to adapt)
  change: string                         (description of the recommended change)
  rationale: string                      (why this adaptation serves the user)
  impact: number                         (0-1, estimated benefit to the user)
  effort: number                         (0-1, estimated implementation cost)
  reversible: boolean                   (whether this adaptation can be undone)

Events:
  'interaction:observed'                 (a new interaction was recorded)
  'profile:updated'                     (a user profile was updated based on new data)
  'need:anticipated'                    (a future need was predicted for a user)
  'adaptation:recommended'             (a system adaptation was generated for a user)
```

## Behavior
- observe() records a user interaction; throws if interaction is null/undefined or missing userId/request
- observe() creates a new UserProfile if the userId has not been seen before
- observe() updates an existing profile: recalculates expertise, adjusts preferences, updates goals, identifies frustrations
- observe() prunes interactions older than profileDepth for the user, weighted by decayRate — recent interactions have more influence
- observe() emits 'interaction:observed' followed by 'profile:updated'
- profile() returns the full profile for a userId; throws if userId has never been observed
- profile() returns a snapshot — mutations to the returned object do not affect the internal state
- anticipate() predicts the user's next needs based on their profile, recent interactions, and detected goals
- anticipate() throws if userId has never been observed
- anticipate() returns an empty array if the user has fewer than minInteractions (not enough data to predict)
- anticipate() returns predictions sorted by confidence descending, limited to anticipationHorizon results
- anticipate() emits 'need:anticipated' for each prediction with confidence >= 0.5
- adapt() takes a userId and a system description, returns recommendations for adapting the system to the user
- adapt() throws if userId has never been observed
- adapt() returns recommendations sorted by impact descending
- adapt() factors in adaptationAggression: at 0.0 only recommends trivial, easily reversible changes; at 1.0 recommends deep structural changes
- adapt() emits 'adaptation:recommended' for each recommendation
- profiles() returns all user profiles, sorted by lastSeen descending (most recently active first)
- profiles() returns an empty array if no interactions have been observed
- destroy() clears all profiles, interactions, and event listeners
- destroy() on an already-destroyed empathy throws
- Events are emitted synchronously within the operation that triggers them
- on() returns an unsubscribe function; calling it prevents future handler invocations
