# 074 · council

Level 6 (Factory) · family: Self-building · introduced 2026-03-19

## What it is

The 5-agent evaluation engine. Each council member is an L5 agent with a specialized lens (correctness, style, completeness, performance, composability). Reads code + spec + language, produces per-lens scores, and synthesizes actionable feedback for retry.

## Interface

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

## Built from

Imports, in the TypeScript code: [event-bus](068-event-bus.md) (level 4), [task-engine](070-task-engine.md) (level 4), [agent](071-agent.md) (level 5).

## Used by

No other brick imports it.

## Rules proved

8 theorems in `proofs/lean/Uncode/Level6.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `council_score_in_range`: A score is between 0 and 100, and a member that failed scores 0.
- `council_aggregate_in_range`: The aggregate is between 0 and 1: the weighted sum is at most 100 times the weights.
- `council_zero_weight_no_effect`: A member of weight 0 counts for nothing in the aggregate.
- `council_better_score_keeps_pass`: A better score never turns a pass into a fail: raising one member's score keeps a passing council passing, by the aggregate or by unanimity.
- `council_unanimous`: By unanimity, the council passes exactly when every member does.
- `council_feedback_names_the_failing`: The feedback names exactly the failing members.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-6/council` |
| Python | `implementations/python/level-6/council` |
| Go | `implementations/go/level-6/council` |
| Rust | `implementations/rust/level-6/src/council.rs` |
| lunna | `implementations/lunna/level-6/council.lunna` |
| Reasoning pattern | `implementations/reasoning/level-6/council` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/council_diff.py`, 800 cases.

## Faults found

11 rows in `BUGS.md`: 6 failed the spec as it stood, 4 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 334 to 344.

## Spec

`specs/level-6/council/SPEC.md`, `specs/level-6/council/SCENARIOS.md`
