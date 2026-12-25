# 082 · observer

Level 8 (Intelligence) · family: Reflection · introduced 2026-03-19

## What it is

Meta-analysis across ecosystems. Watches all factories and ecosystems, detects composition patterns, identifies merge and deprecation candidates, and surfaces actionable insights about code quality trends across the entire system.

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

15 theorems in `proofs/lean/Uncode/Level8.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `observer_pattern_exact`: A pattern is exactly a pair of two different names, the smaller first, that at least `th` contexts compose from.
- `observer_patterns_ranked`: The patterns come most frequent first.
- `observer_frequency_counts`: A pattern's frequency is the number of contexts that compose from both.
- `observer_merge_exact`: A merge candidate is a pattern seen in more than twice `th` contexts whose two primitives share a tag.
- `observer_deprecation_exact`: A deprecation candidate is exactly the name of a live primitive used by fewer than `th` contexts.
- `observer_outlier_shift`: The outliers do not change when every score moves by the same amount.
- `observer_no_outlier_when_equal`: When every score is the same there is no outlier.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-8/observer` |
| Python | `implementations/python/level-8/observer` |
| Go | `implementations/go/level-8/observer` |
| Rust | `implementations/rust/level-8/src/observer.rs` |
| lunna | `implementations/lunna/level-8/observer.lunna` |
| Reasoning pattern | `implementations/reasoning/level-8/observer` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/observer_diff.py`, 800 cases.

## Faults found

16 rows in `BUGS.md`: 8 failed the spec as it stood, 4 were choices where the spec was silent, 3 were missing parts, 1 were wrong statements in the spec. Rows 392 to 400, 405, 425, 439, 497, 715, 768, 833.

## Spec

`specs/level-8/observer/SPEC.md`, `specs/level-8/observer/SCENARIOS.md`
