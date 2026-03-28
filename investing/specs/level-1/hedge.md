---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: try-catch
---

# Hedge — L1 Investing Primitive

## Primitive
Take an offsetting position that reduces specific risk exposures in the portfolio without requiring full exit from the primary position; insurance against defined downside scenarios.

## Role
Hedging is partial risk transfer: it accepts a cost (the premium or opportunity cost of the offsetting position) in exchange for reduction of a specific risk. The investor who owns a great business but fears a short-term market dislocation might buy put options on the index rather than selling the business — preserving the long-term thesis while limiting near-term downside. Hedging is not free; it must be evaluated against the cost of the protection. Systematic over-hedging is a performance drag; systematic under-hedging exposes the portfolio to risks that can interrupt compounding.

## Properties
- **Selectivity** — hedging targets specific risks (currency risk, market risk, interest rate risk) without eliminating portfolio exposure entirely
- **Cost** — all hedges have a cost: put option premiums, short rebate, opportunity cost of offsetting positions; the cost must be justified by the protection provided
- **Imperfect correlation** — most hedges are imperfect; the hedge moves with the risk being hedged but not identically
- **Temporary nature** — hedges are typically time-limited instruments; they protect through a defined period, not indefinitely
- **Dynamic management** — as the risk environment changes, hedge ratios must be adjusted
- **Overhedging danger** — a portfolio fully hedged against all risks earns close to the risk-free rate; hedging has a diminishing returns relationship to expected return

## Behavior
```
Given: a portfolio with a defined risk exposure (market beta, currency, rate) and a concern about that exposure materializing
Apply: take an offsetting position that gains when the risk materializes, sized to partial offset
Yield: reduced portfolio sensitivity to the specific risk, at the cost of reduced upside if the risk does not materialize
```

## Interactions
- **risk** — hedging directly reduces measured risk exposures; the relationship between hedge ratio and risk reduction is the core calculation
- **options-overlays** — the most common technique for implementing hedges on equity positions
- **return** — hedges reduce both upside and downside return; the trade-off is explicit
- **portfolio-construction** — hedges are portfolio-level decisions; they affect aggregate risk
- **risk-monitoring** — hedges are tracked as part of the overall risk monitoring system

## Failure Modes
- **Hedge as substitute for exit** — using a hedge to avoid the hard decision of exiting a broken thesis; the hedge costs money and the position continues to deteriorate
- **Overhedging** — protecting against all risks simultaneously; net effect is near risk-free returns at active management cost
- **Basis risk** — assuming the hedge will offset the primary position's loss when they are not perfectly correlated
- **Cost blindness** — ignoring the cost of hedges when evaluating investment performance; gross returns overstate what the hedged investor actually earned

## Composes Into
- **options-overlays** — the technique that implements hedging on equity positions
- **portfolio-construction** — hedges are included in portfolio design
- **risk-monitoring** — hedge effectiveness is monitored within the risk system

## uncode.it Analog
**try-catch** — Hedge is `try-catch` applied to the portfolio: the primary investment is the `try` block that executes the investment thesis; the hedge is the `catch` that limits damage if the primary thesis produces an error. Like `try-catch`, hedging does not prevent the error (market decline) from occurring — it limits the damage when the error occurs, at the cost of slightly slower execution in the success path.
