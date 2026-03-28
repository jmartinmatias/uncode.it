---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: compare
---

# Gravity — L0 Brewing Primitive

## Primitive
The measure of dissolved sugars in the wort; the before-and-after comparison that quantifies fermentation progress, predicts alcohol content, and reveals attenuation.

## Role
Gravity is brewing's primary measurement. Original gravity (OG) measured at pitch tells the brewer how much fermentable material is in the wort — and therefore the upper bound of alcohol content. Final gravity (FG) measured at fermentation completion reveals how much was consumed, establishing actual alcohol by volume and attenuation percentage. The difference between OG and FG is the measurement of transformation. A high OG combined with a high FG means a sweet, full-bodied beer; a high OG with a low FG means a dry, high-alcohol beer. Gravity is the numerical language in which the brewer reads fermentation.

## Properties
- **Original gravity (OG)** — measured in specific gravity units (1.050, 1.080) or degrees Plato; reflects wort sugar concentration at pitch
- **Final gravity (FG)** — measured at fermentation completion; residual sugars; determines body and sweetness
- **Apparent attenuation** — (OG - FG) / (OG - 1.000) × 100%; percentage of sugars consumed
- **ABV estimation** — (OG - FG) × 131.25 ≈ alcohol by volume percentage
- **Measurement tools** — hydrometer (absolute; inexpensive), refractometer (quick; requires correction after fermentation), digital densitometer (most accurate)

## Behavior
```
Given: wort at defined temperature with dissolved sugar content
Apply: hydrometer or refractometer measurement
Yield: specific gravity reading that predicts alcohol potential (OG)
       or confirms fermentation completion (FG stable across 48 hours)
```

## Interactions
- **sugar** — gravity directly reflects dissolved sugar concentration
- **yeast** — yeast activity drives gravity from OG toward FG
- **attenuation** — derived directly from OG-FG comparison
- **recipe** — target OG is set by recipe; achieving it confirms mash efficiency

## Failure Modes
- **Measuring hot wort** — uncorrected hydrometer reads low; false target OG
- **Gravity not fully attenuated** — packaging before stable FG causes overcarbonation; bottle bombs
- **Low OG from poor mash efficiency** — under-extraction; low-alcohol beer; adjustable with DME addition before pitch
- **Assuming FG is done too early** — single reading; always confirm with two readings 48 hours apart

## Composes Into
- **attenuation** — derived from OG and FG comparison
- **recipe** — target OG and FG define the recipe's intended character
- **off-flavor-diagnosis** — unexpected OG or FG is a primary diagnostic signal

## uncode.it Analog
**compare** — Gravity is the `compare` primitive in measurement form: it only generates meaning when OG and FG are compared. Like `compare` which yields insight through relation rather than absolute value, gravity at a single point tells little; the before-and-after comparison reveals how much transformation occurred, how much remains, and whether the beer is what the recipe intended.
