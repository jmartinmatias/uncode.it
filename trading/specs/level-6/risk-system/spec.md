---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: circuit-breaker
---

# Risk-System — L6 Trading Primitive

## Primitive
Real-time position limits, VaR calculation, margin monitoring, and circuit breakers that enforce risk management rules automatically across all trading activity.

## Role
The risk system is the automated enforcement layer for risk management rules. Where risk-management is the pattern (the rules), the risk-system is the infrastructure (the enforcement). It monitors every position, every order, and every market move in real time, comparing actual exposures to defined limits, and halting or alerting when limits are approached or breached. Without a risk system, risk management depends on human attention — which fails in fast markets, in novel situations, and under psychological pressure.

## Properties
- **Real-time monitoring** — risk metrics must update continuously; a risk system that runs daily is not a risk system for intraday trading
- **Pre-trade checks** — risk limits are enforced before orders are submitted, not after; a risk system that only post-trade notifies does not prevent losses
- **Portfolio aggregation** — position limits at the individual trade level must aggregate to portfolio limits; the system must see all positions simultaneously
- **VaR calculation** — Value at Risk computed in real time; models the probability distribution of portfolio losses
- **Kill switch** — an emergency mechanism that cancels all open orders and stops all new order submission; the last line of defense

## Behavior
```
Given: continuous stream of fills, market prices, and new order submissions
Apply: maintain real-time position and P&L calculations
       before each order: check position limits, daily loss limit, concentration limits
       continuously: monitor VaR, drawdown, margin levels
       on limit breach: alert, block new orders, or execute automatic reduction
Yield: trading continues within defined risk parameters; limit breaches trigger automatic response
```

## Interactions
- **risk-management** — the risk system is the automated implementation of the risk-management pattern
- **position** — the risk system maintains position state across all instruments
- **drawdown** — drawdown monitoring is a core risk system function
- **execution-system** — risk system pre-trade checks gate the execution system
- **capital** — risk system monitors leverage ratio and margin levels

## Failure Modes
- **Risk system bypass** — traders routing orders around the risk system to avoid limits; the system is only effective if it cannot be circumvented
- **Stale risk data** — risk calculations run on data that is not real-time; positions are mispriced and limits appear unbreached when they are not
- **Model dependence** — VaR models that underestimate tail risk in stressed conditions; the risk system appears green when actual risk is extreme
- **Kill switch latency** — a kill switch that takes too long to execute in a fast-moving market failure; losses accumulate during the delay

## Composes Into
- **risk-management** — the risk system operationalizes risk-management at scale
- **execution-system** — the risk system gates the execution system via pre-trade checks
- **systematic** — systematic strategies require automated risk enforcement; the risk system is essential infrastructure

## uncode.it Analog
**circuit-breaker** — The risk system is the circuit-breaker infrastructure: it monitors the current flowing through the trading system (positions, orders, P&L) and automatically trips when the current exceeds safe limits, interrupting trading before damage occurs. Just as a circuit breaker is a passive monitoring system that becomes active exactly when needed, the risk system is normally passive (monitoring) and becomes active (blocking orders, alerting, reducing positions) precisely when risk limits are approached.
