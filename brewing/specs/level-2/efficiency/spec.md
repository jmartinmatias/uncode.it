---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: constant
---

# Efficiency — L2 Brewing Structure

## Primitive
The ratio of sugars actually extracted from the grain bill to the theoretical maximum extractable, expressed as a percentage; the system-level constant that characterizes how well a brewery's equipment and process converts grain into fermentable wort.

## Role
Every grain has a published potential — the maximum sugar content extractable under ideal laboratory conditions. Real brewing systems never achieve this maximum. Crush quality, mash geometry, temperature distribution, lauter design, and sparge technique all introduce losses. Efficiency is the measure of what fraction of the theoretical maximum actually made it into the kettle.

Efficiency is not a single-batch result — it is a system property. A well-characterized brewery knows its efficiency is consistently 72–75%. This constant is built into every recipe calculation. A brewery that assumes 80% efficiency but actually achieves 72% produces consistently under-strength beer and can't understand why.

Three efficiency figures are commonly tracked:
- **Conversion efficiency** — how much starch was converted to sugar in the mash (typically 95–100% in a healthy mash)
- **Lauter efficiency** — how much of the converted sugar made it into the kettle (varies with sparge technique)
- **Brewhouse efficiency** — the combined end-to-end figure: actual kettle gravity × volume / theoretical from grain bill (the most commonly reported number)

The calculation:
`brewhouse_efficiency = (OG_points × volume_L) / (grain_bill_potential_points × grain_weight_kg) × 100`

Where grain bill potential is the sum of each malt's PPG (points per pound per gallon) × weight.

## Properties
- **System specificity** — efficiency is a property of a specific brewery setup, not of brewing in general; different mash tun geometry, lauter design, crush, and sparge technique all contribute; a system that achieves 78% cannot be directly compared to a system that achieves 68% without understanding all the variables
- **Repeatability** — efficiency that varies more than ±3% batch-to-batch indicates a process consistency problem; common sources of variance: crush setting (gap changes across batches), sparge water temperature (too hot = tannin extraction; too cold = slow runoff), or mash thickness changing the grain bed characteristics
- **Three-component breakdown** — conversion efficiency (how much starch converted to sugar in the mash, typically 95–100%); lauter efficiency (how much of the converted sugar left the mash tun, typically 85–95%); brewhouse efficiency (combined end-to-end figure = conversion × lauter efficiency; the most commonly reported number)
- **PPG values for common malts** — pale 2-row: 37 PPG; pale 6-row: 35 PPG; Munich: 35 PPG; crystal 60: 33 PPG; roasted malt: 25 PPG; flaked corn: 40 PPG; flaked oats: 33 PPG; wheat malt: 38 PPG; the theoretical maximum is the sum of (weight_lb × PPG) for the grain bill
- **Style sensitivity** — high-adjunct recipes (flaked corn, rice) have higher potential PPG but require sufficient diastatic power from base malt to convert them; under-conversion of adjuncts reduces efficiency despite high theoretical potential; wheat malt extracts at similar rates to barley when milled correctly but can cause stuck lauter without rice hulls
- **Crush dependency** — finer crush increases extraction (more starch exposed) but risks stuck lauter (husk integrity needed for filter bed); the efficiency-lauterability tension is managed by a consistent two-roller crush gap (typically 0.030–0.045 inches for homebrewing)
- **Efficiency at high gravity** — high-gravity batches with high grain-to-water ratios extract more efficiently in the mash (high enzyme-to-substrate ratio) but lose efficiency in the lauter (more absorbed in the grain cake at lower sparge volume); the net effect varies by system

## Behavior
```
Given: pre-boil gravity (measured) + pre-boil volume (measured) + grain-bill (weights + PPG values)
Apply: actual_points = OG_points × volume_gal
       theoretical_points = sum(weight_lb × PPG for each grain)
       efficiency = actual_points / theoretical_points × 100
Yield: a percentage representing system extraction performance
       → used to calibrate future recipes: scale grain bill up until
         expected_OG = target_OG (assuming this efficiency constant)
```

## Interactions
- **measure** — efficiency is calculated entirely from measured values (pre-boil gravity + volume); without `measure`, efficiency cannot be known
- **grain-bill** — the theoretical maximum is derived from the grain-bill's composition and weights
- **mash** — conversion efficiency (the mash contribution to overall efficiency) is the first sub-component
- **lauter** and **sparge** — lauter efficiency (what fraction of converted sugar leaves the mash tun) is the second sub-component
- **brew-log** — efficiency is recorded in the brew-log for each batch; the pattern across logs reveals the system constant and its variance

## Failure Modes
- **Assuming a published efficiency** — using 75% because a recipe calculator defaulted to it, without measuring actual system efficiency; produces systematic OG miss every batch
- **High efficiency variance** — efficiency swings 65%–80% batch to batch; indicates crush inconsistency, sparge temperature variation, or geometry changes; the "constant" is not constant
- **Conflating conversion and brewhouse efficiency** — reporting high conversion efficiency (98%) while brewhouse efficiency is 68% due to lauter losses; each stage must be tracked separately to diagnose where losses occur
- **Over-sparging to recover efficiency** — chasing higher extraction by sparging past reasonable pH limits; tannin extraction increases; efficiency rises but beer quality falls
- **Not recalibrating after equipment change** — new mash tun, new pump, new crush setting; all change the efficiency constant; recipes must be recalibrated

## Composes Into
- **recipe** — every recipe calculation depends on an efficiency assumption; actual efficiency replaces the assumption once it is known
- **brew-log** — efficiency is a calculated entry in every brew-log; the pattern across logs defines the system constant
- **process-consistency** — low efficiency variance is the definition of a consistent hot-side process

## uncode.it Analog
**constant** — Efficiency is `constant`: once characterized through repeated measurement, it is a fixed value that parameterizes every subsequent recipe calculation. Like a `constant` which is defined once and referenced everywhere, the brewer's system efficiency is established through batch history and then used as the stable input to all future grain-bill calculations. When the constant changes (new equipment, process change), the system must be re-characterized — just as changing a constant requires updating all its dependents.
