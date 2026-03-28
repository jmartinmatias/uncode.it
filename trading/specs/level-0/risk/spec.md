---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: err
---

# Risk — L0 Trading Primitive

## Primitive
The probability and magnitude of adverse outcome; the unavoidable cost of holding a position in an uncertain market.

## Role
Risk is not the enemy of trading — it is the source of return. Markets pay traders to absorb risk that other participants want to shed. Without risk, there is no return. But risk is asymmetric: gains are bounded by market movement, while losses can accumulate to ruin. Every position carries risk; every strategy must specify how much risk is acceptable per trade and in aggregate. The management of risk — not the avoidance of it — is what separates sustainable trading from eventual ruin.

## Properties
- **Two dimensions** — probability (how likely is a loss?) and magnitude (how large if it occurs?); both must be managed independently
- **Asymmetry** — losses compound adversely; a 50% loss requires a 100% gain to recover; risk is not symmetric around zero
- **Aggregation** — individual position risks combine non-linearly due to correlation; portfolio risk is not the sum of individual risks
- **Tail risk** — the distribution of returns has fat tails; extreme losses occur more frequently than Gaussian models predict
- **Regime-dependence** — risk properties (volatility, correlation) that hold in normal markets change character in crises, usually for the worse

## Behavior
```
Given: a position of defined size in an asset with a distribution of future price outcomes
Apply: compute probability-weighted loss scenarios across the distribution
Yield: risk measures: VaR (max loss at confidence level), expected shortfall, max drawdown potential, beta to benchmark
```

## Interactions
- **volatility** — higher volatility means wider distribution of outcomes; more risk for same position size
- **position** — risk scales with position size; halving position size halves directional risk
- **capital** — risk must be expressed as a fraction of capital; a $1,000 loss on $10,000 capital is different from the same loss on $1,000,000
- **stop** — the operational tool that limits risk to a defined maximum loss per trade
- **hedge** — an offsetting position that reduces specific risk exposures

## Failure Modes
- **Risk blindness** — sizing positions without explicit risk calculation; relying on intuition for how much to bet
- **Correlation collapse** — assuming positions are uncorrelated when they share a common factor that dominates in stress scenarios
- **Tail risk neglect** — using Gaussian models that systematically underestimate the probability of large losses
- **Risk creep** — gradually increasing position sizes after a winning streak until risk is far beyond original parameters

## Composes Into
- **stop** — converts risk from abstract probability to concrete price level trigger
- **size** — the operation that determines position quantity from risk parameters
- **risk-management** — the pattern that systematically limits risk per trade and in aggregate
- **risk-system** — the infrastructure that monitors and enforces risk limits in real time

## uncode.it Analog
**Err** — Risk is the Err probability weighted by severity: it quantifies the likelihood and magnitude of a computation returning Err rather than Ok. Just as every computation that can fail has an associated error probability and error severity, every position has an associated risk probability and magnitude. Risk management is the discipline of keeping error rates and error severities within acceptable bounds across all active computations.
