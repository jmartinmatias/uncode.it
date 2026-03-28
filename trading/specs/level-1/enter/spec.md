---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Enter — L1 Trading Primitive

## Primitive
Initiate a new position in an asset; commit capital to a specific thesis by sending the first order in a trade.

## Role
Enter is the application of a strategy to a specific opportunity. It converts signal → setup → decision into an actual position. Entry is the moment of commitment: capital is deployed, risk is accepted, and the thesis is tested against market reality. Entry quality matters — entering at a better price reduces required favorable movement to reach profit target and increases the distance to the stop. But obsessing over entry precision at the expense of acting on valid setups is a failure mode; missing a trade entirely is worse than entering slightly suboptimally.

## Properties
- **Thesis activation** — entry commits the trader to a specific directional thesis that must be monitored and eventually resolved
- **Risk inception** — the moment position risk begins; before entry, the risk is zero; after entry, it is live
- **Timing specificity** — entry price determines the risk-reward ratio of the trade; the same thesis entered at different prices has different risk-reward profiles
- **Setup-conditioned** — entry should only occur when defined setup criteria are met; entering without a setup is speculation without structure
- **Urgency calibration** — some setups allow limit entry at the desired price; others require immediate market entry before the opportunity closes

## Behavior
```
Given: a validated setup, defined entry criteria all met, sized position ready
Apply: submit buy or sell order at entry price (market or limit)
Yield: filled position at entry price; thesis now live; risk management (stop, monitor) initiated
```

## Interactions
- **setup** — entry is only valid when setup criteria are satisfied; entering without setup is noise trading
- **size** — position size must be determined before entry; enter with defined size or don't enter
- **stop** — stop price is defined at entry; risk per trade = (entry price - stop price) × size
- **thesis** — entry activates the thesis; the trade must be exited when the thesis is invalidated
- **execute** — the operational mechanism through which entry becomes a filled position

## Failure Modes
- **Chasing** — entering after a large move, when the setup is no longer valid; entering at the worst price
- **Setup blindness** — entering because price is moving without verifying that entry criteria are met
- **Undefined exit** — entering a trade without defining the stop and target; risk is unbounded
- **Hesitation** — failing to enter when all criteria are met due to fear; missing valid setups repeatedly

## Composes Into
- **trade** — enter is the first phase: enter → manage → exit
- **setup** — entry is the execution of the setup pattern
- **position-management** — position management begins immediately after entry

## uncode.it Analog
**apply** — Enter is the apply primitive: it applies the strategy function to a specific opportunity, producing a live position. Just as apply takes a function and an argument and produces a result by executing the function, enter takes a strategy and a setup and produces a position by executing the trade. The strategy has been defined in advance; enter is the moment it is applied to a specific market context.
