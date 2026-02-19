# EsperantCode Workflow Architecture

*The factory must optimize itself, not just its output.*

## The Insight

The Dark Factory article identified: the bottleneck is not the code, it's the workflow. Most teams bolt AI onto existing processes and get slower. The teams that win redesign the entire workflow around AI capabilities.

We do both in parallel:
1. **Code track**: Build amino acids → molecules → proteins (the product)
2. **Workflow track**: Build, fork, evaluate, and evolve the factory processes themselves

## Workflow as Code

Every workflow is itself a spec. It can be forked, council-evaluated, and optimized.

```
Workflow Spec
    │
    ├── Fork A (variant)
    ├── Fork B (variant)
    └── Fork C (variant)
         │
         Each fork runs on the SAME primitive build task
         │
         Measure: time, cost, quality (council scores), scenario pass rate
         │
         Winner inherits. Losers archived.
         │
         Winner becomes the new baseline. Fork again.
```

## Workflow Primitives (Level 0)

The atomic units of the factory process itself:

### W0.1: Spec Ingestion
How the factory reads and understands a spec.
- Fork A: Raw markdown parsing → structured JSON
- Fork B: Agent reads spec, produces structured task plan
- Fork C: Spec is already structured (YAML/TOML frontmatter + markdown body)

### W0.2: Builder Invocation
How we prompt and constrain the builder agent.
- Fork A: Full spec in prompt, single shot
- Fork B: Spec + examples of similar completed primitives
- Fork C: Spec + anti-patterns ("don't do this")
- Fork D: Iterative — builder produces skeleton first, then fills in

### W0.3: Council Execution
How the 5 council agents run.
- Fork A: All 5 parallel, independent (current)
- Fork B: Sequential — each sees previous agent's feedback
- Fork C: 3 parallel (correctness+security+perf), then 2 sequential (elegance+composability see the first 3)
- Fork D: Weighted — composability scores count 2x for Level 0 (since it's the inheritance foundation)

### W0.4: Synthesis
How we merge council feedback into builder instructions.
- Fork A: Concatenate all feedback, send to builder
- Fork B: Synthesis agent ranks issues by severity, sends top 5 only
- Fork C: Synthesis agent rewrites the code itself based on feedback (no builder retry)
- Fork D: Synthesis agent creates a "diff spec" — minimal changes needed

### W0.5: Scenario Evaluation
How holdout scenarios are tested.
- Fork A: Agent reads code + scenarios, reasons about pass/fail (current)
- Fork B: Agent generates runnable test code from scenarios, executes it
- Fork C: Two independent agents evaluate scenarios, must agree (consensus)
- Fork D: Agent writes test, runs it, AND reasons about edge cases not in scenarios

### W0.6: Retry Strategy
How we handle failures.
- Fork A: Full rebuild with council feedback (current)
- Fork B: Targeted patch — only change what failed
- Fork C: Competitive — spawn 2 builders with different approaches, pick winner
- Fork D: Escalating model — retry with smarter model if first attempt fails

### W0.7: Cross-Language Propagation
How we go from one language implementation to the next.
- Fork A: Independent builds per language from same spec
- Fork B: First language implementation becomes "reference" for subsequent languages
- Fork C: Transpilation — agent translates working TS to Python/Rust/Go
- Fork D: Parallel independent builds, then cross-check (does TS impl match Python impl?)

## The Evaluation Framework

For each workflow fork, measure on the SAME build task:

| Metric | Weight | Why |
|--------|--------|-----|
| Scenario pass rate | 30% | Does it produce working code? |
| Council avg score | 25% | Quality of output |
| Token cost | 15% | Efficiency |
| Wall-clock time | 10% | Speed |
| Retry count | 10% | First-attempt quality |
| **Downstream compound** | 10% | Does this workflow produce code that Level 1 inherits more cleanly? |

### The Compound Test

This is the key differentiator. After a workflow produces a Level 0 primitive:
1. Attempt to build a Level 1 molecule that uses it
2. Measure: how easily does the Level 1 builder compose it?
3. A workflow that produces slightly worse Level 0 code but MUCH better composable code wins

The compounding effect is what matters. 5% better composability at Level 0 = 15% better at Level 1 = 30% better at Level 2.

## Forking Protocol

```
1. Define the workflow primitive (W0.X)
2. Create 2-4 forks (variants)
3. Run ALL forks on the same build task (same primitive, same spec)
4. Measure all metrics
5. Run compound test (does Level 1 benefit?)
6. Winner becomes baseline
7. Fork the winner into 2-3 new variants
8. Repeat until diminishing returns (<2% improvement per generation)
9. Lock the workflow
```

## Workflow Inheritance (mirrors code inheritance)

```
Level W0: Atomic workflow steps
    spec-ingestion, builder-invocation, council-execution,
    synthesis, scenario-evaluation, retry-strategy, cross-lang

Level W1: Combined workflows
    single-primitive-build (W0.1 + W0.2 + W0.3 + W0.4 + W0.5 + W0.6)
    cross-lang-build (W0.7 applied to single-primitive-build)

Level W2: Orchestrated workflows
    level-build (runs single-primitive-build for all primitives at a level)
    level-promotion (evaluates whether to ascend + generates Level N+1 specs)

Level W3: Factory workflows
    full-factory (level-build + level-promotion + cross-lang, autonomous)
```

## Current State

All workflows start as Fork A (simplest variant). As we build Level 0 primitives, we'll fork and measure.

| Workflow | Current | Forks Planned |
|----------|---------|---------------|
| W0.1 Spec Ingestion | A (raw markdown) | B, C after first build |
| W0.2 Builder Invocation | A (full spec, single shot) | B, C, D after first build |
| W0.3 Council Execution | A (all parallel) | B, C, D after 3 primitives |
| W0.4 Synthesis | A (concatenate) | B, C, D after first council |
| W0.5 Scenario Evaluation | A (reasoning only) | B, C, D after first eval |
| W0.6 Retry Strategy | A (full rebuild) | B, C after first retry |
| W0.7 Cross-Language | A (independent) | B, C, D after first TS primitive |

## The Goal

By the time we finish Level 0 code primitives, we've ALSO optimized the factory workflow that built them. The factory that builds Level 1 is better than the factory that built Level 0. And the factory that builds Level 2 is better still.

**The factory evolves itself. The code compounds. The workflows compound. Everything compounds.**
