# SPEC: evolver

## Purpose
The self-improvement engine. Optimizes the factory itself by forking build strategies, running A/B experiments (control vs variant), measuring compound effects, detecting regressions, selecting winners, and returning applicable strategy configs.

## Composed From (Level 6)
- `factory` — the system being optimized (used as the control)

## Composed From (Level 4)
- `task-engine` — experiment orchestration
(Corrected 30 Nov 2026: `agent` (strategy exploration), `data-pipeline` (metrics) and `bug-detector` (regression detection) were listed here until then, and no language's code used them; the TypeScript and Python code created or loaded them and never called them.)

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

## Rules proved (29 Nov 2026)
Proved in Lean (`evolver_*` in `proofs/lean/Uncode/Level6.lean`) on a model of the decision, in
hundredths and exactly: a build result counts as its score, else 1 when good and 0 when not; the
control and variant scores are the averages of their results (0 for none). The variant wins when
it beats the control by more than the regression threshold, the control likewise, else it is a
tie. A regression is a primitive whose variant score is below its control score by more than the
threshold. The history keeps every experiment; a strategy is applied only when the last experiment
of its hypothesis was a win of the variant. How the builds are made (the factory, the agents) is
outside the model. The code is tested against these rules.
- **The variant wins only by more than the threshold,** the control likewise, and a gap within it is a tie.
- **The same results on both sides are a tie.**
- **A regression is a primitive that drops by more than the threshold.**
- **A strategy is applied only when the last experiment of its hypothesis was a win of the variant;** a later tie or loss withdraws it.

Choices made (29 Nov 2026): the threshold is compared with a slack of 10⁻⁹, so float rounding
cannot turn a gap of exactly the threshold into a win; `analyze` puts equal averages in the order
the hypotheses were first tried. Python and Go, which ran experiments of many strategies, also have
the spec's A/B decision now (`record`, `analyze`, `apply`).

### The code against the definition itself (29 Nov 2026)
`scripts/evolver_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/EvolverDiff.lean`),
beside the evolver in Python, TypeScript and Go, on series of up to six experiments of up to three
hypotheses, with build results given (good or not, scores on the threshold's edge, missing scores,
empty sides). Every winner, the improvement (exactly, as an integer gap and scale), the regressions,
the order of `analyze` and what `apply` gives (the hypothesis's own strategy) must agree. In the test
suite: 800 cases, all three agree, and on two more seeds. Ten planted faults were caught on 300
cases: in Python no slack at the edge (4 disagreed), ties to the variant (39), regressions not
strict (51), a missing score as 0 (233), apply on any win (83), analyze worst first (226); in
TypeScript no slack (2) and apply giving an empty config (153, once the check looked at what apply
gives); in Go no slack for regressions (5) and analyze worst first (226).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **TypeScript: a variant was never evaluated** (it scored the lock threshold), **or was the control again;** its overrides were not applied.
- **TypeScript: `apply` gave an empty config; a gap of exactly the threshold could win by float rounding.**
- **Python and Go: no A/B experiment, `analyze` or `apply`; Python's default threshold was 0.05, not 0.1.**
