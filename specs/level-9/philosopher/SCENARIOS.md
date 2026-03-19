# SCENARIOS: philosopher
# HOLDOUT

## S1: Load a system description
- const phil = createPhilosopher({}); phil.loadSystem({ levels: [...], primitives: [...], dependencies: [...], rules: [...], dimensions: [...] }); no error thrown

## S2: Load null system throws
- phil.loadSystem(null) throws error about null/undefined system description

## S3: Load system missing levels throws
- phil.loadSystem({ primitives: [] }) throws error about missing levels

## S4: Reload system replaces previous
- phil.loadSystem(systemV1); phil.loadSystem(systemV2); internal state reflects systemV2 only

## S5: Question without loaded system throws
- const phil = createPhilosopher({}); phil.question("levels") throws error about no system loaded

## S6: Question generates questions about levels
- phil.loadSystem(system); const qs = await phil.question("levels"); qs.length > 0; qs.every(q => q.aspect === "levels"); qs.length <= 10 (default questionBreadth)

## S7: Question types span multiple categories
- const qs = await phil.question("hierarchy"); const types = new Set(qs.map(q => q.type)); types.size >= 2 (at least two different question types)

## S8: Question respects questionBreadth
- const phil = createPhilosopher({ questionBreadth: 3 }); const qs = await phil.question("dimensions"); qs.length <= 3

## S9: Simulate removal of a critical primitive
- Load system where "curry" at L0 is depended on by 15 primitives. simulate({ action: "remove", targets: ["curry"] }). result.impact.cascadeAffected.length >= 10; result.viability < 0.5

## S10: Simulate removal of a leaf primitive
- Load system where "legacy-util" has 0 dependents. simulate({ action: "remove", targets: ["legacy-util"] }). result.impact.cascadeAffected.length === 0; result.viability > 0.8

## S11: Simulate merge of two primitives
- simulate({ action: "merge", targets: ["validator", "sanitizer"] }). result.sideEffects.length >= 1; result.impact.directlyAffected includes both targets

## S12: Simulate with non-existent target throws
- simulate({ action: "remove", targets: ["nonexistent"] }) throws error about target not found

## S13: Simulate without loaded system throws
- const phil = createPhilosopher({}); phil.simulate({ action: "remove", targets: ["x"] }) throws error about no system loaded

## S14: Simulate move across levels
- simulate({ action: "move", targets: ["monitor"], parameters: { fromLevel: 3, toLevel: 4 } }). result.sideEffects includes any level-order violations

## S15: Simulate add new primitive
- simulate({ action: "add", targets: ["new-primitive"], parameters: { level: 2, dependsOn: ["compose", "pipe"] } }). result.viability > 0; result.impact.directlyAffected includes "new-primitive"

## S16: Propose restructuring with sufficient evidence
- phil.loadSystem(system); run simulations and gather evidence. phil.propose(restructuring) with 5+ evidence items. result.recommendation is one of 'proceed', 'defer', 'reject'; result.reasoning is non-empty

## S17: Propose restructuring with insufficient evidence throws
- createPhilosopher({ evidenceRequired: 10 }); phil.propose(restructuring) with 3 evidence items throws error about insufficient evidence

## S18: Proposal recommendation based on viability
- Restructuring where all changes have viability > 0.7 and low impact. proposal.recommendation === 'proceed'

## S19: questions() returns all questions sorted correctly
- phil.question("levels"); phil.question("dimensions"); all questions returned, sorted by depth ('existential' first) then createdAt descending

## S20: simulations() sorted by viability descending
- Run simulate() for high-viability and low-viability hypotheses. phil.simulations()[0].viability >= phil.simulations()[1].viability

## S21: proposals() sorted by recommendation then createdAt
- Generate a 'reject' proposal and a 'proceed' proposal. phil.proposals()[0].recommendation === 'proceed'

## S22: question:raised event fires for each question
- let count = 0; phil.on("question:raised", () => count++); await phil.question("levels"); count === phil.questions().length

## S23: simulation:started and simulation:complete events fire
- let events = []; phil.on("simulation:started", () => events.push("started")); phil.on("simulation:complete", () => events.push("complete")); await phil.simulate(hyp); events[0] === "started"; events[1] === "complete"

## S24: destroy() clears all state
- phil.loadSystem(system); phil.question("levels"); phil.destroy(); phil.questions() throws (destroyed)

## S25: destroy() on destroyed philosopher throws
- phil.destroy(); phil.destroy() throws error
