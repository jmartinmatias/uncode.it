# WORKFLOW SPEC: W0.2 Builder Invocation

## Purpose
How the factory prompts the builder agent to produce code from a spec.

## Forks

### Fork A: Single Shot
- Full SPEC.md + CONSTRAINTS.md in one prompt
- Builder produces complete implementation
- Simplest, cheapest, baseline

### Fork B: Exemplar-Guided
- Full spec + 1-2 examples of completed primitives (from locked implementations)
- "Here's what a good amino acid looks like. Now build this one."
- Hypothesis: examples reduce ambiguity, fewer retries

### Fork C: Anti-Pattern Guided
- Full spec + list of anti-patterns ("Don't use classes. Don't mutate input. Don't...")
- Hypothesis: knowing what NOT to do is as valuable as knowing what to do

### Fork D: Skeleton-First
- First pass: builder produces interface/types/signatures only
- Council reviews the interface
- Second pass: builder fills in implementation
- Hypothesis: catching interface errors before implementation saves total cost

## Metrics to Capture Per Fork
- Council scores (avg across 5 dimensions)
- Scenario pass rate (first attempt)
- Total tokens consumed
- Number of retries needed
- Compound test: how well does Level 1 consume this output?
