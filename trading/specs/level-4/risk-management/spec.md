---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: circuit-breaker
---

# Risk-Management — L4 Trading Primitive

## Primitive
The systematic pattern for limiting loss at both the individual trade level and the portfolio level; the discipline that makes survival possible across inevitable adverse periods.

## Role
Risk management is the reason traders survive. Any strategy that generates positive expectancy will still have losing periods — sometimes long ones. Risk management ensures that no single trade or period of trades can destroy the capital base before the positive expectancy of the strategy has time to manifest. It operates at three levels: per-trade (stop loss, position sizing), per-session (daily loss limit), and portfolio-wide (maximum drawdown, correlation limits). Without systematic risk management, even an excellent strategy will eventually ruin.

## Properties
- **Per-trade limits** — maximum loss on any single trade is defined as a fraction of capital (typically 0.5%-2%); enforced by stop and position sizing
- **Daily loss limits** — maximum loss in a single session triggers a pause; prevents bad days from becoming catastrophic weeks
- **Portfolio correlation monitoring** — aggregate exposure to correlated risks is capped; prevents concentration that makes individual limits irrelevant
- **Drawdown circuit breaker** — a defined drawdown level (e.g., 10-15% from peak) triggers position reduction or full stop; prevents the strategy from compounding losses
- **Pre-definition requirement** — all limits are defined in advance; modifying them during adverse periods is the failure mode

## Behavior
```
Given: a defined strategy with risk parameters and current portfolio state
Apply: before each trade: check per-trade risk (size within limit? stop defined?)
       intraday: check daily loss limit (reached? pause all trading)
       continuously: check portfolio exposure (concentration? correlation? drawdown?)
Yield: either continued trading within defined parameters
       or specific limit triggered: halt activity, reduce positions, review
```

## Interactions
- **stop** — the per-trade risk management tool
- **size** — position sizing is the primary per-trade risk management mechanism
- **drawdown** — drawdown level is the primary portfolio-level risk trigger
- **capital** — all risk parameters are expressed as fractions of capital
- **risk-system** — the infrastructure that enforces risk management rules automatically

## Failure Modes
- **Limit modification** — changing risk limits during adverse periods; turning a risk management system into a hope management system
- **Correlation blindness** — per-trade risk within limits but positions correlated; aggregate loss exceeds portfolio limits
- **Recovery behavior** — increasing size after losses to recover faster; the most common path from bad drawdown to catastrophic drawdown
- **Psychological override** — all risk management rules in place but overridden manually during high-conviction moments; the one override that ends the account

## Composes Into
- **risk-system** — risk-management pattern is implemented as an automated risk system
- **risk-first** — the philosophy that survival precedes profit; risk-management is its operational expression
- **trade** — risk management rules apply to every trade in the strategy

## uncode.it Analog
**circuit-breaker** — Risk management is the circuit-breaker pattern: it monitors for conditions (loss exceeds limit, drawdown reaches threshold, correlation spikes) and automatically interrupts the trading process before the fault propagates to catastrophic loss. Just as a circuit breaker trips at a defined current threshold to prevent electrical damage, risk management trips at a defined loss threshold to prevent capital damage. The breaker resets after a cooling-off period, not on demand.
