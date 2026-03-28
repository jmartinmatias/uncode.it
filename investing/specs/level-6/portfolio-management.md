---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: runtime
---

# Portfolio Management — L6 Investing Primitive

## Primitive
The ongoing system for monitoring, rebalancing, and optimizing the portfolio against its stated objectives; the operational layer that keeps the portfolio aligned with strategy over time.

## Role
Portfolio management is the runtime of the investment process. Where portfolio construction is the architecture (what we are building), portfolio management is the execution environment (keeping it running). It encompasses ongoing thesis monitoring, position sizing adjustments, rebalancing, tax management, liquidity management, and performance attribution. A portfolio without management drifts from its design: winners become dangerous concentrations, theses break without triggering exits, and tax opportunities go uncaptured. Systematic portfolio management is what converts a good investment strategy into consistent investment outcomes.

## Properties
- **Ongoing cadence** — portfolio management operates continuously, with quarterly reviews, annual strategic reviews, and event-triggered reviews for significant news
- **System over discretion** — management decisions should follow systematic rules wherever possible; discretionary decisions are susceptible to behavioral biases
- **Integrated scope** — manages positions, risk, liquidity, tax, and performance simultaneously; these cannot be managed in isolation
- **Documentation requirement** — every management decision is documented with its rationale; the documentation enables post-mortem analysis and process improvement
- **Benchmark tracking** — portfolio management continuously monitors performance against benchmark; deviation triggers investigation
- **Horizon consistency** — management decisions must be consistent with the investment time horizon; short-term news should not trigger long-term decision changes

## Behavior
```
Given: a portfolio of positions with documented theses and a set of target objectives
Apply: monitor theses, rebalance allocation, manage risk exposures, optimize tax, maintain liquidity, track performance
Yield: a portfolio that remains aligned with its strategic design despite the continuous perturbations of market price movement and new information
```

## Interactions
- **thesis-monitoring** — core activity within portfolio management
- **rebalance** — periodic operation within portfolio management
- **tax-management** — integrated component of portfolio management
- **risk-monitoring** — parallel system within portfolio management
- **reporting-system** — provides information inputs to portfolio management

## Failure Modes
- **Reactive management** — responding to price movements rather than thesis developments; produces excessive turnover and tax costs
- **Management paralysis** — reviewing constantly but acting rarely; monitoring without decision-making
- **Silo management** — managing positions individually without portfolio-level awareness; missing that individual position decisions have portfolio-level consequences
- **Neglect** — the portfolio that is never reviewed; positions drift, theses become stale, risk accumulates unnoticed

## Composes Into
- **reporting-system** — the infrastructure for portfolio management
- **portfolio** — the structure that portfolio management maintains
- **performance-attribution** — the analysis function of portfolio management

## uncode.it Analog
**runtime** — Portfolio management is the `runtime`: the ongoing execution environment that keeps the investment process running. Like an application runtime that manages memory, handles exceptions, and keeps processes alive, portfolio management keeps the portfolio aligned with its design — rebalancing when it drifts, exiting when theses break, managing risk when it concentrates. The portfolio is the program; portfolio management is the runtime that executes it.
