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

These names are in every language since 30 Nov 2026, beside the names the code already had (add and
remove ecosystem, analyze or `Observe`, start). Two differences stay. In Go, observe(ecosystem) is
`AddEcosystem`, because `Observe` was already the name of an analysis. In Python and Go, which run
no observation cycle of their own, `stop` does nothing. `patterns()` and `insights()` are those of
the last analysis.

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

## Rules proved (29 Nov 2026)
Proved in Lean (`observer_*` in `proofs/lean/Uncode/Level8.lean`) on a model of what is observed:
the primitives of the observed ecosystems, one ecosystem after the other, each a context of
composition with its name, what it composes from, its tags, its score and whether it is deprecated.
Time (the quality window, the poll interval), quality trends, the events and the insight records
are outside the model. The code is tested against these rules.
- **A pattern is exactly a pair of two different primitives that at least `patternThreshold` contexts compose from;** its frequency is how many do.
- **The patterns come most frequent first** (ties in the order of the names).
- **A merge candidate is exactly a pattern seen in more than twice `patternThreshold` whose two primitives share a tag** (the overlapping responsibility).
- **A deprecation candidate is exactly a live primitive that fewer than `deprecationThreshold` observed primitives compose from.**
- **A score is an outlier when it is more than two standard deviations from the mean of at least three scores;** no common shift of the scores changes that, and it never happens when all scores are equal.

Choices made (29 Nov 2026): a context is an observed primitive, and its composition counts each
primitive once; a primitive "shares responsibilities" with another when some tag is on both; usage
is counted from what the observed primitives compose from; the mean and the deviation are over all
the scores observed now (the spec's rolling window is not modelled), compared exactly as
(n x - S)² > 4 (n Q - S²). In Go a score of 0 or less is no score.

### The code against the definition itself (29 Nov 2026)
`scripts/observer_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/ObserverDiff.lean`),
beside the observer in Python, TypeScript and Go, on random ecosystems (primitives listed twice in a
composition, tags, scores close together with the odd one far off, four equal scores and one other,
which puts that one at exactly two deviations, deprecated primitives) observed, observed again and
unobserved. The patterns with their frequency and ecosystems, the merge candidates, the deprecation
candidates and the outliers must agree. In the test suite: 800 cases, all three agree, and on two
more seeds. The old code agreed on 431 cases of 800 in Python (and failed on 174 more: a pair of
one), 467 in TypeScript, and failed in Go. Of 19 planted faults, 17 were caught on 300 cases; the
two missed change nothing that can be seen: a Python condition that two scores are not enough (two
scores are never two deviations apart), and TypeScript's early return on observing again.

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **All three: merge and deprecation candidates did not follow the spec; the threshold was 2, not 3.**
- **Python and TypeScript: a primitive listed twice made a pattern with itself. Go: a pattern counted ecosystems, not compositions, and came in a random order.**
- **Python and Go: no score was looked at as an outlier. TypeScript: observing an ecosystem twice was an error.**
