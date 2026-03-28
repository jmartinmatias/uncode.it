---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: result
---

# Alpha — L2 Trading Primitive

## Primitive
Return in excess of the market benchmark after accounting for risk exposure; the proof that edge exists and is being captured.

## Role
Alpha is the justification for active trading. If a strategy returns 12% while the market returns 10%, the question is whether those extra 2% are alpha (genuine skill/edge) or compensation for additional risk taken (beta). True alpha is return that cannot be explained by exposure to known systematic risk factors. It is the hardest thing to demonstrate in financial markets and the most valuable thing to possess. Alpha has a lifecycle: it is discovered, it is competed away, and it must be continuously renewed through research and adaptation.

## Properties
- **Risk-adjustment requirement** — raw excess return is not alpha; it must be adjusted for risk taken; CAPM alpha removes market beta, multifactor models remove additional factor exposures
- **Statistical significance** — alpha must be demonstrated over a large enough sample to be distinguishable from noise; short track records prove nothing
- **Decay** — alpha decays as it is discovered and traded by more participants; crowded strategies lose alpha as they gain assets
- **Source diversity** — alpha can come from information, analysis, behavior, execution, or structural advantages; each has different durability
- **Capacity constraint** — alpha is typically capacity-constrained; at sufficient size, the strategy's own trading impact eliminates the edge

## Behavior
```
Given: strategy returns over a period and benchmark (market) returns over the same period
Apply: regress strategy returns on factor returns (market, size, value, momentum, etc.)
Yield: alpha = intercept of regression = return not explained by factor exposures
       — if alpha > 0 and statistically significant (t-stat > 2): edge is present (provisionally)
       — if alpha ≈ 0 or not significant: returns are explained by factor exposures, not skill
```

## Interactions
- **edge** — alpha is the realized, measured manifestation of edge; edge is the potential, alpha is the proof
- **P&L** — alpha is a component of total P&L after removing benchmark and factor returns
- **signal** — signals generate alpha when they have genuine predictive value not reflected in current prices
- **benchmark** — alpha is always defined relative to a benchmark; the benchmark defines what is "free"
- **performance-attribution** — alpha is the unexplained residual after all factor exposures are accounted for

## Failure Modes
- **Beta disguised as alpha** — claiming alpha while simply running higher beta than the benchmark; credit the market, not the manager
- **Factor exposure misattribution** — returns explained by known factors (value, momentum, quality) attributed to skill; the factor, not the manager, generated the return
- **Short-sample alpha** — claiming alpha significance with insufficient trade count; statistical noise mistaken for skill
- **Strategy-specific alpha vs. broad applicability** — alpha that exists only in one specific historical period or market condition; not generalizable

## Composes Into
- **performance-attribution** — alpha is the goal; attribution explains whether and where it is being generated
- **research-pipeline** — the process that systematically searches for new sources of alpha
- **edge-or-exit** — the philosophy that alpha is the only justification for active risk-taking

## uncode.it Analog
**result** — Alpha is result Ok above baseline: the computation (trading strategy) has not merely returned without error (surviving) but has returned a value above the minimum acceptable return (benchmark). Just as result Ok contains a value that may be better or worse than expected, alpha measures how much better than the risk-free benchmark the strategy's result is — and whether that excess is attributable to skill or noise.
