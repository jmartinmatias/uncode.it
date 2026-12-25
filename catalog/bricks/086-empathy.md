# 086 · empathy

Level 10 (Self and others) · family: Reflection · introduced 2026-03-19

## What it is

A model of each user, built from what the user was seen to do and from nothing else. The empathy observes interactions (queries, navigations, errors, feedback) and keeps the newest of each user. From those it reads a profile: the user's expertise, preferences, goals and frustrations. From the profile it reads the needs the user is likely to have, most certain first, and gives one recommendation for each of the most certain needs.

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

63 theorems in `proofs/lean/Uncode/Level10.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `empathy_kept_bounded`: No more interactions are kept of a user than the depth.
- `empathy_kept_are_newest`: The interactions kept of a user are the newest observed of that user, in their order.
- `empathy_kept_all_when_room`: While a user has no more interactions than the depth, all are kept.
- `empathy_observed_is_newest`: An interaction just observed is kept, and is the newest of its user.
- `empathy_users_apart`: What is observed of one user changes nothing of what is kept of another.
- `empathy_expert_iff`: A user is expert exactly when the complex queries outnumber the simple ones and the errors are under a tenth of the interactions.
- `empathy_novice_iff`: A user is novice exactly when the errors are over two fifths of the interactions.
- `empathy_advanced_iff`: A user is advanced exactly when not expert, the complex queries are at least one and no fewer than the simple ones, and the errors are under a fifth of the interactions.
- `empathy_expertise_bounded`: The expertise is one of the four levels.
- `empathy_no_complex_query_not_advanced`: Without a complex query nobody is advanced or expert: there is nothing to show it.
- `empathy_navigation_preference_exact`: A destination is a navigation preference exactly when the user went there at least twice, and the preference says how often.
- `empathy_navigation_preference_once`: No destination is a preference twice.
- `empathy_navigation_confidence_bounded`: A destination is counted no more often than there are navigations, so a confidence taken as that count over the number of navigations is at most 1.
- `empathy_complexity_is_most_asked`: The preferred complexity is one the user asked, and none was asked more often.
- `empathy_complexity_none_iff`: There is a preferred complexity exactly when the user asked something.
- `empathy_explore_goal_iff`: There is an exploring goal exactly when the user went to three different destinations.
- `empathy_learn_goal_iff`: There is a learning goal exactly when the user asked two complex queries.
- `empathy_goal_progress_in_range`: A goal is from two to five fifths done, and never further than the interactions behind it.
- `empathy_error_frustration_iff`: An error type is a frustration exactly when the user met it at least twice.
- `empathy_error_frustration_counts`: The frustration of an error type says how often the type was met, and is high from four times, medium at three, low at two.
- `empathy_feedback_frustration_iff`: Negative feedback is a frustration exactly when there is any.
- `empathy_feedback_frustration_counts`: The frustration of negative feedback says how many there were, and is high from three, medium at two, low at one.
- `empathy_severity_monotone`: More of the same never makes a frustration less severe.
- `empathy_severity_in_range`: A severity is low, medium or high.
- `empathy_one_frustration_per_source`: No error type is a frustration twice, and the negative feedback is one frustration.
- `empathy_needs_ranked`: The needs come most certain first.
- `empathy_guidance_iff_novice`: Guidance is a need exactly when the user is a novice.
- `empathy_recovery_exact`: A frustration gets a recovery need exactly when it is medium or high: a low one gets none.
- `empathy_recovery_confidence`: A recovery need is as certain as its frustration is severe: nine tenths for a high one, seven for a medium one.
- `empathy_advanced_need_iff`: Advanced tools are a need exactly when the user is advanced or expert and asked two complex queries.
- `empathy_simplification_need_iff`: Simplification is a need exactly when the user is intermediate and asked three simple queries.
- `empathy_one_need_from_expertise`: Guidance, advanced tools and simplification never come together: each is for another expertise.
- `empathy_confidence_in_range`: A confidence is from six to nine tenths.
- `empathy_priority_monotone`: A more certain need never has a lower priority.
- `empathy_priority_never_low`: No need has the priority low: the least certain need is of medium priority.
- `empathy_recommendations_capped`: No more recommendations are made than the cap.
- `empathy_recommendations_ranked`: The recommendations come most certain first.
- `empathy_recommendations_are_needs`: Every recommendation is made for a need.
- `empathy_recommendations_keep_most_certain`: A need left without a recommendation is no more certain than any need that has one.
- `empathy_recommendations_all_when_room`: When the needs fit in the cap, each gets a recommendation.
- `empathy_last_seen_is_upper`: No interaction of a user is later than when the user was seen last.
- `empathy_last_seen_is_one`: When a user was seen last is the time of one of the interactions.
- `empathy_first_seen_is_lower`: No interaction of a user is earlier than when the user was seen first.
- `empathy_frustration_seen_before_user`: A frustration was last seen no later than its user.
- `empathy_profiles_exact`: A user has a profile exactly when the user was observed and at least `th` interactions are kept.
- `empathy_one_profile_per_user`: No user has two profiles.
- `empathy_profiles_ranked`: The profiles come the user seen last first.
- `empathy_unseen_has_no_profile`: A user never observed has nothing kept and no profile, whatever the threshold.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-10/empathy` |
| Python | `implementations/python/level-10/empathy` |
| Go | `implementations/go/level-10/empathy` |
| Rust | `implementations/rust/level-10/src/empathy.rs` |
| lunna | `implementations/lunna/level-10/empathy.lunna` |
| Reasoning pattern | `implementations/reasoning/level-10/empathy` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/empathy_diff.py`, 800 cases.

## Faults found

19 rows in `BUGS.md`: 5 failed the spec as it stood, 10 were choices where the spec was silent, 3 were missing parts, 1 were wrong statements in the spec. Rows 431, 445, 610 to 625, 833.

## Limits and open points

**Asked for by the earlier file and not here**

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

## Spec

`specs/level-10/empathy/SPEC.md`, `specs/level-10/empathy/SCENARIOS.md`
