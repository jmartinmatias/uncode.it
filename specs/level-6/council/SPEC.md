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

## Rules proved (29 Nov 2026)
Proved in Lean (`council_*` in `proofs/lean/Uncode/Level6.lean`) on a model of the scoring, in
hundredths: a member's evaluator gives a number, possibly out of range, or fails; its score is that
number held between 0 and 1, and 0 when it failed. A member passes when its score reaches its
threshold (the council's lens threshold when it has none). The council passes when the weighted
average reaches the aggregate threshold, or, when it asks for unanimity, when every member passes; a
council whose weights add up to 0 has an aggregate of 0. The feedback names the failing members.
The lens heuristics themselves (term matching, structure, size) are outside the model. The code is
tested against these rules.
- **A score is between 0 and 1, and a member that failed scores 0.**
- **The aggregate is between 0 and 1.**
- **A weight of 0 counts for nothing.**
- **A better score never turns a pass into a fail,** by the aggregate or by unanimity.
- **By unanimity the council passes exactly when every member does.**
- **The feedback names exactly the failing members.**

Choices made where the spec was silent or the three languages differed (29 Nov 2026): a score that
equals its threshold passes, with a slack of 10⁻⁹ for float rounding; a weight below 0 counts as 0;
each member is asked once (no retries by its agent).

### The code against the definition itself (29 Nov 2026)
`scripts/council_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/CouncilDiff.lean`), beside the council in Python, TypeScript and Go, with one to
five members whose evaluators give chosen scores (below 0, above 1, NaN, or a failure), random
weights (0 included) and thresholds, and unanimity now and then. The verdict, the aggregate (exactly,
as the weighted sum over the weights), the failing members, and that each member was asked once
must agree. In the test suite: 800 cases (216 pass), all three agree, and on two more seeds. Ten
planted faults were caught on 300 cases: in Python scores not held (27 disagreed), the member
threshold strict (39), the aggregate threshold strict (4), a weight of 0 counted as 1 (127), a
failure scored 1 (88), unanimity ignored (23); in TypeScript the agent's retry left on (92) and a
weight of 0 counted as 1 (130); in Go NaN let through (44, once the check gave NaN) and the
threshold strict (37).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **Python and TypeScript: every member was evaluated twice.**
- **Python and TypeScript: scores were not held between 0 and 1.**
- **TypeScript: a lone member that threw rejected the whole evaluation; the weights were matched by position.**
- **Python: the default thresholds were not the spec's; the feedback listed every member** (one existing test changed); **an async evaluator was refused.**
- **Go: a weight of 0 counted as 1; a panicking evaluator crashed the process; NaN went through; the scores came in a random order; there was no pass or fail.**
