# SPEC: evolver

## Purpose
The self-improvement engine. Optimizes the factory itself by forking build strategies, running A/B experiments (control vs variant), measuring compound effects, detecting regressions, selecting winners, and returning applicable strategy configs.

## Composed From (Level 6)
- `factory` — the system being optimized (used as the control)

## Composed From (Level 5)
- `agent` — strategy exploration

## Composed From (Level 4)
- `task-engine` — experiment orchestration
- `data-pipeline` — metrics collection and analysis
- `bug-detector` — regression detection after optimization

## Composed From (Level 3)
- `store` — experiment state and results

## Interface (pseudocode)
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

## Behavior
- experiment() runs an A/B test: control (current factory config) vs variant (hypothesis strategy)
- Control: builds test primitives with the factory's current builder agents
- Variant: builds test primitives using the hypothesis strategy overrides (builder, evaluator, thresholds)
- Scores: average of (score ?? (ok ? 1 : 0)) across all build results
- Winner determination: variant wins if improvement > regressionThreshold; control wins if improvement < -regressionThreshold; otherwise tie
- Regression detection: per-primitive comparison; if any primitive's score drops by more than regressionThreshold, it is recorded as a regression
- Strategy history: each experiment is recorded under its hypothesis name with running win rate and average improvement
- analyze() returns all strategy records sorted by avgImprovement descending
- apply() returns the StrategyConfig for a named strategy only if its most recent experiment was a variant win; returns null otherwise
- Bug detector monitors regression count and alerts on detected regressions
- Metrics pipeline records experiment results (hypothesis, control score, variant score, timestamp)
