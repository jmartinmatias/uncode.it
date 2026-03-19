# SCENARIOS: governor
# HOLDOUT

## S1: Govern a federation
- const gov = createGovernor({}); gov.govern(federation); no error thrown

## S2: Govern with no federation throws
- const gov = createGovernor({}); gov.govern() throws error about missing federation

## S3: Govern is idempotent
- gov.govern(federation); gov.govern(federation); no error, no restart

## S4: Evolve rules with sufficient evidence
- Provide 15 evidence items (ruleEvolutionThreshold default 10). const result = await gov.evolveRules(council, evidence); result.proposedRules.length > 0

## S5: Evolve rules with insufficient evidence throws
- Provide 3 evidence items. gov.evolveRules(council, evidence) throws about insufficient evidence

## S6: Rule weight adjustment capped at 0.2
- Provide evidence strongly suggesting a weight change. result.proposedRules.forEach(r => Math.abs(r.weight - originalWeight) <= 0.2)

## S7: Rule threshold adjustment capped at 0.1
- Provide score-drift evidence. result.proposedRules.forEach(r => Math.abs(r.threshold - originalThreshold) <= 0.1)

## S8: rule:evolved event fires on applied evolution
- gov.on("rule:evolved", handler); evolveRules with valid evidence that council accepts. handler called

## S9: rule:rejected event fires on rejected evolution
- gov.on("rule:rejected", handler); evolveRules where council validation rejects. handler called; result.applied === false

## S10: Resolve resource conflict with priority strategy
- const r = await gov.resolve({ type: "resource", parties: ["eco1", "eco2"], description: "CPU contention", priority: "high", id: "c1" }); r.strategy === "priority"

## S11: Resolve naming conflict with merge strategy
- const r = await gov.resolve({ type: "naming", parties: ["eco1", "eco2"], description: "duplicate name", priority: "medium", id: "c2" }); r.strategy === "merge"

## S12: Resolve conflict with no parties throws
- gov.resolve({ type: "resource", parties: [], description: "issue", priority: "low", id: "c3" }) throws

## S13: Resolve conflict with empty description throws
- gov.resolve({ type: "resource", parties: ["eco1"], description: "", priority: "low", id: "c4" }) throws

## S14: conflict:resolved event fires
- let events = []; gov.on("conflict:resolved", e => events.push(e)); resolve a conflict. events.length === 1

## S15: Audit all levels and languages
- const report = await gov.audit(); report.level === "all"; report.language === "all"; report.findings is an array

## S16: Audit specific level and language
- const report = await gov.audit(3, "typescript"); report.level === 3; report.language === "typescript"

## S17: Cascade risk detected in audit
- Set up primitives where L2 change breaks L4 dependent. const report = await gov.audit(); report.cascades.length >= 1; report.cascades[0].probability > 0.3

## S18: cascade:detected event fires during audit
- gov.on("cascade:detected", handler); audit with cascade risks. handler called

## S19: Overall health reflects worst finding
- Audit returns a finding with severity "critical". report.overallHealth === "critical"

## S20: Policies created after rule evolution
- gov.policies().length === 0; evolveRules successfully. gov.policies().length >= 1

## S21: Policies created after conflict resolution
- gov.policies().length before; resolve a conflict; gov.policies().length increased

## S22: stop() halts governing and preserves policies
- gov.govern(federation); evolveRules; gov.stop(). gov.policies().length > 0. No further automatic audits run.

## S23: stop() on stopped governor is no-op
- gov.stop(); gov.stop(); no error

## S24: Unsubscribe from events
- const unsub = gov.on("audit:complete", handler); unsub(); run audit; handler NOT called

## S25: audit:complete event fires
- gov.on("audit:complete", handler); await gov.audit(); handler called with report
