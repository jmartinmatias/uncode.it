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
- **Acid type** — lactic acid (clean, neutral flavor at typical doses ≤1 mL/5 gallon; sour note detectable above 3–4 mL); phosphoric acid (flavorless; common in commercial brewing; 85% concentration; dangerous to handle); acidulated malt (Sauermalz; approximately 1–2% lactic acid by weight; adds approximately 0.1 pH unit per 1% of grist; easiest for beginners); citric acid (some citrus flavor contribution; used in wine and cider more than beer)
- **Dose sensitivity** — small additions produce large pH effects; in a 5-gallon batch, 1 mL of 88% lactic acid drops pH approximately 0.1–0.2 units depending on water alkalinity; always add in 0.5–1 mL increments, measure, then continue; adding the full calculated dose at once is the most common dosing error
- **Application point** — mash pH adjustment is most effective at mash-in before conversion begins; mid-mash corrections are less effective because buffering is already engaged; sparge water is acidified separately (target pH 5.5–5.8, not mash target); kettle acidification is used in sour beer production after lactic fermentation
- **Temperature dependence** — pH reads approximately 0.35 units lower at mash temperature (65°C) than at room temperature (20°C); always measure and calibrate at the same temperature; most brewers measure at room temperature after a small cooled sample is drawn
- **Buffer capacity** — the wort's resistance to pH change; high-alkalinity water (high bicarbonate) requires more acid to reach target pH because bicarbonate neutralizes acid; calculate residual alkalinity from water report before estimating acid dose; under-buffered water (soft/RO water) moves pH rapidly with small additions
- **Campden tablet (potassium metabisulfite)** — used to neutralize chlorine and chloramine in tap water before brewing; not an acidifier, but often confused with pH management; 1 tablet per 10 gallons eliminates both chlorine and chloramine; required even when all other acidification is correct, since chloramine survives carbon filtration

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
