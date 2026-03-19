# SCENARIOS: evolver
# HOLDOUT

## S1: Variant wins experiment
- Factory with builder scoring 0.5. Hypothesis with builder scoring 0.95. const r = await e.experiment(hypothesis); r.winner === "variant"; r.improvement > 0; r.variantScore > r.controlScore

## S2: Control wins experiment
- Factory with builder scoring 0.9. Hypothesis with builder scoring 0.2. r.winner === "control"; r.improvement < 0

## S3: Tie when scores are close
- Factory and hypothesis both score ~0.7 (within regressionThreshold). r.winner === "tie"

## S4: Regression detection
- Control: primitive "a" scores 0.9, "b" scores 0.8. Variant: "a" scores 0.95, "b" scores 0.5. r.regressions.length >= 1; regressions[0] mentions "b"

## S5: No regressions when variant improves everything
- Control: all primitives score 0.6. Variant: all primitives score 0.9. r.regressions.length === 0

## S6: Strategy history accumulates
- Run experiment("strategy-A") twice. e.analyze() returns record for "strategy-A" with experiments.length === 2 and computed winRate

## S7: analyze() sorts by avgImprovement
- Run experiment for "good" (improvement +0.3) and "bad" (improvement -0.2). const records = e.analyze(); records[0].name === "good"; records[1].name === "bad"

## S8: apply() returns config for winning strategy
- Run experiment where variant wins. const config = e.apply(hypothesis.name); config !== null

## S9: apply() returns null for losing strategy
- Run experiment where control wins. const config = e.apply(hypothesis.name); config === null

## S10: apply() returns null for unknown strategy
- e.apply("nonexistent") === null

## S11: Multiple primitives tested
- evolver with testPrimitives: ["a", "b", "c"]. Experiment runs all three. r.controlResults.length === 3; r.variantResults.length === 3

## S12: Win rate calculation
- Run 3 experiments for same strategy: variant wins twice, control wins once. Record winRate === 2/3.

## S13: Average improvement calculation
- Three experiments with improvements: +0.2, +0.1, -0.3. avgImprovement === 0.0 (within floating point tolerance)

## S14: Hypothesis with only lockThreshold override
- Hypothesis strategy with just lockThreshold: 0.5 (no builder override). Experiment still runs; variant uses factory's default builder.

## S15: Experiment with builder that throws
- Hypothesis with builder that throws Error("broken"). Variant results have ok: false. Winner is likely "control".
