---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: defer
---

# Condition — L1 Brewing Primitive

## Primitive
Allow beer to mature, clarify, and develop at cold temperature; removes off-compounds, integrates flavors, and prepares beer for packaging.

## Role
Conditioning is the patience operation. After primary fermentation, beer is technically "done" in that sugars are consumed — but it is not ready. Green beer contains diacetyl (butter), sulfur compounds, residual yeast in suspension, and flavor compounds that have not yet integrated. Cold conditioning allows yeast to reabsorb diacetyl through the enzymatic diacetyl rest, sulfur compounds to off-gas, proteins and polyphenols to precipitate out, and flavor to round and integrate. Lager conditioning (lagering) at near-freezing for 4–8+ weeks is the most demanding form; ales may condition in 1–2 weeks. Wild beers may condition for months to years.

## Properties
- **Temperature** — 0–4°C for lagering; 10–15°C for ale conditioning; warmer for wild beer character development
- **Duration** — weeks for most ales; months for lagers; years for barleywines and gueuze
- **Diacetyl reduction** — yeast reabsorbs diacetyl precursors at temperatures above 14°C; a "diacetyl rest" before cold crash
- **Cold crash** — dropping temperature to near-freezing; promotes yeast and protein flocculation; rapid clarity
- **Dry-hop conditioning** — dry hops added during cold conditioning; aroma extraction at cold temperature

## Behavior
```
Given: fermented beer with residual off-compounds; viable yeast in suspension
Apply: cold conditioning at defined temperature for defined duration
Yield: beer with reduced diacetyl and sulfur; clarified; integrated flavors;
       ready for packaging or dry-hop addition
```

## Interactions
- **time** — conditioning is defined by its use of time; cannot be rushed without quality loss
- **temperature** — cold temperature drives precipitation and off-compound removal
- **yeast** — residual yeast performs diacetyl reabsorption during conditioning
- **CO2** — conditioning tank maintained under CO2 pressure to prevent oxidation

## Failure Modes
- **Rushing conditioning** — diacetyl remains; green beer flavors persist into packaged product
- **Conditioning at too high temperature** — yeast autolysis risk (meaty, brothy flavors)
- **No diacetyl rest** — low-temperature crash before yeast has reabsorbed diacetyl; buttery finish
- **Oxygen pickup during conditioning** — stale, oxidized beer in the can or bottle

## Composes Into
- **package** — conditioning precedes packaging; the beer is not ready to package before conditioning
- **recipe** — conditioning time and temperature are explicit recipe parameters for style-appropriate result
- **patience** — conditioning is the primary expression of the patience philosophy

## uncode.it Analog
**defer** — Condition is the `defer` primitive: it explicitly uses time as its mechanism. Like `defer` which delays execution until dependencies are resolved, conditioning holds the beer in suspension while biological and chemical processes complete. The beer cannot be what it needs to be before this deferred operation finishes.
