# SCENARIOS: empathy
# HOLDOUT

Rewritten on 7 Dec 2026 with the spec. `Q(u, t, cx)` is a query of user u at time t with that complexity; `N(u, t, to)` a navigation to that destination; `E(u, t, type)` an error of that type; `F(u, t, sentiment, content)` a feedback. The settings are the defaults unless given.

## S1: A new empathy is empty
- createEmpathy(): status() is all zeros; profiles() is []; profile("u") is null; interactions("u") is []

## S2: Observe keeps the interactions of a user in order
- observe Q("u", 1, simple), N("u", 2, "/a"), E("u", 3, "timeout"): interactions("u") has the three in that order; status().usersTracked is 1 and totalInteractions 3

## S3: Observe refuses
- A userId that is "", " \t\n" or not a text; a kind "click"; a timestamp NaN or Infinity; a query with complexity "hard"; a feedback with sentiment "angry"; null: each throws; status() stays all zeros; no event is emitted

## S4: Observe keeps a copy
- i = Q("u", 1, simple); observe(i); i.complexity = complex (where the language allows it): interactions("u")[0].complexity is simple. Changing what interactions("u") gave changes nothing kept either

## S5: No profile below the threshold
- observe two interactions of "u": profile("u") is null; buildProfile("u"), anticipateNeeds("u") and generateRecommendations("u") throw; status().profilesBuilt is 0. After a third: profile("u").interactionCount is 3 and profilesBuilt is 1

## S6: An unknown user
- buildProfile("nobody"), anticipateNeeds("nobody") and generateRecommendations("nobody") throw; profile("nobody") is null

## S7: The profile follows what is observed
- observe three simple queries of "u": profile("u").expertise is intermediate. Then E("u", 4..7, "x") four times, with no call to buildProfile: profile("u").expertise is novice and interactionCount is 7

## S8: A profile handed out is the caller's
- p = buildProfile("u"); add a goal to p.goals (where the language allows it): profile("u").goals is unchanged

## S9: Expert
- Three complex queries, one simple, six navigations, no error (n = 10): expert

## S10: Advanced, and the line to expert
- Two complex and two simple queries, one error, five navigations (c = s, e * 5 = 5 < 10): advanced
- Three complex queries, one simple, one error, five navigations (c > s, but e * 10 = 10 is not under 10): advanced, not expert

## S11: Novice, and the line to intermediate
- Five interactions of which three are errors (15 > 10): novice
- Five interactions of which two are errors (10 is not over 10): intermediate

## S12: Without a complex query nobody is advanced
- Five navigations and no query: intermediate. Three simple queries: intermediate

## S13: Navigation preferences
- N to "/a", "/b", "/a", "/c", "/b", "/a": preferences are navigation "/a" (observedCount 3, confidence 3/6) and navigation "/b" (2, 2/6), in that order; "/c" is none

## S14: The preferred complexity
- Q simple, complex, complex, moderate: one query-complexity preference, value complex, observedCount 2, confidence 2/4
- Q moderate, simple, simple, moderate: value moderate (the first seen among equals), observedCount 2
- No query: no query-complexity preference
- With S13's navigations as well: the query-complexity preference comes after the navigation ones

## S15: The exploring goal
- N to "/a", "/b", "/c", "/a": one goal, id goal:explore, progress 3/5, relatedInteractions 4; its description names /a, /b, /c
- N to six different destinations: progress 1
- N to "/a", "/b", "/a": no goal

## S16: The learning goal
- Two complex queries and a simple one: goal:learn with progress 2/5 and relatedInteractions 2
- One complex query: none. Seven complex queries: progress 1
- Both goals: goal:explore comes first. The ids are the same in every profile and every engine

## S17: Error frustrations
- E "timeout" at 5, "auth" at 6, "timeout" at 9, "auth" at 2, "auth" at 7, "auth" at 8, "once" at 10: frustrations are frustration:error:timeout (occurrences 2, low, lastSeen 9) and frustration:error:auth (4, high, lastSeen 8), in that order; "once" is none
- Three errors of one type: medium

## S18: The feedback frustration
- F negative "too slow" at 4, F positive at 5, F negative "again" at 2: one frustration, id frustration:feedback, occurrences 2, medium, lastSeen 4, its description quotes "too slow"
- One negative feedback: low. Three: high. Only positive and neutral feedback: none
- With error frustrations as well: frustration:feedback comes last

## S19: First and last seen
- observe "u" at times 50, 10, 30: profile("u").firstSeen is 10 and lastSeen is 50

## S20: The needs of a novice
- E "timeout" three times and Q simple twice (3 of 5 are errors): needs are guidance (0.9), then recovery (0.7) with the timeout frustration's description as its area

## S21: Needs are ranked
- E "a" at 1, 2, 3; E "b" at 4, 5, 6, 7; three complex queries and twelve navigations to "/x" (22 interactions, 7 errors: intermediate, with no simple query): needs are recovery for "b" (0.9), then recovery for "a" (0.7)
- A frustration that is low gets no need: E "a" twice among ten navigations gives no need

## S22: The advanced need
- Two complex queries and eight navigations: one need, advanced, 0.8
- One complex query and nine navigations (expert): no need

## S23: The simplification need
- Three simple queries: one need, simplification, 0.6. Two simple queries and a navigation: none

## S24: anticipateNeeds emits and counts
- With S20's user: `need:anticipated` twice, guidance first; status().needsAnticipated is 2, and 4 after a second call

## S25: Recommendations
- With S20's user: two recommendations, ids rec-1 and rec-2; the first has priority critical and the guidance need, the second priority high and the recovery need; each description is its need's reason; `recommendation:generated` twice, after the two `need:anticipated`
- A simplification need gives priority medium
- A second call gives rec-3 and rec-4. A second engine starts again from rec-1

## S26: The cap keeps the most certain
- maxRecommendations 1, user with E "a" three times, then E "b" four times, then twelve navigations (intermediate): one recommendation, for the recovery of "b" (0.9)
- maxRecommendations 0, -1, 2.5 or NaN counts as 10

## S27: Only the newest are kept
- profileDepth 4: observe Q("u", 1..6, simple): interactions("u") are those at 3, 4, 5, 6; profile("u").interactionCount is 4 and firstSeen is 3; status().totalInteractions is 4
- profileDepth 4, three errors "x" and then four navigations: the profile has no frustration

## S28: Users are apart
- observe three of "a" and four of "b", mixed: interactions("a") has the three of "a" in order; profile("a").interactionCount is 3; status().usersTracked is 2 and totalInteractions 7

## S29: Profiles, the user seen last first
- "a" seen until 30, "b" until 90, "c" until 30, "d" with two interactions only: profiles() is b, a, c

## S30: Events of observe
- on each of the four events; observe three interactions of "u": `interaction:observed` three times; `profile:updated` once, after the third, with interactionCount 3. A fourth observe emits both again
- buildProfile and profile emit nothing

## S31: Listeners
- Two listeners on `interaction:observed`, the first throws: observe does not throw and the second is called
- The same handler subscribed twice is called twice; the first unsubscribe removes one, a second call of it removes nothing more

## S32: Destroy
- After observing and recommending, destroy(): status() is all zeros, profiles() is [], listeners are not called any more
- A second destroy() does nothing. After it observe works again and the next recommendation is rec-1

## S33: The settings
- profileThreshold 1: one interaction makes a profile. profileThreshold 0, 1.5 or NaN counts as 3
- profileDepth 2 with the threshold 3: no user ever has a profile
