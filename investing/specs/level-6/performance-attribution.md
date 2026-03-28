---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: profiler
---

# Performance Attribution — L6 Investing Primitive

## Primitive
The decomposition of portfolio returns into their sources — security selection, asset allocation, timing, and factor exposure — to identify what drove performance and whether it reflects skill or luck.

## Role
Performance attribution is the investor's feedback system. Without it, good outcomes are attributed to skill and bad outcomes to bad luck, regardless of what actually happened. Attribution forces the honest question: was this good performance from genuine skill (picking undervalued stocks well) or from factor exposure (the market happened to reward value while you were long value), market luck (rising tide), or timing (happened to be in cash during the crash)? Only by understanding what actually drove the return can the investor know whether it is likely to repeat.

## Properties
- **Return decomposition** — breaks total return into: benchmark return + asset allocation effect + security selection effect + interaction effect
- **Factor attribution** — identifies how much of return came from factor exposures (value, momentum, quality, size) vs. alpha
- **Benchmark relative** — attribution is expressed relative to benchmark; what matters is whether the active decisions added or subtracted value
- **Multi-period consistency** — attribution across multiple periods reveals whether patterns are persistent (skill) or episodic (luck)
- **Position-level granularity** — attribution at the position level identifies which specific decisions drove portfolio-level performance
- **Honest accounting** — the attribution system must include all positions, including those closed at a loss; selective attribution distorts the picture

## Behavior
```
Given: portfolio returns, benchmark returns, position weights, and security returns for a period
Apply: decompose portfolio return into benchmark return + systematic factor exposure + active selection decisions
Yield: a clear accounting of where portfolio return came from, enabling discrimination between skill and luck
```

## Interactions
- **benchmark** — the reference against which attribution is calculated
- **return** — the quantity being decomposed
- **factor-models** — attribution uses factor models to identify systematic vs. idiosyncratic return sources
- **research-process** — attribution feeds back to research process improvement
- **portfolio-management** — attribution guides portfolio management decisions

## Failure Modes
- **Selective attribution** — including winning positions but excluding losing ones in the analysis
- **Short measurement period** — conducting attribution over periods too short to distinguish skill from luck
- **Model attribution** — attributing good performance to skill when the model used for attribution doesn't capture all the relevant factor exposures
- **Attribution without action** — performing attribution but not using its insights to improve the investment process

## Composes Into
- **reporting-system** — attribution is a key reporting output
- **research-process** — attribution insights feed process improvement
- **portfolio-management** — attribution guides ongoing management decisions

## uncode.it Analog
**profiler** — Performance attribution is a `profiler` for the investment process: like a code profiler that decomposes execution time into contributions from each function call, performance attribution decomposes portfolio return into contributions from each decision. Just as a profiler reveals which functions are consuming the most time, attribution reveals which decisions are consuming (or generating) the most return — and whether the "hot spots" represent skill or luck.
