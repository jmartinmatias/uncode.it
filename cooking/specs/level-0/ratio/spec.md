---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: constant
---

# Ratio — L0 Cooking Primitive

## Primitive
The proportion relationship between quantities; invariant regardless of scale, and the true specification of a recipe.

## Role
A ratio is not a recipe — it is more fundamental than a recipe. A recipe specifies quantities; a ratio specifies relationships. The 3:1 oil-to-acid ratio of a vinaigrette works whether you're making 100ml or 1 liter. The 1:2 rice-to-water ratio is invariant. Ratios are the compressed knowledge that makes scaling and improvisation possible.

## Properties
- **Scale invariance** — a ratio holds at any quantity; this is what makes it a primitive rather than a measurement
- **Relational** — always expresses a relationship between two or more quantities, not an absolute quantity
- **Generative** — from a ratio, any specific quantity can be derived; from a recipe, only the specified quantity
- **Mnemonic** — ratios are easier to remember and apply than specific quantities
- **Domain-specific** — different ratio dimensions matter in different contexts (weight for pastry, volume for liquids)

## Behavior
```
Given: a target quantity and a known ratio for a dish or structure
Apply: multiply each ratio term by the target quantity / reference unit
Yield: precise ingredient quantities that maintain the invariant relationships
       required for the dish to function correctly at any scale
```

## Interactions
- **measure** — ratios require measurement to instantiate; measure gives ratio concrete form
- **scaling-system** — scaling multiplies quantities while preserving ratios; ratio is the invariant
- **dough** — baker's percentages are the ratio system for bread; hydration % = water / flour × 100
- **emulsion** — the fat-to-acid ratio determines whether an emulsion is stable and how it tastes
- **season** — the salt ratio is more useful than a fixed salt quantity; calibrate to total mass

## Failure Modes
- **Treating a recipe as a ratio** — assuming specific quantities are inviolable when only the ratio matters
- **Ignoring non-linear ingredients** — leavening, spices, and salt do not scale linearly with batch size
- **Wrong reference unit** — using volume ratios for pastry where weight ratios are required
- **Ratio drift in scaling** — large batches of complex recipes where many small errors compound

## Composes Into
- **measure** — ratio × target quantity → specific measurements
- **scaling-system** — system for maintaining ratios at different volumes
- **dough** — baker's percentages define bread character
- **emulsion** — specific ratios determine stability and flavor

## uncode.it Analog
**constant** — Ratio is the constant primitive: the value that doesn't change regardless of what other values are modified. When you scale a recipe, everything changes except the ratios — they are the invariant truth of the dish, held constant while quantities float.
