# SCENARIOS: observer
# HOLDOUT

## S1: Observe a single ecosystem
- const obs = createObserver({}); obs.observe(eco1); obs.patterns() returns [] initially (no cycles completed yet)

## S2: Observe null ecosystem throws
- const obs = createObserver({}); obs.observe(null) throws error about null/undefined ecosystem

## S3: Duplicate observe is idempotent
- const obs = createObserver({}); obs.observe(eco1); obs.observe(eco1); internal tracking has eco1 only once

## S4: Unobserve returns correct boolean
- const obs = createObserver({}); obs.observe(eco1); obs.unobserve(eco1) === true; obs.unobserve(eco1) === false

## S5: Detect composition pattern above threshold
- createObserver({ patternThreshold: 2 }); observe ecosystem where "pipeline" and "store" are composed together 3 times. After observation cycle, patterns() includes { primitives: ["pipeline", "store"], frequency: 3 }

## S6: Pattern below threshold not reported
- createObserver({ patternThreshold: 5 }); observe ecosystem where "pipeline" and "store" composed 2 times. patterns() returns []

## S7: Pattern tracks ecosystems
- Observe eco1 and eco2 both composing "agent" + "task-engine". patterns()[0].ecosystems includes both eco1 and eco2 names

## S8: Deprecation candidate insight generated
- createObserver({ deprecationThreshold: 2 }); observe ecosystem where primitive "legacy-parser" is used 1 time. insights() includes type: 'deprecation-candidate' referencing "legacy-parser"

## S9: Merge candidate insight from high-frequency pattern
- createObserver({ patternThreshold: 3 }); observe ecosystem with "validator" + "sanitizer" composed 10 times. insights() includes type: 'merge-candidate' with those primitives

## S10: Quality trend insight on declining build success
- Observe ecosystem where build success rate drops from 95% to 70% over the qualityWindow. insights() includes type: 'quality-trend' with severity: 'warning'

## S11: Anomaly detection on metric spike
- Observe ecosystem with at least five stable 100ms build times (with fewer, none can be flagged when the new build counts in the mean, see S21). Inject a build at 500ms. After cycle, event 'anomaly:detected' fires and insights() includes type: 'anomaly'

## S12: pattern:detected event fires
- let events = []; obs.on("pattern:detected", e => events.push(e)); trigger a new pattern detection. events.length === 1

## S13: insight:new event fires
- let events = []; obs.on("insight:new", e => events.push(e)); trigger a deprecation candidate. events.length >= 1

## S14: Unsubscribe from events
- const unsub = obs.on("pattern:detected", handler); unsub(); trigger pattern detection; handler NOT called

## S15: stop() halts observation but preserves data
- obs.observe(eco1); trigger cycles that detect patterns. obs.stop(). obs.patterns().length > 0 (data preserved). No new observation cycles run.

## S16: stop() then observe() resumes
- obs.stop(); obs.observe(eco2); observation cycles resume including eco2

## S17: stop() on stopped observer is no-op
- obs.stop(); obs.stop(); no error thrown

## S18: Insights sorted by severity then createdAt
- Generate a 'info' insight and a 'critical' insight. insights()[0].severity === 'critical'

## S19: Patterns sorted by frequency descending
- Detect pattern A (freq 5) and pattern B (freq 10). patterns()[0].frequency === 10

## S20: observation:cycle event fires each cycle
- let count = 0; obs.on("observation:cycle", () => count++); run 3 cycles. count === 3

## S21: Five scores or fewer never hold an outlier
- Observe ecosystem with scores 3, 3, 3, 3, 900. No score is reported as an outlier: of n scores none is more than √(n - 1) standard deviations from their mean, which is two at n = 5. Three is the fewest scores it computes for, six the fewest it can flag one among

## S22: Six scores can hold an outlier
- Observe ecosystem with scores 3, 3, 3, 3, 3, 900. The primitive with 900 is reported as an outlier, and no other
