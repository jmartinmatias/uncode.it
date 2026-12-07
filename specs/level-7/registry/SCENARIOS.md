# SCENARIOS: registry
# HOLDOUT

## S1: Publish and resolve a primitive
- const reg = registry(); reg.publish({ name: "identity", level: 0, lang: "typescript", version: 1, composesFrom: [], tags: ["core"], description: "Returns input" }); const entry = reg.resolve("identity", "typescript"); entry !== null; entry.primitive.name === "identity"

## S2: Find by semantic query
- Publish primitives "router" (tags: ["http", "routing"]) and "cache" (tags: ["storage"]). reg.find("http routing") returns array containing "router" but not "cache"

## S3: Find returns empty for no match
- reg.find("quantum-entanglement-validator"); result.length === 0

## S4: Publish validates name -- empty throws
- reg.publish({ name: "", ... }) throws "non-empty"

## S5: Publish validates name -- colon throws
- reg.publish({ name: "foo:bar", ... }) throws about ":"

## S6: Publish validates level -- out of range throws
- reg.publish({ name: "x", level: 99, ... }) throws "between 0 and 10"

## S7: Dependency graph -- dependents tracked
- Publish "store" (composesFrom: []). Publish "cache" (composesFrom: ["store"]). reg.dependents("store") includes "cache"

## S8: checkBreaking detects removed dependencies
- Publish "pipeline" composing from ["store", "cache"]. Publish "dashboard" composing from ["pipeline"]. reg.checkBreaking("pipeline", ["store"]) returns BreakingChange mentioning "dashboard" and "cache" removal

## S9: checkBreaking returns empty when no breaking changes
- reg.checkBreaking("pipeline", ["store", "cache"]) returns []

## S10: Deprecate hides from find and resolve
- Publish "old-router". reg.deprecate("old-router") === true. reg.resolve("old-router") === null. reg.find("old-router").length === 0

## S11: Deprecate returns false for unknown
- reg.deprecate("nonexistent") === false

## S12: list() excludes deprecated
- Publish "a" and "b". Deprecate "a". reg.list() contains "b" but not "a"

## S13: status() counts correctly
- Publish 3 primitives, deprecate 1. reg.status().totalPrimitives === 3; reg.status().deprecated === 1

## S14: Search cache -- second find is cached
- let hits = 0; reg.on("search:hit", () => hits++); reg.find("router"); reg.find("router"); hits === 2 (both return results from cache on second call)

## S15: Publish invalidates search cache
- reg.find("router") returns []. Publish "router". reg.find("router") returns the new entry (cache was invalidated).

## S16: Resolve without lang returns first match
- Publish "identity" for "typescript" and "python". reg.resolve("identity") returns one of them (not null).

## S17: Defensive copy -- mutating returned entry doesn't affect catalog
- const entry = reg.publish(metadata); entry.dependents.push("hacked"); reg.resolve(metadata.name).dependents.length === 0

## S18: breaking:detected event emitted
- let detected = false; reg.on("breaking:detected", () => { detected = true }); checkBreaking with removed dependency; detected === true

## S19: Query length capped
- reg.find("a".repeat(2000)) does not throw; query is truncated internally

## S20: MaxResults limits output
- registry({ maxResults: 2 }); publish 5 matching primitives; reg.find("matching-query").length <= 2

## S21: The start of a word matches (7 Dec 2026)
- Publish "gate" (description "Asks for approval before an action runs") and "identity". reg.find("approve") returns "gate". reg.find("valid") returns an entry described with "validator". reg.find("id") returns [] ("id" has fewer than five characters and is not "identity").

## S22: A rare word weighs more than a common one
- Publish three entries whose descriptions hold "a" and "that", then one that holds "survives" and "crash". reg.find("log that survives a crash") lists the last one first: with 4 live entries "that" and "a" weigh 1 each (4 div 3), "survives" and "crash" 4 each (4 div 1).

## S23: A search for a name lists that entry first
- Publish "fallback" (description "what to do when a retry gives up"), then "retry". reg.find("retry") returns "retry" before "fallback": the word counts twice in a name.

## S24: Any change of the catalog makes a cached search stale
- Publish "a1" (description "red") and "b1" ("blue"). reg.find("red blue") returns a1, b1. Publish "c1" and "d1" (both "red"). reg.find("red blue") returns b1, a1, c1, d1. Deprecate "c1" and "d1". reg.find("red blue") returns a1, b1.
