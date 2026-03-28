---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: emitter
---

# Carbonate — L1 Brewing Primitive

## Primitive
Introduce CO2 into finished beer to achieve target volumes of carbonation; either through natural refermentation with priming sugar or forced CO2 injection.

## Role
Carbonation is the operation that gives beer its effervescent character. It is the last transformation before serving. Natural carbonation relies on residual or added yeast consuming a calculated quantity of priming sugar in a sealed vessel, producing CO2 that dissolves under pressure. Forced carbonation injects CO2 gas directly at a defined pressure and temperature. Each method has characteristic results: natural carbonation produces smaller, finer bubbles and adds slight complexity from refermentation; force carbonation is precise, fast, and consistent. The target level — measured in volumes of CO2 — is style-defined: 1.2 volumes for cask ale to 3.5 for Belgian wit.

## Properties
- **Natural carbonation** — priming sugar added; residual or added yeast ferments to CO2 in sealed vessel; 1–3 weeks
- **Force carbonation** — CO2 injected into keg at calculated pressure; hours to days to fully absorb
- **Target volumes** — style-specific; low (cask ale 1.0–1.2), moderate (ale 2.0–2.5), high (lager 2.5–2.8), very high (Belgian 3.0–3.5)
- **Pressure-temperature relationship** — CO2 solubility determined by temperature; colder = more CO2 at given pressure
- **Priming calculation** — based on volume of beer, temperature, and target volumes; sugar type affects flavor

## Behavior
```
Given: conditioned, packaged or keg beer; defined target carbonation level
Apply: either add calculated priming sugar at package, or force-carbonate at defined pressure
Yield: beer carbonated to target volumes; CO2 dissolved under pressure;
       released as effervescence on pour and in the glass
```

## Interactions
- **CO2** — the gas being introduced or produced
- **yeast** — required for natural carbonation; ferments priming sugar
- **temperature** — determines equilibrium pressure for force carbonation
- **package** — carbonation occurs in or must be maintained by the packaging vessel

## Failure Modes
- **Flat beer** — too little priming sugar; dead yeast; CO2 not retained (cap seal failure)
- **Over-carbonation** — too much priming sugar; unfinished fermentation at time of priming; bottle explosion
- **Hop creep** — enzyme-active dry hops continue fermentation; kegs and bottles over-carbonate unexpectedly
- **Inconsistent force carbonation** — temperature not stabilized before pressurizing; under- or over-carbonation

## Composes Into
- **package** — carbonation is part of the packaging operation for bottle-conditioned beers
- **the-glass-as-intention** — carbonation level is one of the most tangible design decisions a brewer makes

## uncode.it Analog
**emitter** — Carbonate is the `emitter` initialization primitive: it establishes the ongoing effervescent emission that defines the drinking experience. Like initializing an `emitter` that will continuously produce events, carbonating beer sets up the system whose continuous output — bubbles, foam, texture — will be experienced by every person who drinks it.
