---
reviewed: 2026-03-27
---

# Pipeline — Reasoning Pattern

## Pattern
Multi-stage analysis with error handling, validation, and rollback at each stage — an assembly line for reasoning.

## Structure
```
Given: A complex analysis that decomposes into ordered stages, each transforming the output of the previous
Apply: Chain stages with inter-stage validation, per-stage error handling, and rollback on failure
Yield: A robust multi-step analysis where failures are localized, diagnosed, and recoverable
```

## When to Use
- When a complex task naturally breaks into sequential stages
- When you need to know exactly which stage failed and why
- When partial progress should be reversible on failure
- When each stage should be independently testable and observable

## How It Works
1. Define stages in order, each named and each a self-contained transformation
2. Optionally validate between stages: does this stage's output meet the next stage's expectations?
3. Run the input through stage 1, then stage 2 with stage 1's output, and so on
4. If any stage fails: stop the pipeline, report which stage failed with its input and error
5. If rollback functions are defined: execute them in reverse order for all completed stages

## Example
You're conducting due diligence on a potential acquisition:

1. **Stage: "Financial Analysis"** — Input: raw financials. Output: normalized financial model. Validate: are all required line items present? Rollback: discard partial model.
2. **Stage: "Market Assessment"** — Input: financial model. Output: market-contextualized valuation. Validate: is the valuation within reasonable bounds?
3. **Stage: "Legal Review"** — Input: valuation + legal docs. Output: risk-assessed deal terms. Validate: are there deal-breakers?
4. **Stage: "Integration Planning"** — Input: deal terms. Output: 100-day integration plan. Validate: is the plan achievable with current resources?
5. **Stage: "Board Recommendation"** — Input: integration plan. Output: go/no-go recommendation with supporting evidence.

If Legal Review fails (discovers undisclosed liability): pipeline stops at stage 3. PipelineError: { stage: "Legal Review", input: the valuation, error: "undisclosed $50M liability" }. You don't waste time on integration planning or board preparation. Rollback: retract the preliminary valuation shared with stakeholders.

**runDry:** Before executing, you can list the stages — "Financial Analysis, Market Assessment, Legal Review, Integration Planning, Board Recommendation" — to verify the plan makes sense.

## Failure Modes
- Wrong stage order: stages depend on outputs that haven't been produced yet
- Missing validation: garbage output from one stage silently corrupts the next
- Incomplete rollback: partial cleanup that leaves the system in an inconsistent state
- Monolithic stages: stages so large they defeat the purpose of decomposition
- Over-decomposition: so many tiny stages that the pipeline itself becomes the complexity

## Composes With
- **Transformer** — Each stage is a transformer: input shape in, output shape out
- **Result** — Each stage returns Result; Err halts the pipeline
- **Validator** — Inter-stage validation catches corruption early
- **Emitter** — Emit events at stage boundaries for monitoring and logging
- **Circuit breaker** — If a stage fails repeatedly across pipeline runs, circuit-break it
- **Retry** — Individual stages can retry before declaring failure

## Antidote
Pipelines impose linear order. If stages are actually independent and could run in parallel, a pipeline creates unnecessary serialization. If the "stages" feed back into each other (stage 3's output changes what stage 1 should have done), you need iteration, not a pipeline. Pipelines are for genuinely sequential, feed-forward processes.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`pipeline_*`) on a model; implementations are tested against them.
- **Stages run in order, each on what the one before produced.**
- **A stage that fails its check is never attempted; one that keeps failing is tried only as often as allowed.**
- **When a stage fails, you know which one and what it was given, and nothing after it starts.**
- **What was done is undone newest first, and only what was done.**

