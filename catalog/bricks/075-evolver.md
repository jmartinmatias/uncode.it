# 075 · evolver

Level 6 (Factory) · family: Self-building · introduced 2026-03-19

## What it is

The self-improvement engine. Optimizes the factory itself by forking build strategies, running A/B experiments (control vs variant), measuring compound effects, detecting regressions, selecting winners, and returning applicable strategy configs.

## Interface

```
evolver(factoryInstance, config) -> Evolver

Config:
  testLang: string                (language to test on, default "typescript")
  testLevel: number               (level to test on, default 0)
  testPrimitives: string[]        (primitives to test, default ["test-primitive"])
  regressionThreshold: number     (delta below which variant regresses, default 0.1)

Hypothesis:
  name: string
  description: string
  strategy: StrategyConfig

StrategyConfig:
  builderOverride: (lang, level, primitive) -> Agent
  evaluatorOverride: (lang, level, primitive) -> Agent
  maxRetries: number
  lockThreshold: number

evolver.experiment(hypothesis)  -> Promise<ExperimentResult>
evolver.analyze()               -> StrategyRecord[]
evolver.apply(winnerName)       -> StrategyConfig | null

ExperimentResult:
  hypothesis: string
  controlScore: number
  variantScore: number
  improvement: number             (positive = variant is better)
  controlResults: BuildResult[]
  variantResults: BuildResult[]
  winner: 'control' | 'variant' | 'tie'
  regressions: string[]

StrategyRecord:
  name: string
  experiments: ExperimentResult[]
  winRate: number
  avgImprovement: number
```

## Built from

Imports, in the TypeScript code: [task-engine](070-task-engine.md) (level 4), [agent](071-agent.md) (level 5).

## Used by

No other brick imports it.

## Rules proved

4 theorems in `proofs/lean/Uncode/Level6.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `evolver_winner_needs_the_threshold`: The variant wins only by more than the threshold, and the control likewise: they never both win, and a gap within the threshold is a tie.
- `evolver_same_is_tie`: With the same results on both sides, the experiment is a tie.
- `evolver_regression_is_a_drop`: Every brick reported as a regression has a variant score below its control score by more than the threshold.
- `evolver_apply_needs_the_last_win`: A strategy is applied only when the last experiment of its hypothesis was a win of the variant; a later tie or loss withdraws it.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-6/evolver` |
| Python | `implementations/python/level-6/evolver` |
| Go | `implementations/go/level-6/evolver` |
| Rust | `implementations/rust/level-6/src/evolver.rs` |
| lunna | `implementations/lunna/level-6/evolver.lunna` |
| Reasoning pattern | `implementations/reasoning/level-6/evolver` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/evolver_diff.py`, 800 cases.

## Faults found

8 rows in `BUGS.md`: 5 failed the spec as it stood, 1 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 354 to 359, 502, 841.

## Spec

`specs/level-6/evolver/SPEC.md`, `specs/level-6/evolver/SCENARIOS.md`
