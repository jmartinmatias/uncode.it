# SPEC: observer

## Purpose
Meta-analysis across ecosystems. Watches all factories and ecosystems, detects composition patterns, identifies merge and deprecation candidates, and surfaces actionable insights about code quality trends across the entire system.

## Composed From (Level 7)
- `registry` — access to all registered primitives and their metadata across ecosystems

## Composed From (Level 6)
- `council` — evaluation criteria used to assess quality trends

## Composed From (Level 4)
- `data-pipeline` — ingestion and aggregation of metrics from all observed ecosystems
- `event-bus` — real-time event stream from factories and ecosystems

## Composed From (Level 3)
- `monitor` — health and performance monitoring of observed targets

## Interface (pseudocode)
```
createObserver(options) -> Observer

Options:
  ecosystems: Ecosystem[]                (initial ecosystems to observe)
  patternThreshold: number               (minimum co-occurrence count to flag a pattern, default 3)
  deprecationThreshold: number           (max usage count below which a primitive is a deprecation candidate, default 1)
  qualityWindow: number                  (time window in ms for trend analysis, default 86400000 / 24h)
  pollInterval: number                   (ms between observation cycles, default 60000)

observer.observe(ecosystem)              -> void
observer.unobserve(ecosystem)            -> boolean
observer.patterns()                      -> CompositionPattern[]
observer.insights()                      -> Insight[]
observer.on(event, handler)              -> unsubscribe
observer.stop()                          -> void

CompositionPattern:
  primitives: string[]           (the primitives frequently composed together)
  frequency: number              (how many times this composition was observed)
  ecosystems: string[]           (which ecosystems exhibit this pattern)
  firstSeen: number              (timestamp)
  lastSeen: number               (timestamp)

Insight:
  type: 'merge-candidate' | 'deprecation-candidate' | 'quality-trend' | 'anomaly'
  description: string
  evidence: Evidence[]
  severity: 'info' | 'warning' | 'critical'
  createdAt: number

Evidence:
  source: string                 (ecosystem or factory name)
  metric: string                 (what was measured)
  value: number | string
  timestamp: number

Events:
  'pattern:detected'             (new composition pattern found)
  'pattern:updated'              (existing pattern frequency changed)
  'insight:new'                  (actionable insight generated)
  'anomaly:detected'             (unexpected deviation in metrics)
  'observation:cycle'            (one observation cycle completed)
```

## Behavior
- observe() registers an ecosystem for monitoring; throws if ecosystem is null/undefined
- observe() can be called multiple times to add ecosystems incrementally
- Duplicate observe() calls for the same ecosystem are idempotent (no error, no duplicate tracking)
- unobserve() removes an ecosystem from monitoring; returns true if it was being observed, false otherwise
- Each observation cycle iterates all observed ecosystems, collects primitive usage data, and updates pattern/insight state
- patterns() returns all detected composition patterns sorted by frequency descending
- A composition pattern is detected when two or more primitives appear together in at least `patternThreshold` distinct build or composition contexts
- Patterns track which ecosystems exhibit them and when they were first/last seen
- insights() returns all generated insights sorted by severity (critical > warning > info), then by createdAt descending
- Merge candidates are generated when a composition pattern's frequency exceeds 2x the patternThreshold and the primitives share overlapping responsibilities
- Deprecation candidates are generated when a primitive's total usage across all observed ecosystems falls below deprecationThreshold within the qualityWindow
- Quality trends are generated when a metric (build success rate, council scores, test pass rate) shows a consistent upward or downward slope over the qualityWindow
- Anomalies are detected when a metric deviates more than 2 standard deviations from its rolling mean
- stop() halts all observation cycles, but preserves accumulated patterns and insights
- Calling observe() after stop() resumes observation
- stop() on an already-stopped observer is a no-op
- Events are emitted synchronously within the observation cycle that triggers them
- on() returns an unsubscribe function; calling it prevents future handler invocations
