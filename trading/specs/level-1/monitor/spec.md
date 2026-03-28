---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap
---

# Monitor — L1 Trading Primitive

## Primitive
Track position, P&L, risk, and market conditions continuously after entry; observe without necessarily intervening.

## Role
Monitor is the sustained attention between entry and exit. Once a position is open, monitoring converts the static setup into a dynamic management process: watching whether the thesis is playing out, whether risk limits are being approached, whether conditions have changed to warrant exit. Good monitoring is distinguishable from watching — it has defined criteria for intervention and avoids the trap of reacting to every price tick. The purpose of monitoring is to detect meaningful state changes, not to provide a continuous stream of anxiety.

## Properties
- **Criteria-driven** — monitoring watches for specific conditions: stop reached, target reached, thesis-break signals, risk limit approach
- **Non-intervention default** — monitoring that finds no meaningful state change produces no action; action is the exception, not the default
- **Multi-level** — monitors position-level P&L AND portfolio-level exposure AND market conditions that could affect the thesis
- **Alert-based** — effective monitoring uses price alerts and automated notifications rather than continuous manual attention
- **Time efficiency** — professional traders monitor many positions simultaneously; automated tools scale monitoring to portfolio size

## Behavior
```
Given: an open position with defined stop, target, and thesis parameters; real-time market data
Apply: continuously compare current market state to intervention criteria
       — stop triggered: exit immediately
       — target reached: exit or reduce per plan
       — thesis-break signal: evaluate exit regardless of P&L
       — no criteria met: no action; continue monitoring
Yield: either continued holding (most common) or specific intervention triggered by criteria
```

## Interactions
- **stop** — monitoring checks continuously whether stop price has been reached
- **thesis** — monitoring checks whether thesis conditions still hold
- **position** — monitoring tracks current position state and unrealized P&L
- **risk** — monitoring tracks aggregate portfolio risk; intervenes if limits approached
- **exit** — monitoring triggers exit when defined criteria are met

## Failure Modes
- **Micro-management** — reacting to every price tick rather than to meaningful state changes; churning the portfolio
- **Monitor neglect** — failing to monitor an open position; stop not triggered because no one is watching
- **Alert overload** — so many alerts that meaningful signals are buried in noise; desensitization to real interventions
- **Thesis drift** — subtly redefining the thesis to avoid having to exit a losing position; motivated monitoring

## Composes Into
- **trade** — monitor is the middle phase: enter → monitor → exit
- **position-management** — monitoring enables all position management decisions
- **risk-system** — real-time monitoring at portfolio scale is a core risk system function

## uncode.it Analog
**tap** — Monitor is the tap primitive: it observes the stream of market data and position state continuously without modifying it (unless criteria are met). Just as tap attaches to a data stream to extract information without changing the computation, monitor attaches to the market and position data stream to extract actionable information without intervening in the trade unless specific conditions trigger an action.
