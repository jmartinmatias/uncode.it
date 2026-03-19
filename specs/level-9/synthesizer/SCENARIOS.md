# SCENARIOS: synthesizer
# HOLDOUT

## S1: Add a domain successfully
- const syn = createSynthesizer({}); syn.addDomain({ id: "music", name: "Music Theory", primitives: [...], relationships: [...], axioms: [...] }); no error thrown, 'domain:added' event fires

## S2: Add null domain throws
- const syn = createSynthesizer({}); syn.addDomain(null) throws error about null/undefined domain

## S3: Add domain missing id throws
- const syn = createSynthesizer({}); syn.addDomain({ name: "Music" }) throws error about missing id

## S4: Duplicate addDomain overwrites
- syn.addDomain({ id: "d1", name: "V1", primitives: [p1] }); syn.addDomain({ id: "d1", name: "V2", primitives: [p1, p2] }); domain "d1" now has 2 primitives and name "V2"

## S5: Remove existing domain returns true
- syn.addDomain(domainA); syn.removeDomain("domainA") === true

## S6: Remove non-existent domain returns false
- syn.removeDomain("nonexistent") === false

## S7: Remove domain during active synthesis throws
- syn.addDomain(domainA); syn.addDomain(domainB); syn.synthesize("domainA", "domainB") (in progress); syn.removeDomain("domainA") throws

## S8: Synthesize with unregistered domain throws
- syn.addDomain(domainA); syn.synthesize("domainA", "unknown") throws error about domain not found

## S9: Synthesize detects isomorphism between two domains
- Register domainA with primitives [compose, pipe] having 'composes' relationships and domainB with primitives [mix, layer] having 'composes' relationships. synthesize() returns result with isomorphisms.length >= 1 where mappings include compose<->mix

## S10: Synthesize identifies gaps
- Register domainA with primitives [state, transition, guard] and domainB with primitives [state, transition] (no guard equivalent). synthesize() returns result with gaps including { domain: "domainA", primitive: "guard" }

## S11: Abstractions generated from isomorphism
- Two domains with strong structural isomorphism (strength >= 0.3). synthesize() returns abstractions where at least one has sourceIsomorphism !== null

## S12: Abstractions generated from gap
- Two domains where one has a concept the other lacks (gap potential >= 0.4). synthesize() returns abstractions where at least one has sourceGap !== null

## S13: Low-novelty abstractions filtered out
- createSynthesizer({ noveltyThreshold: 0.9 }); synthesize two highly similar domains. result.abstractions may be empty because all candidates score below 0.9 novelty

## S14: maxAbstractions caps output
- createSynthesizer({ maxAbstractions: 3 }); synthesize two rich domains that could yield 10+ abstractions. result.abstractions.length <= 3

## S15: abstractions() returns all across runs sorted by composite score
- Run synthesize(A, B) yielding 2 abstractions, then synthesize(A, C) yielding 3 abstractions. syn.abstractions().length === 5, sorted by composite score descending

## S16: evaluate() scores an abstraction
- syn.synthesize(A, B); const abs = syn.abstractions()[0]; const ev = await syn.evaluate(abs); ev.novelty >= 0 && ev.novelty <= 1; ev.reasoning is a non-empty string

## S17: evaluate() with unknown abstraction throws
- syn.evaluate({ id: "nonexistent" }) throws error about abstraction not found

## S18: Events fire in correct order during synthesis
- let events = []; syn.on("synthesis:started", () => events.push("started")); syn.on("abstraction:discovered", () => events.push("discovered")); syn.on("synthesis:complete", () => events.push("complete")); await syn.synthesize(A, B); events[0] === "started"; events[events.length - 1] === "complete"

## S19: Unsubscribe prevents handler invocation
- const unsub = syn.on("domain:added", handler); unsub(); syn.addDomain(domainA); handler NOT called

## S20: destroy() clears all state
- syn.addDomain(A); syn.addDomain(B); await syn.synthesize("A", "B"); syn.destroy(); syn.abstractions() throws (destroyed)

## S21: destroy() on destroyed synthesizer throws
- syn.destroy(); syn.destroy() throws error
