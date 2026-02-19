# WORKFLOW SPEC: W0.6 Retry Strategy

## Purpose
How the factory handles failures (council rejects or scenario failures).

## Forks

### Fork A: Full Rebuild (baseline)
- Send all council feedback to builder
- Builder rewrites from scratch
- Simple but expensive

### Fork B: Targeted Patch
- Synthesis identifies exact lines/functions that failed
- Builder receives: "Keep everything, change only X"
- Hypothesis: cheaper, preserves what works
- Risk: local patches may not fix systemic issues

### Fork C: Competitive Build
- Spawn 2 builders in parallel with same spec + council feedback
- Different temperature/approach hints
- Pick the one that scores higher
- Hypothesis: diversity of approaches increases chance of success
- Cost: 2x builder tokens

### Fork D: Escalating Model
- First attempt: cheapest model (Sonnet)
- If council rejects: retry with same model + feedback
- If second rejection: upgrade to Opus for final attempt
- Hypothesis: simple code needs simple model, complex failures need better reasoning
- Cost: Opus only when needed (~20% of the time?)

## Compound Test
Measure across 7 amino acids: which retry strategy yields:
- Fewest total retries
- Lowest total cost
- Highest average council score on final version
- Best Level 1 composability
