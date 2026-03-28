---
reviewed: 2026-03-28
---

# Scale — Reasoning Pattern

## Pattern
Scaling is `map` over the ingredient list with a ratio function. A recipe serving 4 scaled to 12 applies the same ×3 transformation to every ingredient — but not every element of a recipe scales linearly.

## Structure
```
Given: recipe (ingredient list + steps) + target serving count
Apply: map(ingredients, fn=multiply_by_ratio); ratio = target/original; flag non-linear elements
Yield: scaled ingredient list + adjusted timing notes
```

## When to Use
- When cooking for a crowd and a recipe serves fewer
- When halving a recipe to avoid waste
- When converting a restaurant recipe to home scale
- When a recipe's quantities don't match available equipment (pan size, pot capacity)

## How It Works
1. Calculate ratio = target_servings / original_servings
2. Map each ingredient through `multiply(quantity, ratio)` independently
3. Flag non-linear ingredients: spices, salt, leavening agents (baking powder/soda), alcohol
4. Adjust non-linear ingredients manually — typically scale by ratio^0.75 rather than ratio^1
5. Note pan/vessel changes: 3× recipe needs a different vessel, which changes cook time

## Example
A chocolate cake recipe serves 8 needs to serve 24 — a 3× scale. Flour, butter, eggs, and milk map directly: 2 cups flour becomes 6 cups. But baking powder doesn't scale linearly — tripling it produces a bitter, overleaved cake. The correct scaling for leavening is roughly 2.5×, not 3×. Salt is similarly non-linear. Cook time may also increase if using a larger pan.

## Failure Modes
- Linear assumption for non-linear ingredients (×10 salt ≠ ×10 flavor — it ≈ ×10 inedibility)
- Forgetting that pan size changes with scale and pan size determines cook time
- Scaling time as if it's linear (a 3× roast doesn't take 3× as long)
- Using volume measurements for baking — weight is required for scaling to be accurate

## Composes With
- **map** — scale is the cooking-domain application of map over an ingredient list
- **ratio** — the scale factor is derived from ratio; ratio provides the invariant, scale applies it
- **guard** — validate that the computed ratio is reasonable before applying (ratio of 0.1 may make some ingredients unmeasurably small)

## Antidote
**ratio** — when precise proportions matter more than absolute quantities, work from ratio directly rather than scaling an existing recipe.
