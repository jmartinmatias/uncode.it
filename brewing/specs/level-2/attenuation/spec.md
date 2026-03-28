---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: reduce
---

# Attenuation — L2 Brewing Primitive

## Primitive
The percentage of fermentable sugars consumed by yeast; the measure of how completely the wort was fermented; determines dryness, body, and alcohol content.

## Role
Attenuation is the completeness measure of fermentation. It quantifies how much of the wort's sugar content was converted to alcohol and CO2. Apparent attenuation is calculated from OG and FG: a beer starting at 1.060 and finishing at 1.010 has 83% apparent attenuation. High attenuation (80%+) produces dry, light-bodied, higher-alcohol beers (dry Irish stout, Belgian saison). Low attenuation (65–70%) produces sweeter, fuller-bodied beers (English mild, oatmeal stout). Attenuation is jointly determined by mash temperature (which sets wort fermentability), yeast strain (which sets maximum attenuation potential), and fermentation conditions (which enable or impair yeast performance).

## Properties
- **Apparent attenuation** — (OG - FG) / (OG - 1.000) × 100%; most common calculation
- **Real attenuation** — corrects for alcohol's effect on density readings; slightly lower than apparent
- **Limit of attenuation** — the maximum attenuation possible for a given wort; set by mash fermentability
- **Yeast attenuative range** — each strain has a characteristic range (e.g., 73–80%); cannot be exceeded
- **High attenuation** — >80%; dry, crisp, light-bodied; dry stout, saison, pilsner
- **Low attenuation** — <70%; sweet, full-bodied; English ales, milk stout

## Behavior
```
Given: wort with defined fermentability (from mash temperature); pitched yeast with known attenuation range
Apply: fermentation to terminal gravity
Yield: attenuation value that reflects both wort fermentability and yeast capability;
       body, sweetness, and alcohol all derive from this value
```

## Interactions
- **yeast-profile** — attenuation range is a key profile characteristic
- **temperature** — mash temperature determines wort fermentability ceiling
- **gravity** — attenuation calculated from OG and FG
- **sugar** — attenuation measures how much sugar was consumed

## Failure Modes
- **Low attenuation from stuck fermentation** — beer too sweet; under-strength; may referment in package
- **Lower attenuation than expected** — mash temperature too high; less fermentable wort; style misses target
- **Over-attenuation** — mash too fermentable; yeast too attenuative; beer thinner and drier than intended
- **False attenuation reading** — refractometer used post-fermentation without correction; apparent FG too low

## Composes Into
- **recipe** — target attenuation is implied by style and explicitly calculated from OG/FG targets
- **attenuation-target** — the technique of deliberately setting attenuation goal
- **balance** — attenuation determines residual sweetness on one side of the malt-hop balance

## uncode.it Analog
**reduce** — Attenuation is the `reduce` primitive as a completeness measure: it quantifies how much of the substrate was consumed during the reduction operation (fermentation). Like `reduce` which accumulates value by consuming input elements, fermentation reduces the wort's sugar content and the attenuation value reports what fraction of the original value was consumed.
