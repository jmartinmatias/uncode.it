# SPEC: empathy

## Purpose
A model of each user, built from what the user was seen to do and from nothing else. The empathy observes interactions (queries, navigations, errors, feedback) and keeps the newest of each user. From those it reads a profile: the user's expertise, preferences, goals and frustrations. From the profile it reads the needs the user is likely to have, most certain first, and gives one recommendation for each of the most certain needs.

Rewritten on 7 Dec 2026 to say what the code does. Until then the three languages held three different bricks under this name (in Python one user fed with signals, whose expertise and sentiment the caller set by hand; in Go the viewpoints of several agents and the conflicts between them), and this file described a fourth. The TypeScript one was the nearest to this file's purpose (observe interactions, build a profile for each user, anticipate needs, recommend), so its shape is now the design in every language, with its faults fixed. What the earlier file asked for and is not here is listed at the end.

## Composed From
Nothing at run time: the empathy imports no other brick. The earlier file named `transcender`, `observer` and `discoverer`; no language used any of them.

## Interface (pseudocode)
```
createEmpathy(config) -> Empathy

Config:
  profileThreshold: number      (the fewest kept interactions a user needs to have a profile, default 3)
  maxRecommendations: number    (the most recommendations of one call, default 10)
  profileDepth: number          (how many interactions are kept for each user, the newest, default 200)

empathy.observe(interaction)             -> void
empathy.buildProfile(userId)             -> UserProfile        (throws when the user has none)
empathy.profile(userId)                  -> UserProfile | null
empathy.anticipateNeeds(userId)          -> AnticipatedNeed[]  (throws when the user has no profile)
empathy.generateRecommendations(userId)  -> AdaptationRecommendation[]   (the same)
empathy.interactions(userId)             -> Interaction[]
empathy.profiles()                       -> UserProfile[]
empathy.status()                         -> Status
empathy.on(event, handler)               -> unsubscribe
empathy.destroy()                        -> void

Interaction:     kind, userId, timestamp, and by kind:
  'query':       content, complexity: 'simple' | 'moderate' | 'complex'
  'navigation':  from, to, duration
  'error':       errorType, context, recovered
  'feedback':    sentiment: 'positive' | 'neutral' | 'negative', content
UserProfile:     userId, expertise: 'novice' | 'intermediate' | 'advanced' | 'expert', preferences,
                 goals, frustrations, interactionCount, firstSeen, lastSeen
UserPreference:  category: 'navigation' | 'query-complexity', value, confidence, observedCount
UserGoal:        id: 'goal:explore' | 'goal:learn', description, progress, relatedInteractions
UserFrustration: id, description, severity: 'low' | 'medium' | 'high', occurrences, lastSeen
AnticipatedNeed: kind: 'guidance' | 'recovery' | 'advanced' | 'simplification', userId, area,
                 confidence, reason
AdaptationRecommendation: id, userId, title, description, priority: 'low' | 'medium' | 'high' | 'critical', need
Status:          usersTracked, totalInteractions, profilesBuilt, needsAnticipated, recommendationsGenerated

Events:          'interaction:observed' {interaction}, 'profile:updated' {profile},
                 'need:anticipated' {need}, 'recommendation:generated' {recommendation}
```

Names follow each language: `build_profile`, `anticipate_needs`, `generate_recommendations`, `profile_threshold`, `user_id`, `error_type` in Python, where the factory is `empathy(config)`, each kind of interaction is its own class (`QueryInteraction`, `NavigationInteraction`, `ErrorInteraction`, `FeedbackInteraction`) and a navigation has `source` and `target` (`from` is a word of the language); `BuildProfile`, `AnticipateNeeds`, `WithProfileThreshold` in Go, where an interaction is one struct whose `Kind` says which fields are read, `Observe`, `BuildProfile`, `AnticipateNeeds` and `GenerateRecommendations` return an error where the others throw, `Profile` returns the profile and whether there is one, and an event is one struct whose field of that kind is set. The parts that read a list of interactions are also there as plain functions (`inferExpertise`, `extractPreferences`, `inferGoals`, `detectFrustrations`, `profileOf`, `needsOf`, `priorityOf`).

