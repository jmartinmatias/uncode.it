# SCENARIOS: genesis
# HOLDOUT

## S1: Analyze domain with known primitives
- const g = genesis({ knownPrimitives: ["router", "cache", "store"] }); const a = g.analyze("Build a router with cache. Store user data."); a.subsystems.length >= 2; a.coverage > 0; a.subsystems.some(s => s.mappedPrimitives.includes("router"))

## S2: Analyze domain with no matching primitives
- genesis({ knownPrimitives: [] }); const a = g.analyze("Build a quantum flux capacitor"); a.coverage === 0; a.gaps.length > 0

## S3: Analyze empty spec throws
- g.analyze("") throws "non-empty"
- g.analyze("   ") throws "non-empty"

## S4: Domain name extraction
- g.analyze("E-commerce Platform. Users buy products."); analysis.domain starts with "E-commerce Platform" (sanitized)

## S5: Domain name capped at 50 chars
- g.analyze("A".repeat(100) + ". Details here."); analysis.domain.length <= 50

## S6: Spawn creates a factory
- const sf = await g.spawn("Build a router system"); sf.factory !== undefined; sf.domain is a string; sf.name includes "factory-"

## S7: Spawn uses existing analysis
- const a = g.analyze("Build something"); const sf = await g.spawn("Build something", undefined, a); sf.analysis === a (or equivalent)

## S8: Spawn with empty spec throws
- await g.spawn("") throws "non-empty"

## S9: Spawn respects maxSpawned limit
- genesis({ maxSpawned: 1 }); await g.spawn("domain 1"); await g.spawn("domain 2") throws "Maximum spawned"

## S10: spawned() returns all spawned factories
- await g.spawn("domain A"); await g.spawn("domain B"); g.spawned().length === 2

## S11: status() aggregates correctly
- await g.spawn("Build a router with cache"); const s = g.status(); s.spawned === 1; s.totalSubsystems > 0

## S12: factory:spawning and factory:spawned events
- let events = []; g.on("factory:spawning", e => events.push("spawning")); g.on("factory:spawned", e => events.push("spawned")); await g.spawn("Build a thing"); events includes "spawning" and "spawned" in order

## S13: primitive:mapped events during analyze
- let mapped = []; g.on("primitive:mapped", e => mapped.push(e.primitive)); g.analyze("Build a router"); mapped includes "router"

## S14: primitive:gap events during analyze
- let gaps = []; g.on("primitive:gap", e => gaps.push(e.gap)); genesis({ knownPrimitives: [] }).analyze("Build an unknown system"); gaps.length > 0

## S15: destroy() clears state
- await g.spawn("domain"); g.destroy(); g.spawned().length === 0; g.status().spawned === 0

## S16: Spawned factory is functional
- const sf = await g.spawn("Build a system"); typeof sf.factory.build === "function"; typeof sf.factory.status === "function"

## S17: Unsubscribe from events
- const unsub = g.on("factory:spawned", handler); unsub(); await g.spawn("domain"); handler NOT called

## S18: Gap primitives populate factory config
- genesis({ knownPrimitives: ["router"] }); const sf = await g.spawn("Build an authentication system with encryption"); sf.factory is configured with gap-derived primitives (not just "domain-core")

## S19: Coverage calculation accuracy
- genesis with knownPrimitives: ["router", "cache"]. Analyze "Build a router. Configure cache. Handle payments." (3 subsystems, 2 mapped). coverage === 2/3.

## S20: Extra config overrides factory template
- const sf = await g.spawn("domain", { maxRetries: 5 }); spawned factory uses maxRetries: 5
