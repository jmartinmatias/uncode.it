---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: guard
---

# Stop — L1 Trading Primitive

## Primitive
A pre-defined price level at which an automatic exit order is triggered to limit loss; the operational implementation of maximum acceptable loss per trade.

## Role
The stop is the most important single tool in trading risk management. It converts the abstract concept of "risk 1% per trade" into a concrete, automatically enforced price level. Without a stop, losses can grow indefinitely — the trader who refuses to exit a losing position "because it might come back" is the trader who eventually has catastrophic losses. The stop removes the psychological decision from the moment of maximum pain and makes loss limitation automatic. A stop placed at the right level (where the thesis is invalidated) is not a sign of weakness; it is the definition of disciplined trading.

## Properties
- **Pre-definition** — stops must be defined at entry, not as the loss accumulates; stops adjusted downward under pressure are not stops
- **Thesis-linkage** — the best stops are placed where the trade thesis is invalidated, not where the loss is emotionally acceptable
- **Volatility-calibration** — stop distance must be at least 1-2 ATR (average true range) from entry; tighter stops are stopped out by normal volatility
- **Automation** — stops should be resting orders at the exchange, not mental notes; mental stops are not executed when they should be
- **Absolute limit** — once defined, stop price must not be moved in the adverse direction; moving the stop is rationalization, not risk management

## Behavior
```
Given: open position entered at E with stop at S (|E - S| = max acceptable loss per unit × size)
Apply: continuously monitor price
       if price reaches S: submit market order to close position immediately
Yield: position closed; realized loss = (E - S) × size × direction_sign; loss is bounded and known
```

## Interactions
- **size** — stop distance and size determine total dollar risk per trade: risk = |E - S| × size
- **volatility** — stop must be wider than typical daily volatility range; ATR-based stops adjust automatically
- **thesis** — thesis-based stops exit when the reason for the trade is invalidated, not at an arbitrary price level
- **exit** — stop triggers exit; is an automatic implementation of exit criteria
- **monitor** — monitoring checks whether stop has been reached

## Failure Modes
- **Stop-hunting** — placing stops at obvious technical levels (round numbers, recent swing lows) where market makers can trigger them
- **Moving the stop** — adjusting the stop adversely as price approaches; converts a risk management tool into a hope-management tool
- **Mental stops** — stops that exist only in the trader's mind; reliably not executed at the critical moment
- **Stop-averse sizing** — using position sizes so large that the stop loss is psychologically painful; leads to stop removal

## Composes Into
- **risk-management** — stop is the primary tool for per-trade risk management
- **trade** — stop is defined at entry and monitored until exit
- **exit-criteria** — stop is one of the three primary exit conditions (stop, target, thesis-break)

## uncode.it Analog
**guard** — Stop is the guard with automatic Err recovery: it checks a condition (has price reached the stop level?) and, when true, triggers an automatic protective response (exit the position). Just as a guard clause exits a function early when a precondition is violated, a stop exits a trade early when the maximum acceptable loss level is reached, before the loss can grow beyond the defined boundary.
