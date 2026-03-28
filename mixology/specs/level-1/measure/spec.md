---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: compare
---

# Measure — L1 Mixology Primitive

## Primitive
Pour a precise quantity using a jigger or technique; accuracy determines balance.

## Role
Measure is the precision operation. It converts the abstract ratio into a concrete volume. Without accurate measuring, a cocktail's balance is a guess — and guessing at balance is how drinks become inconsistent, under-poured, or over-poured. The jigger is not a shortcut; it is the instrument that makes reproducibility possible. Free-pouring requires thousands of repetitions to approximate what a jigger achieves immediately.

## Properties
- **Tool** — jigger (double-ended, 1 oz / 2 oz standard), measured pour spout, graduated cylinder, syringe for small volumes
- **Precision standard** — professional cocktail accuracy is ±0.125 oz; within that range flavor balance holds
- **Speed** — measuring adds seconds; the tradeoff is consistency; fast service at scale requires efficient measuring
- **Volume conventions** — 1 oz = 30 mL; ¾ oz = 22 mL; ½ oz = 15 mL; 1 dash ≈ 0.6 mL
- **Reference calibration** — the jigger is always measuring against the recipe's constant ratios

## Behavior
```
Given: a recipe specification with volumes and ratios
Apply: jigger or counting technique for each ingredient
Yield: precisely measured volumes where the ratio relationship between
       spirit:sweet:sour:modifier is maintained within recipe tolerance
```

## Interactions
- **ratio** — measure makes the ratio concrete and reproducible
- **all L0 atoms** — every atom in the cocktail passes through measure before combining
- **taste** — after measuring and combining, taste verifies whether measurement achieved intended balance

## Failure Modes
- **Rounding errors** — approximating ¾ oz as "half" of a jigger; 25% measurement error destroys balance
- **Over-pouring** — generous pours seem hospitable but disrupt balance and cost control
- **Not measuring bitters** — treating dashes as uncountable; bitters are concentrated and require consistency
- **Using volume for ingredients that should be measured by taste** — measuring when adjustment is needed

## Composes Into
- **any cocktail** — measure is the first operation in every recipe
- **spec-system** — consistent measurement is what makes specs reproducible across bartenders
- **batch-program** — precise measurement scales to volume; batch requires the most accurate measuring

## uncode.it Analog
**compare** — Measure is the compare operation: it takes an ingredient and evaluates it against the reference standard (the recipe's specified volume), producing a result (the measured quantity) that either matches or doesn't. Just as compare produces a boolean truth value by holding one value against another, measure produces an accurate pour by holding the physical quantity against the jigger's calibrated reference.
