---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: result
---

# Exit — L1 Trading Primitive

## Primitive
Close an existing position entirely or partially; crystallize the P&L of a trade into realized profit or loss.

## Role
Exit is the moment of truth. Until exit, P&L is unrealized — a potential that has not been converted to fact. At exit, the trade's outcome is determined and recorded. Exit decisions are among the hardest in trading: exiting too early leaves profits unrealized; exiting too late allows profitable trades to reverse into losses or small losses to become large ones. Good exit criteria are defined before entry and executed mechanically: at the target, at the stop, or when the thesis breaks — regardless of current P&L.

## Properties
- **P&L crystallization** — exit converts unrealized to realized P&L; the trade is now in the permanent record
- **Capital release** — exiting frees capital for redeployment in new opportunities
- **Criteria-driven** — exit should be triggered by predefined criteria: target reached, stop hit, thesis invalidated, or time expired
- **Completeness** — exit may be full (close entire position) or partial (reduce to manage risk or lock in partial profit)
- **Urgency sensitivity** — stop exits require immediate market execution; target exits can use limit orders

## Behavior
```
Given: an open position with defined exit criteria (stop, target, thesis-break conditions)
Apply: when exit criteria are met, submit the closing order (buy to cover short, sell to close long)
Yield: realized P&L booked; position returns to flat or reduced size; capital released
```

## Interactions
- **stop** — stop triggers a forced exit at the defined maximum loss price
- **thesis-break** — thesis invalidation triggers exit regardless of current P&L
- **P&L** — exit determines the realized component of P&L
- **review** — exit data is the raw material for post-trade review
- **capital** — exit releases capital, which can be redeployed in new trades

## Failure Modes
- **Hope-based holding** — refusing to exit a losing trade because "it might come back"; exits based on hope rather than criteria
- **Premature exit** — selling a winning trade before the thesis has played out; collecting small wins while allowing large losses
- **Exit size error** — exiting more or less than the intended position size; creates unintended residual position
- **Emotional exit** — exiting at market bottom due to panic; the worst possible timing in a loss scenario

## Composes Into
- **trade** — exit is the terminal phase of the trade lifecycle
- **P&L** — realized P&L is the output of exit
- **review** — exit data enables post-trade analysis

## uncode.it Analog
**result** — Exit is the result primitive: it crystallizes the outcome of the computation (trade) into a definite value (realized P&L). Just as result wraps a computation's outcome in either Ok(value) or Err(error), exit converts the open-ended possibility of an unrealized position into a definite, recorded outcome. The trade is no longer pending; it is complete, and its result is known.