## Behavior

### Observing
- observe refuses an interaction whose userId is not a text, is empty or is blank (nothing but spaces, tabs and line ends); whose kind is not one of the four; whose timestamp is not a finite number; a query whose complexity is not one of the three; a feedback whose sentiment is not one of the three. Nothing is kept of a refused interaction and no event is emitted.
- The interactions of each user are kept in the order they were observed. When a user has more than `profileDepth`, the oldest observed are dropped: the newest `profileDepth` are kept, and the one just observed is always the last of them.
- What is observed of one user changes nothing of what is kept of another.
- observe keeps a copy: what the caller does with its object afterwards changes nothing. interactions() gives copies too, a new list each call, oldest first, and an empty list for a user never seen.
- observe emits `interaction:observed`, then `profile:updated` with the profile when the user has one.
- A setting that is not a whole number of at least 1 counts as its default.

### Profile
- A user has a profile exactly when at least `profileThreshold` interactions are kept of that user. The profile is worked out from the kept interactions each time it is asked for, so it always says what they say: there is nothing to rebuild and nothing that goes stale between two observations.
- buildProfile gives the profile and throws when there is none. profile gives it or null. They emit nothing.
- `interactionCount` is the number of kept interactions. `firstSeen` and `lastSeen` are the earliest and the latest of their timestamps, in whatever order they arrived.
- profiles() gives every profile, the user seen last first. Users seen last at the same time come in the order they were first observed.

### Expertise
With `c` complex queries, `s` simple ones and `e` errors among the `n` kept interactions:
- `expert` when `c > s` and `e * 10 < n` (errors under a tenth);
- else `advanced` when `c >= s`, `c >= 1` and `e * 5 < n` (errors under a fifth);
- else `novice` when `e * 5 > n * 2` (errors over two fifths);
- else `intermediate`.

Without a complex query nobody is advanced or expert: there is nothing to show it. The lines are drawn with whole numbers, so every language draws them at the same place.

### Preferences
- Each destination (`to`) the user went to at least twice is a `navigation` preference, in the order the destinations were first gone to. Its `observedCount` is how often, and its confidence that count over the number of navigations.
- When the user asked at least one query there is one `query-complexity` preference, after the navigation ones: the complexity asked most often, the first seen among equals, with its count, and as confidence that count over the number of queries.

### Goals
- `goal:explore` when the user went to at least three different destinations. Its description names the first three; its progress is the number of different destinations over 5, at most 1; `relatedInteractions` is the number of navigations.
- `goal:learn` when the user asked at least two complex queries. Its progress is their number over 5, at most 1; `relatedInteractions` is their number.
- The exploring goal comes first.

### Frustrations
- Each error type met at least twice is a frustration, in the order the types were first met: id `frustration:error:<type>`, severity `low` at two, `medium` at three, `high` from four.
- Any negative feedback is one frustration, after those: id `frustration:feedback`, severity `low` at one, `medium` at two, `high` from three. Its description quotes the first negative feedback kept.
- `occurrences` is the count, and `lastSeen` the latest timestamp among them.

### Needs
- `guidance` (confidence 0.9) when the user is a novice.
- One `recovery` for each frustration that is medium (0.7) or high (0.9), with the frustration's description as its area. A low frustration gets none.
- `advanced` (0.8) when the user is advanced or expert and asked at least two complex queries.
- `simplification` (0.6) when the user is intermediate and asked at least three simple queries.
- The needs come most certain first; those of the same confidence in the order above, the recoveries in the order of their frustrations.
- anticipateNeeds emits `need:anticipated` for each need, in that order.

