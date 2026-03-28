# Trading Council

The trading council evaluates primitives on 5 dimensions reflecting what matters in surviving and profiting in markets.

## Dimensions

| Agent | File | Focus |
|---|---|---|
| Edge | `edge.md` | Statistical validity and falsifiability of the strategy's advantage |
| Discipline | `discipline.md` | Mechanical executability without discretion or emotion |
| Simplicity | `simplicity.md` | Operability under pressure without degradation |
| Risk Management | `risk-management.md` | Per-trade capital controls and stop placement |
| Capital Preservation | `capital-preservation.md` | Account survival against ruin, drawdown, and black swans |

## Pass Threshold

A primitive passes the trading council when:
- Average score across all 5 dimensions is **≥ 4.0**
- No individual dimension scores **below 3.0**

## Hard Gate

**Capital preservation is a hard gate.** Any primitive that threatens account survival fails the council regardless of its edge score, discipline rating, or simplicity. A trading strategy that cannot protect the capital base cannot be used — there is no compounding without survival.

## Usage

Run each dimension agent against the primitive independently. Collect the 5 scores. Compute the average. Apply the hard gate check. Issue the council verdict.
