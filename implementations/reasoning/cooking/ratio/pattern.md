---
reviewed: 2026-03-28
---

# Ratio — Reasoning Pattern

## Pattern
Ratio is `constant` — certain cooking relationships are invariant regardless of quantity. Bread is 5:3 flour:water. Vinaigrette is 3:1 oil:acid. Brine is 5% salt:water by weight. The ratio is the recipe; quantities are just scale applied to the constant.

## Structure
```
Given: dish type + target quantity
Apply: constant(ratio_for_dish_type); scale the ratio to the target quantity
Yield: precise quantities derived from the ratio + scale
```

## When to Use
- When cooking without a recipe but knowing the dish type
- When scaling a recipe — derive the ratio first, then scale from ratio rather than from the original recipe
- When troubleshooting a failed baked good (was the ratio off?)
- When improvising in a class of dishes (any pasta dough, any vinaigrette, any brine)

## How It Works
1. Identify the dish type and its governing ratio (baking ratios by weight; cooking ratios by weight or volume)
2. Hold the ratio constant — this is the invariant
3. Choose a base quantity (target batch size or a convenient anchor measurement)
4. Derive all other quantities from the ratio applied to the base quantity
5. Note where the ratio is a starting point vs a hard requirement (vinaigrette 3:1 is a starting point; bread hydration is a hard requirement)

## Example
You want to make a brine for chicken: 5% salt by weight means 50g salt per 1000ml water. Want to brine in 3 liters of water? The ratio is constant: 3000ml × 5% = 150g salt. No recipe needed — the ratio is the recipe. If you add aromatics, the ratio doesn't change; only the quantities of supplementary ingredients vary.

## Failure Modes
- Treating a ratio as a complete recipe — ratio gives proportions, not technique or sequence
- Using volume instead of weight for baking ratios — volume measurements introduce enough variance to break ratios
- Confusing ratio with guideline — 3:1 vinaigrette is a starting point that season adjusts; bread hydration is a hard requirement
- Applying a ratio for the wrong dish class (pasta dough ratio ≠ bread dough ratio — different structure required)

## Composes With
- **constant** — ratio is the cooking-domain instantiation of constant; it doesn't change with scale
- **scale** — ratio × scale factor = final quantities; ratio provides the invariant, scale applies it
- **guard** — validate that the ratio produces a chemically or biologically sound result before proceeding

## Antidote
**recipe** — when ratio alone is insufficient because you also need sequence, technique, and timing, follow the full recipe rather than reasoning from ratio alone.
