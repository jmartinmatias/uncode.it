---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: compose
---

# Portfolio Construction — L4 Investing Primitive

## Primitive
The deliberate design of a portfolio: determining strategic asset class weights, position sizing, correlation management, sector and geographic exposure, and factor tilts to achieve defined return objectives within risk constraints.

## Role
Portfolio construction is the architect's step: before placing individual investments, the investor designs the overall structure. What percentage in equities vs. bonds? What geographic allocation? What sector concentrations are acceptable? What is the maximum position size? What factor tilts are intentional vs. incidental? These decisions, made deliberately before individual security selection, determine the portfolio's risk profile, expected return, and correlation to the benchmark more than any individual security selection decision.

## Properties
- **Top-down structure** — strategic asset allocation drives most of the portfolio's return and risk characteristics; security selection operates within this framework
- **Correlation-aware** — position combination decisions must account for the correlation structure of holdings; good individual investments can be bad portfolio additions
- **Risk budget** — construction operates within a defined risk budget: maximum drawdown tolerance, maximum position size, maximum sector concentration
- **Factor consciousness** — the aggregate portfolio has factor exposures that emerge from individual stock choices; portfolio construction monitors and intentionally manages these
- **Liquidity ladder** — the portfolio must maintain a liquidity profile consistent with the investor's potential need to access funds
- **Benchmark cognizance** — the portfolio's active bets relative to the benchmark must be intentional; unintentional benchmark deviation is risk taken without a view

## Behavior
```
Given: investment objectives, risk tolerance, time horizon, and a set of investment candidates
Apply: determine strategic asset class weights, size positions by conviction and risk, manage correlations, set factor exposures
Yield: a complete portfolio design with target weights, rationale for each position, and aggregate risk metrics
```

## Interactions
- **allocate** — the central operation of portfolio construction
- **size** — position sizing is a key construction decision
- **diversification** — the property that construction aims to achieve
- **correlation** — the structural input that drives construction decisions
- **portfolio** — the structure that results from construction

## Failure Modes
- **Bottom-up only construction** — selecting great individual investments without considering how they interact as a portfolio
- **Benchmark cognizance failure** — building a portfolio that looks different from the benchmark without having intentional views on all the active bets
- **Factor accumulation** — inadvertently accumulating large factor exposures through individual security selection without awareness
- **Static construction** — designing the portfolio once and never revisiting as valuations, correlations, and opportunities change

## Composes Into
- **portfolio-management** — construction defines the target; management maintains it
- **portfolio** — the structure that construction produces
- **risk-monitoring** — monitors whether the constructed portfolio remains within design parameters

## uncode.it Analog
**compose** — Portfolio construction is `compose`: it combines individual investments (functions) into a portfolio (composed function) that has emergent properties different from any individual component. Like function composition where `f ∘ g ∘ h` has properties that none of `f`, `g`, or `h` individually have, a well-constructed portfolio has risk/return characteristics that no individual position possesses — through the interaction effects of correlation, sizing, and diversification.
