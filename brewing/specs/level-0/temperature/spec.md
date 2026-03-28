---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: signal
---

# Temperature — L0 Brewing Primitive

## Primitive
The primary process variable controlling enzymatic reactions, yeast activity, and flavor development; always defined relative to a biological or chemical optimum.

## Role
Temperature is the lever the brewer has the most direct control over. In the mash, temperature determines which enzymes are active: beta-amylase works optimally at 63–65°C producing a dry, fermentable wort; alpha-amylase at 68–72°C produces a fuller-bodied, less fermentable wort. In fermentation, temperature controls yeast ester and fusel production. In conditioning, cold temperature causes proteins and tannins to precipitate out of solution, clarifying the beer. Every brewing process step has a temperature optimum, a range of tolerance, and a failure mode above and below.

## Properties
- **Mash temperature** — 62–72°C range; beta-amylase active below 66°C; alpha-amylase dominant above 67°C
- **Fermentation temperature** — ale yeast typically 18–22°C; lager yeast 8–12°C; kveik strains up to 40°C
- **Conditioning temperature** — near-freezing (0–4°C) for lagering; promotes clarity and flavor integration
- **Pitch temperature** — wort chilled to yeast's lower fermentation range to minimize early ester production
- **Relative measurement** — temperature is always meaningful only relative to the specific yeast strain's or enzyme's optimum

## Behavior
```
Given: a biological process (enzymatic conversion, yeast fermentation, conditioning)
       with a defined temperature optimum and tolerance range
Apply: controlled temperature environment across the process duration
Yield: predictable enzymatic or biological outcome;
       deviation from optimum produces characteristic off-results
```

## Interactions
- **yeast** — temperature directly controls yeast metabolic rate and flavor compound production
- **time** — temperature and time interact; higher temperature shortens process time but may introduce off-flavors
- **mash** — mash temperature determines wort fermentability
- **pH** — enzyme optima shift with both temperature and pH simultaneously

## Failure Modes
- **Too cold for enzymes** — mash temperature too low; conversion incomplete; low extract yield
- **Too hot for yeast** — excessive fusel alcohol production; yeast death above 40°C (most strains)
- **Temperature swings** — inconsistent fermentation; stressed yeast; off-flavor production
- **Warm conditioning** — diacetyl and sulfur not driven off; green beer character persists

## Composes Into
- **mash** — the environment where temperature determines enzymatic activity
- **ferment** — the process whose character is primarily shaped by temperature
- **condition** — the final cold phase that clarifies and integrates

## uncode.it Analog
**signal** — Temperature is `signal`: it carries information about what biological reactions are possible at this moment. Like a `signal` that gates what operations can proceed, temperature signals which enzymes are active (beta-amylase below 66°C, alpha-amylase above 67°C), what ester production rate is occurring, and whether conditioning is proceeding. Temperature does not perform reactions — it signals their permission.
