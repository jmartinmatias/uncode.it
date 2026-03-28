---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: map
---

# Position-Management — L4 Trading Primitive

## Primitive
The ongoing set of decisions about scaling, hedging, stop adjustment, and sizing of a live position between entry and exit; managing the position dynamically as market conditions evolve.

## Role
Position management is what happens between entry and exit. It is the active phase of the trade: deciding whether to scale in as the thesis confirms, whether to take partial profits when price reaches intermediate targets, whether to move the stop to lock in gains (trailing stop), and whether to add a hedge when conditions change. Good position management can improve an average entry into a profitable trade; poor position management can destroy an excellent entry. The discipline is knowing which adjustments are thesis-driven and which are emotional.

## Properties
- **Thesis-driven adjustments only** — all position management decisions must be justified by the thesis or predefined rules; emotional adjustments are disallowed
- **Stop adjustment discipline** — stops can only be moved in the favorable direction (trailing); moving stops adversely is a risk management violation
- **Partial exit option** — taking partial profits at intermediate targets while holding a residual position captures some profit while maintaining exposure
- **Scaling conditions** — adding to a position must require fresh confirmation of the thesis, not just desire for larger position size
- **Simplicity preference** — complex position management rules are harder to execute under pressure; simple rules (half-size at first target, stop to breakeven) are more reliable

## Behavior
```
Given: an open position with defined entry, stop, and thesis; evolving market conditions
Apply: if price moves favorably AND thesis confirms: consider adding (scale in)
       if price reaches intermediate target: consider partial exit, stop move to breakeven
       if price moves adversely: hold if thesis intact; exit if stop reached or thesis breaks
       if market conditions change: evaluate whether thesis still holds
Yield: position state continuously updated; risks reduced as thesis confirms; exposure closed as thesis resolves
```

## Interactions
- **scale** — the operation for adding to or reducing position in increments
- **stop** — stop adjustment (trailing) is a key position management action
- **thesis** — all position management decisions are evaluated against the current thesis state
- **hedge** — adding a hedge may be appropriate when market conditions change but thesis remains intact
- **monitor** — monitoring is the continuous observation that enables position management decisions

## Failure Modes
- **Over-management** — adjusting the position based on every minor price movement; creating unnecessary costs and confusion
- **Under-management** — no action between entry and exit; missing opportunities to lock in gains or reduce risk
- **Emotional averaging** — adding to a losing position based on hope rather than fresh thesis confirmation
- **Stop-moving ratchet** — moving the stop adversely each time price approaches it; the stop becomes meaningless

## Composes Into
- **trade** — position management is the middle phase of every trade
- **risk-management** — position management is the dynamic component of risk management
- **trade-review** — position management decisions are specifically reviewed for quality

## uncode.it Analog
**map** — Position management is map applied continuously over time to the position: at each time step, the same evaluation function (is the thesis intact? are there scaling conditions? should the stop move?) is applied to the current position state, transforming it according to the result. Just as map transforms each element of a sequence with the same function, position management applies the same decision function to the position state at each meaningful market update.
