# SPEC: council

## Purpose
The 5-agent evaluation engine. Each council member is an L5 agent with a specialized lens (correctness, style, completeness, performance, composability). Reads code + spec + language, produces per-lens scores, and synthesizes actionable feedback for retry.

## Composed From (Level 5)
- `agent` — each council member is an agent with a specialized evaluation lens

## Composed From (Level 4)
- `task-engine` — parallel evaluation workflow
- `event-bus` — score aggregation

## Composed From (Level 3)
- `pipeline` — evaluate -> synthesize -> retry flow

## Interface (pseudocode)
```
council(config) -> Council

Config:
  lensThreshold: number         (pass threshold per lens, default 0.6)
  aggregateThreshold: number    (pass threshold for overall, default 0.7)
  members: CouncilMemberConfig[] (custom members; defaults to all 5 lenses)

CouncilMemberConfig:
  lens: CouncilLens             ('correctness' | 'style' | 'completeness' | 'performance' | 'composability')
  weight: number                (weight in aggregate scoring, default 1)
  evaluate: (code, spec, lang) -> LensScore  (custom evaluator, optional)

council.evaluate(code, spec, lang)  -> Promise<EvaluationResult>
council.synthesize(scores)          -> string

LensScore:
  lens: CouncilLens
  score: number        (0-1)
  feedback: string
  pass: boolean

EvaluationResult:
  scores: LensScore[]
  aggregate: number    (weighted average 0-1)
  pass: boolean
  feedback: string     (synthesized feedback for retry)
```

## Lenses

### correctness
Checks whether the code implements the spec requirements. Matches key terms from the spec against the code. Penalizes missing or mismatched functionality.

### style
Checks structural quality: exports, types/interfaces, documentation comments, function definitions. Rewards well-structured, idiomatic code.

### completeness
Evaluates code coverage relative to spec complexity. Compares code size against spec word count as a proxy for implementation thoroughness.

### performance
Scans for performance anti-patterns: nested loops, unbounded recursion, large memory allocations. Penalizes each detected issue.

### composability
Checks for composable design: exports, type/interface definitions, pure functions, minimal global mutable state. Rewards modular, reusable code.

## Behavior
- All 5 lenses evaluate in parallel via task-engine
- Each lens produces a LensScore with score (0-1), feedback, and pass/fail
- Pass/fail per lens is determined by lensThreshold (default 0.6)
- Aggregate score is the weighted average of all lens scores
- Overall pass/fail is determined by aggregateThreshold (default 0.7)
- synthesize() produces human-readable feedback listing only failing lenses with their scores and specific improvement guidance
- If all lenses pass, synthesize returns "All evaluation criteria met."
- Custom members can override the default evaluators or adjust weights
- If a member agent fails during evaluation, that lens falls back to score 0 with a failure feedback message
- Score events are published to the event bus for aggregation
