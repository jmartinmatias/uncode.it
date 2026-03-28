---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: inject
---

# Cold-Side Acidification — L3 Brewing Primitive

## Primitive
Add lactic acid or use a brief Lactobacillus fermentation to achieve target acidity in finished beer without full sour fermentation; a faster, more controlled pathway to tart character.

## Role
Cold-side acidification is the controlled shortcut to sourness. Full mixed fermentation takes months or years; Berliner Weisse sour mashing takes days but requires careful management. Cold-side acidification achieves the target pH and perceived tartness by direct addition of lactic acid (or other food-grade acids) to finished beer, or by a brief Lactobacillus kettle sour process (24–48 hours). It is faster, more repeatable, and more predictable than biological sourness. The trade-off: it lacks the complexity of true mixed fermentation and cannot produce Brettanomyces character. For styles where clean tartness is the goal (Gose, Berliner Weisse, fruit sours), cold-side acidification is efficient and appropriate.

## Properties
- **Direct lactic acid addition** — lactic acid in food-grade solution added to taste; immediate control
- **Kettle souring** — wort pre-acidified by Lactobacillus at 38–43°C over 24–48 hours before boil
- **Target pH** — typically 3.4–3.8 for noticeable tartness; measured with pH meter
- **Acid choice** — lactic (clean, dairy); citric (bright, citrusy); phosphoric (neutral flavor); tartaric (wine-like)
- **Post-fermentation addition** — acid added after fermentation; pH adjusted to final target

## Behavior
```
Given: finished or fermenting beer; defined target pH
Apply: calculate required acid addition; add incrementally; measure pH after each addition
Yield: beer at target pH with clean tartness character;
       no biological complexity from mixed fermentation organisms
```

## Interactions
- **pH** — the target parameter being adjusted
- **sour** — cold-side acidification produces sour beers; different method than biological
- **yeast** — low pH inhibits some yeast strains; must be checked for compatibility

## Failure Modes
- **Over-acidification** — pH too low; harsh, vinegar-like bitterness; difficult to correct
- **Uneven mixing** — acid added without proper mixing; inconsistent pH in batch
- **Wrong acid choice** — citric acid in a style that should have clean lactic character; off-style tartness
- **pH measured at wrong temperature** — temperature-dependent readings; must correct for sample temperature

## Composes Into
- **sour** — produces sour beers through non-biological pathway
- **recipe** — acidification target pH is a recipe parameter
- **quality-control** — pH measurement is a critical quality checkpoint

## uncode.it Analog
**inject** — Cold-side acidification is the `inject` primitive: it introduces a specific compound (lactic acid) directly into the finished product to achieve a defined property (pH/tartness) without running the full biological process that would naturally produce it. Like `inject` which inserts a dependency directly rather than constructing it through the full dependency chain, cold-side acidification injects the acidity rather than fermenting it.
