# SCENARIOS: empathy
# HOLDOUT

## S1: Observe a first interaction creates a new profile
- const e = createEmpathy({}); e.observe({ userId: "u1", timestamp: Date.now(), request: "deploy to staging", context: {}, outcome: "success", satisfaction: 0.8, duration: 3000 }); e.profile("u1").interactionCount === 1

## S2: Observe null interaction throws
- const e = createEmpathy({}); e.observe(null) throws error about null/undefined interaction

## S3: Observe interaction missing userId throws
- e.observe({ request: "do something", timestamp: Date.now(), context: {}, outcome: "success", satisfaction: null, duration: 1000 }) throws error about missing userId

## S4: Observe updates existing profile
- e.observe(interaction1 for "u1"); e.observe(interaction2 for "u1"); e.profile("u1").interactionCount === 2

## S5: Profile for unknown user throws
- e.profile("never-seen") throws error about unknown user

## S6: Profile returns a snapshot (not a live reference)
- e.observe(interactionForU1); const p = e.profile("u1"); p.goals.push({ id: "fake" }); e.profile("u1").goals.length unchanged

## S7: Expertise is inferred from interactions
- Observe 10 interactions from "u1" all involving database queries with successful outcomes. e.profile("u1").expertise["database"] === 'advanced' or 'expert'

## S8: Preferences are detected from patterns
- Observe 8 interactions from "u1" where user always chooses the shorter option. e.profile("u1").preferences.length >= 1; preferences[0].description references brevity or conciseness

## S9: Goals are inferred from interaction sequences
- Observe interactions from "u1": "create schema", "add migration", "seed data", "test queries". e.profile("u1").goals.length >= 1; goals[0].description references database or data layer setup

## S10: Frustrations are detected from failures
- Observe 5 interactions from "u1" where outcome is 'failure' or 'abandoned' and all relate to configuration. e.profile("u1").frustrations.length >= 1; frustrations[0].description references configuration

## S11: Anticipate with too few interactions returns empty
- createEmpathy({ minInteractions: 5 }); observe 3 interactions for "u1". const a = await e.anticipate("u1"); a.length === 0

## S12: Anticipate for unknown user throws
- await e.anticipate("never-seen") throws error about unknown user

## S13: Anticipate returns predictions sorted by confidence
- Observe 10 varied interactions for "u1". const a = await e.anticipate("u1"); a.length >= 1; a[0].confidence >= a[1].confidence (if multiple)

## S14: Anticipate respects anticipationHorizon
- createEmpathy({ anticipationHorizon: 2 }); observe 20 interactions for "u1". const a = await e.anticipate("u1"); a.length <= 2

## S15: Adapt returns recommendations sorted by impact
- Observe 15 interactions for "u1". const recs = await e.adapt("u1", systemDescription); recs.length >= 1; recs[0].impact >= recs[1].impact (if multiple)

## S16: Adapt with low aggression recommends only reversible changes
- createEmpathy({ adaptationAggression: 0.0 }); observe 15 interactions. const recs = await e.adapt("u1", sys); recs.every(r => r.reversible === true)

## S17: Adapt for unknown user throws
- await e.adapt("never-seen", sys) throws error about unknown user

## S18: Events fire on observe
- let events = []; e.on("interaction:observed", () => events.push("observed")); e.on("profile:updated", () => events.push("updated")); e.observe(interaction); events === ["observed", "updated"]

## S19: need:anticipated fires only for high-confidence predictions
- let count = 0; e.on("need:anticipated", () => { count++; }); observe 10 interactions; await e.anticipate("u1"); count equals the number of predictions with confidence >= 0.5

## S20: Unsubscribe prevents handler invocation
- const unsub = e.on("interaction:observed", handler); unsub(); e.observe(interaction); handler NOT called

## S21: Profiles returns all profiles sorted by lastSeen
- e.observe(interactionForU1 at t=100); e.observe(interactionForU2 at t=200); const ps = e.profiles(); ps[0].userId === "u2"; ps[1].userId === "u1"

## S22: Profiles returns empty when no interactions
- const e = createEmpathy({}); e.profiles().length === 0

## S23: Destroy clears all state
- e.observe(interactionForU1); e.destroy(); e.profile("u1") throws (destroyed)

## S24: Destroy on destroyed empathy throws
- e.destroy(); e.destroy() throws error
