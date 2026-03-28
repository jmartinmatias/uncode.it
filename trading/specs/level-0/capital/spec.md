---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: resource
---

# Capital — L0 Trading Primitive

## Primitive
The financial resource being deployed in trading; finite, depletable, and the ultimate constraint on all trading activity.

## Role
Capital is the fuel of trading. Without capital, no position can be held; no risk can be taken; no edge can be monetized. Capital is finite — losses reduce it, gains increase it, and ruin (total capital loss) ends the trader's ability to participate. The management of capital across time, positions, and market conditions is the foundational discipline of trading. Capital preservation is not conservative timidity; it is the prerequisite for survival long enough to let edge compound.

## Properties
- **Finitude** — capital is finite; unlike information or skill, it can be permanently depleted by losses
- **Compounding** — gains on capital produce larger absolute returns over time; the arithmetic of compounding favors capital preservation
- **Opportunity cost** — capital deployed in one position is unavailable for other opportunities; allocation decisions have implicit opportunity costs
- **Leverage amplification** — borrowed capital amplifies both gains and losses; leverage is a multiplier on capital efficiency and risk
- **Drawdown recovery asymmetry** — capital recovered from drawdown requires increasingly large returns: 10% loss needs 11% gain; 50% loss needs 100% gain; 90% loss needs 900% gain

## Behavior
```
Given: a defined quantity of capital and a set of trading opportunities with defined risk parameters
Apply: allocate capital across positions according to position sizing rules; monitor aggregate risk
Yield: deployed capital generating P&L; undeployed capital available for new opportunities; total capital level updated continuously
```

## Interactions
- **risk** — risk must always be expressed as a fraction of capital; dollar risk without capital context is meaningless
- **position** — position value relative to capital determines leverage; position risk relative to capital determines bet size
- **drawdown** — accumulated losses reduce capital; the larger the drawdown, the more difficult the recovery
- **size** — the operation that allocates capital to a specific position given risk parameters
- **edge** — edge compounds capital over time; without edge, capital erodes through transaction costs and losses

## Failure Modes
- **Over-leverage** — borrowing beyond the capacity of the capital base to absorb adverse moves; a small adverse move triggers margin calls and forced liquidation
- **Concentration** — allocating too much capital to a single position or correlated group; one adverse event causes catastrophic capital loss
- **Ruin blindness** — taking positions whose potential loss exceeds the trader's psychological or financial capacity; forced exit at the worst moment
- **Recovery overconfidence** — increasing position size after a loss to recover faster; increases variance at the moment of maximum fragility

## Composes Into
- **position** — capital allocated to a specific trade at a specific risk fraction
- **portfolio** — the total deployment of capital across all positions
- **risk-management** — the system that ensures capital is never at catastrophic risk from any single event
- **edge** — edge operates on capital; the product of edge and capital determines absolute P&L

## uncode.it Analog
**resource** — Capital is the resource primitive: finite, depletable, and the ultimate constraint. Just as computational resources (memory, CPU, time) are finite and must be allocated carefully, capital is the finite resource whose allocation across opportunities determines whether the trading system survives and compounds. Resource exhaustion (ruin) terminates the program; capital exhaustion terminates the trader.
