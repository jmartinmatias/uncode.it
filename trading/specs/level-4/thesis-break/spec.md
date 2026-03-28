---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: err
---

# Thesis-Break — L4 Trading Primitive

## Primitive
The moment the specific reason a trade was entered is invalidated by market evidence; the condition that triggers mandatory exit regardless of current P&L.

## Role
Thesis-break is the most intellectually honest exit. A price-based stop says "I'm wrong because price went against me." A thesis-break says "I'm wrong because the reason I entered the trade is no longer true." Thesis-break exits are often more painful than stop exits — they may trigger when the position is still profitable or when the loss is smaller than the stop — but they are more correct. They exit when the trade's fundamental rationale is gone, not when price has moved to an arbitrary level. Mastering thesis-break exits is the difference between good trading and excellent trading.

## Properties
- **Evidence-based** — thesis-break is triggered by specific market evidence, not by price movement alone
- **P&L independence** — thesis-break exits regardless of current P&L; a profitable trade with a broken thesis is still an exit
- **Pre-specification** — the thesis-break conditions must be defined at entry; "I'll know it when I see it" is not a thesis-break
- **Higher priority than target** — if the thesis breaks while approaching a target, the exit happens immediately; the target is not a reason to hold when the reason for holding is gone
- **Documentation** — thesis-break conditions are part of the trade record; post-trade review assesses whether they were correctly specified and executed

## Behavior
```
Given: an open trade with a defined thesis T and documented thesis-break conditions B
Apply: monitor for conditions in B: fundamental event, contrary data, structural change
       if any condition in B is met: exit immediately at market, regardless of current P&L
       do NOT wait for price to reach stop or target; the reason for the trade is gone
Yield: trade closed at market; P&L may be positive or negative; thesis record updated
```

## Interactions
- **thesis** — the thesis is the source of the thesis-break definition; break conditions are derivable from the thesis
- **exit** — thesis-break triggers an immediate exit; it is the highest-priority exit signal
- **stop** — stop is the price-based exit; thesis-break is the condition-based exit; both are required
- **trade-review** — thesis-break events are specifically analyzed in review; was the break correctly identified?

## Failure Modes
- **Thesis-break rationalization** — redefining the thesis to exclude the evidence that would trigger a break; motivated reasoning to avoid exiting
- **Price-only monitoring** — watching the price but not the thesis conditions; only exiting at the stop, never at thesis invalidation
- **Undefined thesis-break** — no specific conditions defined at entry; "the thesis is fine, the price is just wrong"
- **Delayed exit** — recognizing thesis-break but waiting to see if price recovers; the correct action is immediate exit

## Composes Into
- **exit-criteria** — thesis-break is one of the three exit criteria
- **trade-review** — thesis-break identification and response is a key review element
- **process-over-outcome** — exiting on thesis-break regardless of P&L is the archetype of process discipline

## uncode.it Analog
**Err** — Thesis-break is the Err that triggers exit independent of price: it is the signal that the computation's fundamental assumption (the thesis) has been violated, making the result invalid regardless of its current apparent value. Just as an Err result indicates that the computation's internal state has been corrupted and continuing is not valid, a thesis-break indicates that the trade's internal rationale is corrupted and continuing is not justified.
