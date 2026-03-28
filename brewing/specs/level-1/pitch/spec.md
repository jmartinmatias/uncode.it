---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: spawn
---

# Pitch — L1 Brewing Primitive

## Primitive
Add yeast to chilled wort at a defined rate and temperature; the operation that initiates fermentation and determines its character.

## Role
Pitching is the moment brewing begins. Everything before — milling, mashing, boiling, chilling — was preparation. When yeast meets wort, the biological transformation that defines brewing starts. Pitch rate (cells per mL per degree Plato) determines fermentation character: under-pitching stresses yeast, produces excessive esters and fusels; over-pitching produces a clean but often thin, lifeless beer. Pitch temperature determines early fermentation character — a cold pitch followed by temperature rise produces cleaner beer than pitching warm. The brewer's control over fermentation character is highest at the moment of pitch and in the hours immediately after.

## Properties
- **Pitch rate** — typically 0.75–1 million cells/mL/°P for ales; 1.5–2 million cells/mL/°P for lagers
- **Yeast viability** — dead or old yeast reduces effective pitch rate; must be calculated from cell counts
- **Temperature at pitch** — typically at or just below fermentation target; cold start produces cleaner fermentation
- **Oxygen at pitch** — 8–10 ppm dissolved oxygen in wort; critical for yeast cell membrane synthesis
- **Dry yeast rehydration** — dried yeast must be rehydrated in warm water before pitching; direct dry pitch also possible

## Behavior
```
Given: chilled wort at target temperature with defined oxygen level; calculated yeast quantity
Apply: add yeast at pitch rate; gently mix; seal fermenter
Yield: inoculated wort; lag phase begins (yeast acclimates and multiplies);
       visible fermentation activity typically within 12–24 hours
```

## Interactions
- **yeast** — the biological agent being deployed
- **temperature** — pitch temperature is the first fermentation variable the brewer sets
- **oxygen** — dissolved oxygen in wort at pitch is essential; O2 must be present at this moment
- **ferment** — follows pitch; the biological transformation enabled by pitching

## Failure Modes
- **Under-pitch** — stressed yeast; slow start; excessive ester and fusel production; potential stall
- **Over-pitch** — too much yeast; rapid fermentation with insufficient time for character development; thin, clean-to-a-fault beer
- **Pitching too hot** — thermal shock or early excessive ester production
- **No O2 in wort at pitch** — yeast cannot build healthy cell membranes; impaired fermentation; off-flavors

## Composes Into
- **ferment** — pitch initiates fermentation
- **yeast-management** — pitch rate decisions are embedded in long-term yeast management practice
- **recipe** — pitch rate specification is an implicit or explicit recipe parameter

## uncode.it Analog
**spawn** — Pitch is `spawn`: it spawns a new fermentation process by introducing the biological agent into the prepared substrate. Like `spawn` which creates a new process with its own lifecycle, context, and termination condition, pitching yeast creates a fermentation process that runs independently of the brewer's subsequent actions — consuming sugars, producing compounds, and terminating when its substrate is exhausted.
