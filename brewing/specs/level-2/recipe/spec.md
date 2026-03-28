---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: pipe
---

# Recipe — L2 Brewing Primitive

## Primitive
The complete specification of ingredients, quantities, temperatures, timing, and process from grain to glass; the plan that encodes a brewer's intention as an executable sequence.

## Role
The recipe is the complete formal statement of a beer's intended character and the process that produces it. It specifies the grain bill with quantities and ratios; the hop schedule with varieties, quantities, and timing; the yeast strain; the water profile and adjustments; the mash temperature and duration; the boil length; fermentation temperature; and conditioning time. A good recipe is not a description of what to do — it is an executable specification that another brewer with appropriate equipment could replicate. The recipe is also a knowledge artifact: historical recipes reveal what styles looked like in other eras; recipe development is the primary mechanism for innovation.

## Properties
- **Grain bill** — malts, adjuncts, quantities, and ratios
- **Hop schedule** — varieties, forms, quantities, timing, purpose
- **Yeast specification** — strain, pitch rate, fermentation temperature profile
- **Water profile** — target mineral profile and required adjustments
- **Process parameters** — mash temp/time, boil length, OG/FG targets, carbonation target
- **Scaling** — a recipe is defined in terms that can be scaled; ratios are the invariants

## Behavior
```
Given: defined set of ingredients and process parameters
Apply: execute process operations in sequence per recipe specification
Yield: beer with characteristics predictable from the recipe's design
       assuming equipment accuracy and process discipline
```

## Interactions
- **grain-bill** — the ingredient structure embedded in the recipe
- **hop-schedule** — the timed hop addition structure within the recipe
- **yeast-profile** — the yeast specification within the recipe
- **recipe-management** — the brewery system for documenting and iterating recipes

## Failure Modes
- **Incomplete specification** — missing parameters force brewer improvisation; unpredictable results
- **Scaling errors** — recipe converted from homebrew to commercial without accounting for efficiency and utilization changes
- **Ingredient substitution without adjustment** — different malt or hop lot characteristics not reflected in recipe update
- **Process deviation** — recipe executed differently than specified; batch-to-batch inconsistency

## Composes Into
- **recipe-management** — the system for maintaining recipes over time
- **process-consistency** — repeatable recipe execution is the foundation of consistency
- **style-tradition frameworks** — recipes are expressions of style frameworks

## uncode.it Analog
**pipe** — Recipe is the `pipe` primitive: the complete sequential specification from grain to glass. Like `pipe` which composes a series of functions where each output is the next function's input, the recipe composes milling, mashing, lautering, boiling, fermenting, conditioning, and packaging into an ordered sequence where each step's output is the next step's input.
