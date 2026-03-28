---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: state
---

# Position — L2 Investing Primitive

## Primitive
A holding in a specific asset with a defined size, cost basis, current value, and documented thesis; the basic unit of portfolio composition.

## Role
A position is not just an asset holding — it is a structured commitment: capital invested, thesis documented, entry price recorded, exit conditions specified. The investor who holds 500 shares of XYZ without a written thesis does not have a position in the investing sense; they have a bet. Position management requires tracking thesis integrity over time, not just price movement. Each position is a hypothesis about the future that must be continuously tested against new information.

## Properties
- **Cost basis** — the price paid; determines holding period return calculation and tax treatment
- **Current value** — market price × quantity; required for portfolio-level aggregation
- **Unrealized gain/loss** — current value minus cost basis; exists on paper until exit crystallizes it
- **Thesis document** — the specific reason for holding; the decision framework for hold/exit
- **Holding period** — duration since entry; affects tax treatment (short-term vs. long-term gains) and thesis evolution
- **Tax lot structure** — multiple purchases at different prices create multiple tax lots with different holding periods and cost bases

## Behavior
```
Given: a buy operation executed at a specific price for a specific asset with a specific thesis
Apply: accumulate holding period, track thesis integrity, monitor for exit conditions
Yield: a structured holding with tracked cost basis, documented thesis, and known exit conditions
```

## Interactions
- **thesis** — the position's reason for being; when thesis fails, position must be exited
- **portfolio** — positions aggregate into the portfolio; each position affects portfolio-level properties
- **buy/sell** — operations that create, modify, and close positions
- **drawdown** — positions in decline create portfolio-level drawdown when aggregated
- **size** — determines the capital weight of the position in the portfolio

## Failure Modes
- **Thesisless position** — holding without documented reason; exit decisions become emotional
- **Position drift** — allowing a position to grow through appreciation until it dominates the portfolio without deliberate reassessment
- **Cost basis anchoring** — making hold/exit decisions based on whether the position is above or below cost basis; the market does not know or care about your cost basis
- **Position proliferation** — holding too many positions to meaningfully monitor any of them

## Composes Into
- **portfolio** — positions aggregate into the portfolio
- **thesis-monitoring** — the ongoing tracking of position thesis integrity
- **performance-attribution** — individual position returns contribute to portfolio attribution

## uncode.it Analog
**state** — A position is `state`: the accumulated result of entry decisions, holding periods, and thesis evolution. Like `state` in a stateful computation, a position carries a history (cost basis, entry date, thesis) and a current value (market price × quantity) that changes continuously while the state persists. State transitions (add to position, reduce position, exit) are triggered by external events (thesis completion, breach of exit conditions) just as state transitions are triggered by operations.
