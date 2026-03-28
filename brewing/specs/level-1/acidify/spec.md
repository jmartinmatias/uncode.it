---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: adjust
---

# Acidify — L1 Brewing Primitive

## Primitive
The deliberate addition of acid or acidulated material to brewing liquor, mash, or wort to lower pH toward a target value; the operation that makes the `ph` atom controllable rather than merely observable.

## Role
pH does not adjust itself. The `ph` atom defines what pH is and why it matters; `acidify` is the operation that changes it. Without acidify, the brewer can measure pH and accept whatever the source water and malt bill produce — which is often wrong. With acidify, pH becomes a controlled variable.

The primary acidification targets in brewing:
- **Mash pH**: 5.2–5.4 is optimal for amylase enzyme activity, protein rest, and wort fermentability. Source water alkalinity and malt acidity rarely combine to produce this naturally.
- **Sparge water**: typically acidified to 5.5–6.0 to prevent tannin extraction from grain husks as the mash pH rises during sparging.
- **Beer pH**: in sour beer production, lactic or acetic acid bacteria lower wort or beer pH as part of the intended process.
- **Brewing liquor (water adjustment)**: reducing bicarbonate alkalinity before mash-in, especially for pale beers where malt acidity is insufficient to counter the alkalinity.

Acids used: lactic acid (clean, neutral flavor impact at typical doses), phosphoric acid (flavorless, common in commercial brewing), acidulated malt (malt kilned with Lactobacillus, adds a small amount of acid per percentage of grist), citric acid (less common, some flavor contribution).

## Properties
- **Acid type** — lactic, phosphoric, acidulated malt, citric; each has a different flavor profile at high doses; lactic and phosphoric are preferred for clean flavor
- **Dose sensitivity** — small additions have large pH effects; a 1 mL overshoot of lactic acid in 5 gallons can drop pH 0.2–0.3 units; measure and add in small increments
- **Temperature dependence** — pH reads differently at different temperatures; calibrate meter and measure at a consistent temperature (room temp or mash temp, not both)
- **Buffer capacity** — high-alkalinity water requires more acid to move pH; the buffering capacity of the water and grain must be understood to predict dose

## Behavior
```
Given: mash, sparge water, or brewing liquor with known current pH
       + target pH + chosen acid at known concentration
Apply: calculate predicted addition → add in increments → measure after each addition
       → stop when target pH ± 0.1 is achieved
Yield: pH at target value, enabling enzyme activity / tannin suppression / flavor stability
       appropriate to the brewing operation being supported
```

## Interactions
- **ph** — acidify is the operation that acts on the `ph` atom; ph defines the target and current state; acidify moves between them
- **mineral** — mineral additions (especially calcium) also affect pH; acidify and mineral adjustments interact and should be calculated together
- **mash** — mash pH must be correct before conversion begins; acidify before or immediately at mash-in
- **sparge** — sparge water is acidified separately from mash water; different target pH, different volume
- **yeast** — fermentation naturally acidifies beer further; the brewer's acidification establishes the starting condition that yeast then acts within

## Failure Modes
- **Overshooting** — adding too much acid at once; pH drops below 5.0; enzyme activity is impaired; beer tastes sharp and thin
- **Not measuring after addition** — adding calculated dose without verifying; calculation assumes source water chemistry that may not match actual water
- **Measuring at wrong temperature** — pH of mash at 152°F reads ~0.35 units lower than at room temperature; comparing across temperatures produces false readings
- **Acidifying sparge water to mash pH** — sparge water needs less acidification than mash (target 5.5 not 5.2); using the wrong target extracts tannins from husks
- **Ignoring buffering** — high-bicarbonate water resists acidification; under-dosing because the calculation didn't account for buffer capacity

## Composes Into
- **mash** — acidify is the pH-control sub-operation within mash setup
- **water-chemistry** — acidify combines with mineral additions to achieve the full target water profile
- **sour-production** — biological acidification (Lactobacillus, Pediococcus) is a higher-level application of the acidify principle

## uncode.it Analog
**adjust** — Acidify is `adjust`: it takes the current state, a target, and a delta, and moves the system toward the target incrementally. Like `adjust(current, target, step)` which closes the gap between observed and desired, acidify closes the gap between current pH and target pH through measured incremental addition. The key property of both is feedback: you measure, add, measure again — you do not add the full calculated dose and assume.