### Recommendations
- generateRecommendations anticipates the needs (with their events) and gives one recommendation for each of the first `maxRecommendations` of them: so for the most certain ones.
- The priority follows the confidence: `critical` from 0.9, `high` from 0.7, `medium` from 0.5, `low` below. No need is below 0.6, so no recommendation has the priority low.
- The title is that of the need's kind and the description the need's reason.
- An id is `rec-1`, `rec-2` and so on, counted in each engine over all its users.
- `recommendation:generated` is emitted for each, after the events of the needs.

### Status, events, destroy
- status() counts the users observed, the interactions kept, the users with a profile, and the needs and recommendations given so far. Each call to anticipateNeeds or generateRecommendations adds its needs to the count.
- A listener that throws does not stop the others or the call. Each subscription is its own: its unsubscribe removes it and no other, and calling it twice does nothing more.
- destroy() forgets the users, their interactions, the counts and the listeners. The empathy can be used again after it, with ids from `rec-1`, and a second destroy does nothing.

### Limits
- Only what is listed above is read. A query's content, a navigation's `from` and duration, an error's context and whether it was recovered, and the content of a feedback that is not negative, are kept and not read.
- Nothing fades with time. An interaction counts in full until it is dropped as older than the newest `profileDepth`, and then not at all. "Oldest" is by arrival, not by timestamp.
- `firstSeen` is the earliest timestamp among the kept interactions, so it moves once older ones are dropped.
- With a `profileDepth` below the `profileThreshold` no user ever has a profile.
- A destination or an error type may be any text, the empty one too. Texts are compared as they are: `/Docs` and `/docs` are two destinations.
- The thresholds (two visits, three destinations, a tenth of errors, the confidences) are fixed numbers, not settings.
- In TypeScript and Python the listeners get the engine's copy of an interaction; in Python interactions and profiles cannot be changed at all. In Go everything is passed by value. A Python timestamp may be a whole number of any size.
- Go is safe for use from several goroutines; listeners are called outside the lock. Everything is synchronous.

## Rules proved (7 Dec 2026)
Proved in Lean on a small model (`proofs/lean/Uncode/Level10.lean`, section `empathy`), where users, destinations and error types are numbers, a time is a whole number and a confidence is in tenths. The code is tested against these rules and compared with the Lean definitions on random runs of interactions by `scripts/empathy_diff.py`; it is not proved.

