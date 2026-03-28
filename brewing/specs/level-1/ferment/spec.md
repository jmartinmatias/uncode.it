---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: loop
---

# Ferment — L1 Brewing Primitive

## Primitive
Allow yeast to consume available sugars over days or weeks; the primary biological transformation that converts wort into beer.

## Role
Fermentation is the operation that defines brewing as distinct from every other food craft. It is not the brewer who makes beer — it is yeast. The brewer creates conditions (temperature, nutrients, oxygen at pitch), pitches the yeast, and then the loop begins: yeast consumes glucose and maltose, produces ethanol and CO2, secretes flavor compounds, manages its own environment. The brewer monitors but cannot accelerate. Primary fermentation takes 3–14 days depending on style, yeast strain, temperature, and gravity. The loop runs until sugars are exhausted or yeast activity ceases. Gravity readings confirm completion; a stable final gravity across 48 hours is the signal to proceed.

## Properties
- **Lag phase** — first 12–24 hours; yeast acclimates, multiplies, builds cell population
- **Log/high krausen phase** — exponential growth; most vigorous; CO2 production visible; flavors produced
- **Attenuation phase** — sugars depleting; activity slowing; gravity approaching terminal
- **Diacetyl rest** — temperature raise at end of fermentation to ensure yeast reabsorbs diacetyl
- **Temperature ramp profile** — intentional temperature changes during fermentation to control ester/fusel profile

## Behavior
```
Given: pitched wort at target temperature; viable yeast population; defined sugar content
Apply: fermentation across defined temperature profile over days to weeks
Yield: beer with defined alcohol level, characteristic flavor profile, and terminal gravity;
       gravity stable across 48 hours confirms completion
```

## Interactions
- **yeast** — the organism executing the loop
- **temperature** — primary control variable; determines rate and flavor character
- **sugar** — the substrate being consumed; determines loop duration and product
- **gravity** — the measurement tool that monitors loop progress and confirms completion

## Failure Modes
- **Stuck fermentation** — loop halts before terminal gravity; residual sugar; too sweet, under-strength beer
- **Temperature fluctuation** — inconsistent fermentation; stressed yeast; off-flavor production
- **Contamination** — wild yeast or bacteria outcompete pitched yeast; sourness, phenolic, or acetobacter (vinegar) notes
- **Fermentation too fast** — over-temperature; excessive fusel alcohols; harsh, hot beer

## Composes Into
- **condition** — follows primary fermentation; the maturation phase
- **transfer** — beer may be moved to secondary fermenter post-primary
- **mixed-fermentation** — technique that adds wild organisms to the fermentation loop

## uncode.it Analog
**loop** — Ferment is the `loop` primitive: yeast cycles continuously through sugar metabolism until the substrate is exhausted. Like a `loop` with a termination condition, fermentation runs until sugars are consumed (or yeast health fails) and then terminates, producing a stable final gravity. The loop cannot be shortcut; it runs until its condition is met.
