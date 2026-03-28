---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap
---

# Taste — L1 Mixology Primitive

## Primitive
Evaluate the drink before serving; adjust if needed; the quality control and calibration operation.

## Role
Tasting is the operation that closes the feedback loop. It is the moment where the recipe's specification meets physical reality. Ingredients vary (citrus acidity changes with season; spirits vary batch to batch); techniques have variance; and the bartender's palate is the instrument that catches the gap between intended and actual. A bartender who never tastes their cocktails before service is making assumptions. A bartender who tastes every drink is making guarantees.

## Properties
- **Timing** — taste after all ingredients are combined; before service and garnish
- **Instrument** — a straw, tasting spoon, or small pour from the shaker; enough volume to evaluate balance
- **Evaluation dimensions** — strong/weak (proof), sweet/tart balance, bitter presence, aromatic integration
- **Adjustment capability** — a splash of citrus, a barspoon of syrup, a dash of bitters; small additions to correct balance
- **Reference calibration** — the taster must have an internal model of what "correct" tastes like for that cocktail

## Behavior
```
Given: a cocktail that has been measured, mixed, and chilled
Apply: sample a small volume; evaluate balance across all flavor dimensions
Yield: confirmation that balance is correct (proceed to serve) or identification of
       the dimension that needs adjustment (add and re-taste); serves only when correct
```

## Interactions
- **ratio** — taste verifies that the ratio has been correctly executed and is in balance
- **all L0 atoms** — taste evaluates the expression of every atom in the final composition
- **adjust** — the corrective micro-operations that follow a taste that reveals imbalance
- **hospitality** — tasting before service is the bartender's promise to the guest

## Failure Modes
- **Not tasting** — serves an unverified drink; any measurement error reaches the guest
- **Palate fatigue** — tasting too many cocktails without refreshing palate; loses reference calibration
- **Tasting at wrong temperature** — evaluating a drink before it has chilled; sweetness and balance shift with temperature
- **Over-adjusting** — making large corrections based on a single taste; oscillating balance rather than tuning

## Composes Into
- **any cocktail service** — taste is the final check before the drink leaves the bar
- **recipe development** — taste is the engine of iterative refinement
- **spec-system** — tasting documented recipes verifies the spec is correct before it is committed

## uncode.it Analog
**tap** + **compare** — Taste is a tap (it observes without modifying) combined with a compare (it evaluates the current state against the target state). The tasting operation fires a sensory side effect, gathers information about the drink's balance, and produces a boolean: "correct" or "needs adjustment." Just as tap-then-compare is a common pattern for observing a pipeline's state without modifying it, taste observes the cocktail's state and produces an action trigger only when the comparison fails.
