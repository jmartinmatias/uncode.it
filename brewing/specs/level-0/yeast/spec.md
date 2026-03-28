---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: apply
---

# Yeast — L0 Brewing Primitive

## Primitive
The biological agent that converts sugars into alcohol, CO2, and flavor compounds; the irreplaceable transformation engine of fermentation.

## Role
Yeast is the brewer's most important collaborator and ultimately most important ingredient. Everything that precedes pitching — milling, mashing, boiling — is preparation for yeast. Saccharomyces cerevisiae (ale yeast) and Saccharomyces pastorianus (lager yeast) are the primary brewing strains, but Brettanomyces, Lachancea, and various wild yeasts all contribute to specific styles. Each strain has a characteristic attenuation range, flavor profile, temperature preference, and flocculation behavior. The brewer creates conditions; yeast makes the beer.

## Properties
- **Attenuation** — percentage of sugars consumed; determines body, dryness, and alcohol content
- **Fermentation temperature range** — each strain has optimal range; outside it produces off-flavors or stalls
- **Flocculation** — tendency of yeast to clump and settle; high flocculation = clear beer; low = hazy
- **Ester production** — higher temperatures and certain strains produce more esters (fruity flavors)
- **Fusel production** — excessive temperature or stressed yeast produces harsh higher alcohols
- **Pitching rate** — quantity of yeast cells pitched per milliliter; under-pitching stresses yeast; over-pitching produces clean but thin beer

## Behavior
```
Given: wort with defined OG, minerals, and dissolved oxygen; yeast at viable pitching rate
Apply: fermentation across defined temperature regime over days to weeks
Yield: beer with alcohol from sugar conversion, CO2, and characteristic flavor profile
       specific to strain, temperature, and wort composition
```

## Interactions
- **sugar** — yeast's primary fuel; consumption produces alcohol and CO2
- **temperature** — controls yeast metabolism rate and flavor compound production
- **oxygen** — essential at pitch for cell membrane synthesis; toxic to finished beer
- **pH** — optimal yeast activity in pH 4.5–5.5; mash and fermentation both affect this
- **yeast-profile** — the structural representation of a yeast strain's characteristics

## Failure Modes
- **Under-pitching** — stressed yeast produces excess fusels, sulfur, and fermentation stalls
- **Over-temperature** — excessive fusel alcohol production; harsh, hot flavors
- **Contamination** — wild yeast or bacteria outcompete pitched yeast; off-flavors
- **Yeast nutrient deficiency** — stalled fermentation, sulfur production (especially in mead)
- **Old or dead yeast** — poor viability; incomplete fermentation; stuck fermentation at high terminal gravity

## Composes Into
- **ferment** — the operation in which yeast performs primary transformation
- **yeast-profile** — the characterization of a strain's specific behavior
- **yeast-bank** — the brewery system for maintaining yeast cultures across batches

## uncode.it Analog
**apply** — Yeast is the `apply` primitive: it is the function that transforms wort into beer. Like `apply` which takes a function and applies it to an argument to produce a result, yeast takes wort and applies biological transformation to produce beer. Without `apply`, nothing is computed; without yeast, nothing ferments.
