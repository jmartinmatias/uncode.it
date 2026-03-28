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
- **Mash temperature** — 62–72°C practical range; beta-amylase active at 62–66°C (produces fermentable maltose; denatures above 66°C); alpha-amylase dominant at 67–72°C (produces dextrins and body; stable to 76°C); the mash temperature setpoint is the single most influential decision for wort fermentability
- **Fermentation temperature** — ale yeast typically 18–22°C; lager yeast 8–12°C; kveik strains 35–42°C; Belgian Trappist strains 22–28°C; fermenting 2–3°C above the optimal range dramatically increases ester and fusel production
- **Temperature-ester relationship** — ester production (isoamyl acetate, ethyl acetate, ethyl hexanoate) increases roughly exponentially with fermentation temperature above the strain's optimum; a 3°C overshoot can double the ester content; temperature control in the first 72 hours is most critical when most ester formation occurs
- **Conditioning temperature** — near-freezing (0–4°C) for lagering; promotes cold-break precipitation; chill haze proteins coagulate and drop; sulfur compounds volatilize; flavor integration occurs over weeks
- **Pitch temperature** — wort chilled to yeast's lower fermentation range before pitching; pitching warm allows a rapid initial high-ester phase before the beer cools; pitching cold provides a clean start and prevents a warm early phase
- **Thermal mass** — the mass of the mash determines how fast it loses heat; a thick mash in a well-insulated vessel holds temperature better than a thin mash in a thin-walled vessel; thermal mass calculations determine strike water temperature (typically 4–8°C above mash target)
- **Measurement tools** — bimetallic stem thermometers (±1°C; adequate); digital instant-read (±0.5°C; fast); thermocouple probes (±0.1°C; required for precision brewing and process logging); infrared thermometers (surface reading only; not accurate for mash temperature)
- **Relative measurement** — temperature is always meaningful only relative to the specific yeast strain's or enzyme's optimum; absolute temperature is less important than temperature relative to the biological setpoint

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
