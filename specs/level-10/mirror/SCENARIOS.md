# SCENARIOS: mirror
# HOLDOUT

## S1: Attach a system successfully
- const m = createMirror({}); m.attach({ id: "sys1", name: "Router", decide: fn, context: {} }); no error thrown, system is monitored

## S2: Attach null system throws
- const m = createMirror({}); m.attach(null) throws error about null/undefined system

## S3: Attach system missing decide function throws
- const m = createMirror({}); m.attach({ id: "sys1", name: "Router" }) throws error about missing decide

## S4: Attach duplicate system id throws
- m.attach(sysA); m.attach({ id: sysA.id, name: "Other", decide: fn, context: {} }) throws error about duplicate id

## S5: Detach existing system returns true
- m.attach(sysA); m.detach("sysA") === true

## S6: Detach non-existent system returns false
- m.detach("nonexistent") === false

## S7: Detach restores original decide function
- const original = sysA.decide; m.attach(sysA); sysA.decide !== original (wrapped); m.detach("sysA"); sysA.decide === original

## S8: Detach during mid-decision throws
- m.attach(sysA); trigger sysA.decide() but pause mid-execution; m.detach("sysA") throws error about mid-decision

## S9: Decisions are traced after attach
- m.attach(sysA); sysA.decide("optionA"); m.journal().length >= 1; m.journal()[0].type === 'decision'

## S10: Reflect with no decisions returns empty result
- const m = createMirror({}); m.attach(sysA); const r = await m.reflect(); r.traces.length === 0; r.selfModelAccuracy === 0

## S11: Reflect traces causal chains up to traceDepth
- createMirror({ traceDepth: 3 }); attach system; make 5 decisions; const r = await m.reflect(); r.traces[0].deeperReasons.length <= 3

## S12: Reflect detects bias after 3+ similar decisions
- Attach system that always prefers the fastest option over the most accurate. Make 5 such decisions. const r = await m.reflect(); r.biasesDetected.length >= 1; r.biasesDetected[0].name includes "speed" or "performance" preference

## S13: Biases below threshold are not reported
- createMirror({ biasThreshold: 0.9 }); attach system with a mild preference; make 5 decisions. m.biases().length === 0 (too weak to report)

## S14: Blind spots detected from systematic absence
- Attach system that never considers security implications in any decision. Make 10 decisions. await m.reflect(); m.blindSpots().length >= 1; m.blindSpots()[0].description references security or safety

## S15: Journal entries accumulate chronologically
- m.attach(sysA); sysA.decide("a"); sysA.decide("b"); await m.reflect(); const j = m.journal(); j.length >= 3 (2 decisions + 1 reflection); j[0].timestamp <= j[1].timestamp

## S16: Journal pruning preserves bias/blindspot entries
- createMirror({ journalCapacity: 5 }); attach system; make 10 decisions triggering bias and blindspot detection. m.journal().length <= 5; m.journal().some(e => e.type === 'bias') === true

## S17: Events fire for decision tracing
- let traced = false; m.on("decision:traced", () => { traced = true; }); m.attach(sysA); sysA.decide("x"); traced === true

## S18: bias:detected fires only for new biases
- let count = 0; m.on("bias:detected", () => { count++; }); attach system with consistent bias; make 5 decisions; await m.reflect(); const firstCount = count; make 5 more similar decisions; await m.reflect(); count === firstCount (same bias strengthened, not re-detected)

## S19: Unsubscribe prevents handler invocation
- const unsub = m.on("decision:traced", handler); unsub(); m.attach(sysA); sysA.decide("x"); handler NOT called

## S20: Destroy clears all state
- m.attach(sysA); sysA.decide("x"); m.destroy(); m.journal() throws (destroyed); sysA.decide is restored to original

## S21: Destroy on destroyed mirror throws
- m.destroy(); m.destroy() throws error
