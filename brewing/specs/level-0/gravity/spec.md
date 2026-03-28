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
- **Apparent attenuation** — (OG - FG) / (OG - 1.000) × 100%; percentage of sugars consumed; "apparent" because alcohol is less dense than water, so FG understates true residual extract
- **Real attenuation** — corrects for the density effect of alcohol; true attenuation is 0.82 × apparent attenuation; used in commercial QC and lab analysis
- **ABV estimation** — (OG - FG) × 131.25 ≈ alcohol by volume percentage; accurate within ±0.3% for normal gravity ranges; high-gravity beers require more precise calculation
- **Degrees Plato** — the preferred scale in commercial brewing; 1°P ≈ 4 specific gravity points; 12°P = 1.048 SG; based on the mass fraction of sucrose in solution
- **Measurement tools** — hydrometer (absolute; inexpensive; temperature-corrected at 60°F); refractometer (quick; requires wort correction factor of 1.04 and Brix-to-SG conversion; reading changes after fermentation begins due to alcohol presence); digital densitometer (most accurate; Anton Paar DMA series is the commercial standard)
- **Terminal gravity confirmation** — fermentation is complete when gravity is stable across two readings taken 48 hours apart at the same temperature; a single reading is not confirmation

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
