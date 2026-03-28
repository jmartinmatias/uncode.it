---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: scale
---

# Recipe Scaling — L4 Brewing Primitive

## Primitive
Converting a recipe from one batch size to another while accounting for the non-linear changes in hop utilization, yeast pitch rate, evaporation rate, and equipment efficiency that accompany scale change.

## Role
Recipe scaling is not multiplication. Moving a 20L homebrew recipe to a 2000L commercial batch changes more than quantities — it changes physics. Larger batches have lower evaporation rates (surface-to-volume ratio changes); hop utilization changes with wort density and boil vigor; yeast pitch rate per unit volume changes; oxygen contact time during transfers changes; temperature gradients in the vessel change. The brewer who simply multiplies all quantities by 100 and expects the same result will be disappointed. Recipe scaling is the systematic translation of brewing intent across equipment differences, requiring understanding of which parameters are linear (grain bill ratios, water profile ppm) and which are not (hop utilization, evaporation, oxygen).

## Properties
- **Linear parameters** — grain bill ratios, water mineral ppm, yeast attenuation range; scale linearly
- **Non-linear parameters** — hop utilization (wort gravity affects isomerization), evaporation rate, pitch rate
- **Equipment efficiency** — homebrew system efficiency 65–70%; commercial system 75–85%; grain bill must adjust
- **Boil geometry** — larger vessels have different boil behavior; DMS production and hop utilization differ
- **Pitch rate scaling** — cells/mL/°P is the relevant unit; scales with volume and gravity, not linearly with quantity

## Behavior
```
Given: source recipe at source batch size; target batch size and equipment efficiency
Apply: apply linear scaling to grain and water; apply non-linear corrections to hops and yeast
Yield: scaled recipe that produces beer equivalent to source recipe
       when executed in target equipment
```

## Interactions
- **recipe** — scaling transforms one recipe specification into another
- **hop-schedule** — hop utilization must be recalculated; not a simple multiplication
- **yeast-management** — pitch rate per unit volume must be maintained; not just a ratio of original quantity

## Failure Modes
- **Simple multiplication** — non-linear parameters unaccounted; different beer than intended
- **Efficiency mismatch** — homebrew efficiency assumed in commercial recipe; over-gravitated wort
- **Hop utilization ignored** — scaled commercial recipe back to homebrew; wrong IBU
- **Physical space ignored** — scaled recipe requires vessel size the brewer doesn't own

## Composes Into
- **recipe-management** — scaling is a core recipe management operation
- **brewhouse** — scaling defines the equipment system requirements

## uncode.it Analog
**scale** — Recipe scaling is the `scale` primitive: the operation of changing the size of a system while preserving its essential proportions, with explicit handling of properties that do not scale linearly. Like `scale` in a graphics or layout system that applies linear transforms to some properties while handling aspect ratios and non-linear dependencies separately, recipe scaling translates size while managing the physics that don't just multiply.