- `empathy_kept_bounded`, `empathy_kept_are_newest`, `empathy_kept_all_when_room`: no more interactions are kept of a user than the depth; they are the newest observed of that user, in their order; and while there is room all are kept.
- `empathy_observed_is_newest`, `empathy_users_apart`: an interaction just observed is kept as the newest of its user, and changes nothing of what is kept of another user.
- `empathy_expert_iff`, `empathy_advanced_iff`, `empathy_novice_iff`, `empathy_expertise_bounded`: the three conditions above, exactly, and the expertise is one of the four levels.
- `empathy_no_complex_query_not_advanced`: without a complex query nobody is advanced or expert.
- `empathy_navigation_preference_exact`, `empathy_navigation_preference_once`, `empathy_navigation_confidence_bounded`: a destination is a preference exactly when gone to at least twice, with its count; no destination is one twice; and the confidence is at most 1.
- `empathy_complexity_is_most_asked`, `empathy_complexity_none_iff`: the preferred complexity is one the user asked and none was asked more often; there is one exactly when the user asked something.
- `empathy_explore_goal_iff`, `empathy_learn_goal_iff`, `empathy_goal_progress_in_range`: the two goals are there exactly on their conditions; a goal is from two to five fifths done and never further than the interactions behind it.
- `empathy_error_frustration_iff`, `empathy_error_frustration_counts`, `empathy_feedback_frustration_iff`, `empathy_feedback_frustration_counts`: an error type is a frustration exactly when met at least twice, negative feedback exactly when there is any, each with its count and the severity of that count.
- `empathy_severity_monotone`, `empathy_severity_in_range`, `empathy_one_frustration_per_source`: more of the same never makes a frustration less severe; a severity is low, medium or high; no source is a frustration twice.
- `empathy_needs_ranked`: the needs come most certain first.
- `empathy_guidance_iff_novice`, `empathy_advanced_need_iff`, `empathy_simplification_need_iff`, `empathy_one_need_from_expertise`: each of the three needs is there exactly on its condition, and no two of them together.
- `empathy_recovery_exact`, `empathy_recovery_confidence`: a frustration gets a recovery need exactly when it is medium or high, as certain as it is severe; no other need answers a frustration.
- `empathy_confidence_in_range`, `empathy_priority_monotone`, `empathy_priority_never_low`: a confidence is from 0.6 to 0.9; a more certain need never has a lower priority; no need has the priority low.
- `empathy_recommendations_capped`, `empathy_recommendations_ranked`, `empathy_recommendations_are_needs`, `empathy_recommendations_keep_most_certain`, `empathy_recommendations_all_when_room`: no more recommendations than the cap, most certain first, each for a need; a need left without one is no more certain than any that has one; and when the needs fit in the cap each has one.
- `empathy_last_seen_is_upper`, `empathy_last_seen_is_one`, `empathy_first_seen_is_lower`, `empathy_frustration_seen_before_user`: no interaction is later than last seen, which is the time of one of them, or earlier than first seen; a frustration was last seen no later than its user.
- `empathy_profiles_exact`, `empathy_one_profile_per_user`, `empathy_profiles_ranked`, `empathy_unseen_has_no_profile`: a user has a profile exactly when observed with enough kept; no user has two; the profiles come the user seen last first; of a user never observed nothing is kept.

Not proved, part by part:
- The order among equals: the first seen complexity among those asked equally often, the needs of one confidence in the order found, the users seen last at the same time in the order first observed, and the order of preferences and frustrations as first met. The comparison and the tests cover them.
- What is refused. The model has well formed interactions only; the comparison offers malformed ones to each language and checks that each is refused and leaves no trace.
- The texts: ids, descriptions, titles, reasons, and which three destinations an exploring goal names. The tests cover them.
- The copies, the events, the counts of status, the recommendation ids, the settings that count as their default, destroy.
- That any of it is true of the user. The thresholds and confidences are fixed guesses: three errors in seven make a "novice" here whoever the person is, two complex queries a "learning goal". The rules say that the code reads the interactions as this file says, not that the reading is right. The profile is to be held as a guess and used to serve the user it is about.

## Asked for by the earlier file and not here
- A profile from the first interaction, and profile() throwing for an unknown user. A user has no profile below the threshold, and profile() gives null.
- Interactions with `request`, `context`, `outcome`, `satisfaction` and `duration`. An interaction is of one of four kinds.
- Expertise by topic (`ExpertiseMap`). There is one expertise for each user.
- Preferences and goals with a free description and evidence, a goal being `active`, a frustration `unresolved`, and `patterns`. Preferences are of two kinds and goals of two.
- `decayRate`: old interactions losing influence little by little. They count in full until dropped.
- `anticipationHorizon`, a `timeframe` and `prerequisites` for each need, `minInteractions` making anticipate() give an empty list. anticipateNeeds throws when the user has no profile, and `maxRecommendations` caps the recommendations.
- `need:anticipated` only from a confidence of 0.5. Every need is emitted, and none is below 0.6.
- adapt(userId, system) with `adaptationAggression`, and recommendations with `target`, `change`, `impact`, `effort` and `reversible`, sorted by impact. generateRecommendations takes no system description, and a recommendation has a title, a priority and its need.
- Promises: every call is synchronous.
- destroy() throwing the second time, and the engine refusing work after it. It does nothing the second time and the engine can be used again.
