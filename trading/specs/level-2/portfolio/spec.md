---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: list
---

# Portfolio — L2 Trading Primitive

## Primitive
The aggregated collection of positions viewed with their correlations, factor exposures, and combined risk properties; positions as an interdependent system.

## Role
A portfolio is more than a list of positions — it is the positions plus the relationships between them. Two positions that individually appear safe may be dangerously correlated: both long high-beta growth stocks in different sectors that both collapse in a risk-off event. Portfolio thinking requires moving up one level of abstraction from individual positions to see the aggregate exposure to market factors, the concentration in specific names or sectors, and the correlation structure that determines how positions will behave together in stress scenarios.

## Properties
- **Correlation structure** — positions in a portfolio have correlations that determine aggregate behavior; the portfolio covariance matrix is the critical structure
- **Factor exposure** — the portfolio has aggregate exposures to systematic factors: market beta, sector, size, value/growth, rates, credit
- **Diversification** — uncorrelated positions reduce portfolio volatility without reducing expected return; the primary tool for free risk reduction
- **Concentration risk** — too many correlated positions or too much in any single position creates non-diversified risk
- **Capacity** — a portfolio has a maximum effective capacity; adding correlated positions beyond capacity does not improve diversification

## Behavior
```
Given: a set of positions with known sizes and estimated correlations
Apply: compute portfolio-level risk metrics: total exposure, volatility, VaR, factor exposures, concentration by name/sector/factor
Yield: portfolio risk profile: whether it is well-diversified or concentrated; which factors dominate P&L; what stress scenarios are most dangerous
```

## Interactions
- **book** — the portfolio is the book viewed analytically rather than operationally
- **exposure** — portfolio exposure is the aggregate of all position exposures, net of correlations
- **drawdown** — portfolio-level drawdown depends on the correlation structure; correlated losses accumulate faster
- **hedge** — portfolio hedges target systematic factor exposures rather than individual position risks
- **risk-system** — portfolio-level risk metrics are computed and monitored by the risk system

## Failure Modes
- **Position-level thinking** — managing each position in isolation without regard to aggregate portfolio properties
- **Correlation blindness** — assuming positions are diversified when they share latent factor exposures that only manifest in stress
- **False diversification** — holding many positions in different tickers but the same factor (e.g., all high-beta tech); one factor bet appearing diversified
- **Capacity ignorance** — adding positions beyond the portfolio's diversification capacity without improving the risk-return profile

## Composes Into
- **performance-attribution** — portfolio returns decomposed by factor and strategy
- **market-neutral** — a portfolio strategy that targets zero net factor exposure
- **long-short** — a portfolio strategy that pairs long and short positions to manage market exposure

## uncode.it Analog
**list** — Portfolio is the list primitive with interdependencies: not an independent collection of elements but a sequence where each element's behavior is conditioned by its relationship to the others. Just as a list's aggregate properties (sum, max, variance) emerge from the combination of elements, a portfolio's aggregate risk properties emerge from the combination of positions and their correlations. The critical insight is that portfolio properties cannot be computed from positions in isolation.
