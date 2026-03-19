# SCENARIOS: federation
# HOLDOUT

## S1: Add and list factories
- const fed = federation(); fed.addFactory("ts-factory", f1, { languages: ["typescript"], levels: [0,1] }); fed.factories() includes "ts-factory"

## S2: Route request to matching factory
- Add factory with languages: ["typescript"]. const r = await fed.route({ lang: "typescript", level: 0, primitive: "identity" }); r.ok === true (assuming factory build succeeds)

## S3: Route fails when no factory matches language
- Add factory with languages: ["python"]. const r = await fed.route({ lang: "rust", level: 0, primitive: "identity" }); r.ok === false; r.error mentions "No factory available"

## S4: Duplicate factory name throws
- fed.addFactory("a", f1, caps); fed.addFactory("a", f2, caps) throws "already exists"

## S5: Empty factory name throws
- fed.addFactory("", f1, caps) throws error about non-empty string

## S6: Factory with no languages throws
- fed.addFactory("bad", f1, { languages: [], levels: [0] }) throws error about declaring at least one language

## S7: Pool full throws
- federation({ maxFactories: 1 }); add one factory; add second throws "Pool is full"

## S8: removeFactory returns correct boolean
- fed.addFactory("x", f, caps); fed.removeFactory("x") === true; fed.removeFactory("x") === false

## S9: factory:added and factory:removed events
- let events = []; fed.on("factory:added", e => events.push(e)); fed.addFactory("a", f, caps); events.length === 1; events[0].name === "a"

## S10: Load-based routing prefers less-busy factory
- federation({ routingStrategy: "load" }); add factory "a" and "b" with same capabilities. Route 3 requests (all go to "a" or round-robin). Factory with fewer builds gets selected next.

## S11: Offline factory excluded from routing
- Add factory, manually set its health to "offline". Route request -> does not select that factory.

## S12: Broadcast health-check sets healthy
- Add factory. broadcast({ type: "health-check", payload: {} }). Result: applied === true for that factory.

## S13: Broadcast failure marks factory degraded
- Add factory whose status() throws. broadcast({ type: "health-check", payload: {} }). Result: applied === false; factory health becomes "degraded".

## S14: status() aggregates correctly
- Add 2 factories (both healthy). fed.status().factories === 2; fed.status().healthy === 2; fed.status().totalBuilds === 0. Route a request. fed.status().totalBuilds === 1.

## S15: Unsubscribe from events
- const unsub = fed.on("request:routed", handler); unsub(); route a request; handler NOT called

## S16: destroy() clears everything
- Add factories, subscribe to events. fed.destroy(). fed.factories().length === 0; fed.status().factories === 0

## S17: Domain routing boost
- federation({ routingStrategy: "domain" }); add factory "generic" (no domain) and factory "finance" (domain: "finance"). Route { domain: "finance" } -> selects "finance" factory.

## S18: Route emits request:completed on success
- let completed = false; fed.on("request:completed", () => { completed = true }); route a successful request; completed === true
