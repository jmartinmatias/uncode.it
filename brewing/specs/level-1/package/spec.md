---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: result
---

# Package — L1 Brewing Primitive

## Primitive
Fill conditioned beer into its final vessel — bottle, can, or keg — under conditions that preserve quality, exclude oxygen, and prepare it for serving or distribution.

## Role
Packaging is the terminal operation of brewing — the point at which the beer becomes a product. Every decision made from mash to conditioning is finally committed here. Oxygen exclusion at packaging is the single most important quality factor for packaged beer shelf life. Counter-pressure filling, oxygen scavenging caps, and CO2-purged vessels are all techniques for minimizing dissolved oxygen in the package. The packaging choice also determines serving method: a bottle is self-contained; a keg is tapped; a can is portable. For bottle-conditioned beers, a small quantity of priming sugar is added before sealing, initiating a final in-package fermentation that carbonates and adds complexity.

## Properties
- **Oxygen at package** — must be minimized; commercial standard <100 ppb; best practice <30 ppb
- **Counter-pressure filling** — filling under CO2 pressure prevents CO2 outgassing and oxygen ingress
- **Priming sugar** — calculated sugar addition to bottle or keg before sealing; yeast ferments to carbonate
- **Keg vs. bottle vs. can** — different O2 ingress rates, serving requirements, and consumer experiences
- **Fill level** — headspace must be minimal and CO2-purged to prevent oxidation

## Behavior
```
Given: conditioned, carbonated or to-be-naturally-carbonated beer; clean, sanitized packaging vessel
Apply: counter-pressure fill under CO2; seal; store at appropriate temperature
Yield: sealed packaged beer with defined carbonation, minimal dissolved oxygen,
       and full flavor as developed through the brewing process
```

## Interactions
- **CO2** — carbonation gas and vessel-purging agent at packaging
- **oxygen** — the primary threat to be excluded at this step
- **condition** — packaging follows conditioning; beer must be ready before packaging begins
- **carbonate** — carbonation may complete in package through priming sugar

## Failure Modes
- **Oxygen pickup at package** — most common source of early staling; cardboard, papery notes
- **Undercarbonation** — flat beer; priming calculation error or dead yeast
- **Overcarbonation** — explosive bottle or gushing can; priming error or unfinished fermentation
- **Infection at package** — contaminated equipment; vinegar, ropy, or sour notes in non-sour beer

## Composes Into
- **packaging-line** — the brewery system executing this operation at scale
- **the-glass-as-intention** — packaging is the final link in the chain from intention to glass

## uncode.it Analog
**result** — Package is the `result` primitive: the final form in which the brewing computation is returned. Like a `result` that carries either `Ok(value)` or `Err(reason)`, packaged beer carries the success or failure of every decision made upstream — it is the complete record of the process expressed as a consumable product.
