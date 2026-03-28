---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: state
---

# pH — L0 Brewing Primitive

## Primitive
The acidity level of the brewing environment; must be maintained within range at every stage for enzymes to function, yeast to thrive, and flavor to be clean.

## Role
pH is a background constant that must be right before anything else can work. Mash pH affects enzyme activity: the optimal mash pH is 5.2–5.4 for most styles; outside this range, enzyme efficiency drops and harsh, tannic flavors emerge. Fermentation requires a pH that yeast can tolerate; too high and bacterial competitors thrive; too low and yeast activity stalls. In the finished beer, pH contributes to perceived sourness, bitterness, and overall balance. The brewer adjusts water chemistry, adds acid, or uses acidified malts to hit target mash pH before a single enzymatic reaction begins.

## Properties
- **Mash pH optimum** — 5.2–5.4; slightly acidic; enables both amylase enzymes at highest efficiency; outside this range, enzyme efficiency drops 10–30% and harsh tannin extraction increases
- **Wort pH** — typically 5.0–5.2 after boil; lower than mash pH due to protein precipitation and hop polyphenol acids; dark malt worts often reach 4.8–5.0 naturally
- **Fermentation pH** — drops further as yeast produces organic acids (succinic, malic, acetic, lactic); finished beer typically pH 3.8–4.5; sour beers 3.0–3.5
- **Acid sources** — acidulated malt (Sauermalz; Lactobacillus-acidified; adds approximately 0.1 pH unit per 1% of grist); lactic acid (clean; flavor-neutral at normal doses; concentrated at 80–88%); phosphoric acid (flavorless; common in commercial brewing; less flavor impact than lactic at high doses); water mineral chemistry (calcium reduces mash pH; bicarbonate raises it)
- **Buffering capacity** — the wort's resistance to pH change; high-protein malts and dark malts buffer strongly; the buffering capacity of the grain bill must be known to predict how much acid is required; high-bicarbonate water has high alkalinity that must be overcome before pH moves
- **Temperature dependence** — pH reads lower at high temperature; mash at 65°C reads approximately 0.35 units lower than the same sample at 20°C; always calibrate and measure at a consistent reference temperature; pH strips are not temperature-compensated and less reliable
- **Measurement** — digital pH meter (most accurate; requires calibration at two points with fresh buffer solution before each use); strips (indicative only; ±0.3 pH unit error; acceptable for initial estimates)
- **Sour beer pH targets** — kettle souring targets 3.3–3.5 before boil; mixed-fermentation sours typically finish 3.2–3.6; pH is the primary completion criterion for souring operations

## Behavior
```
Given: brewing water with defined alkalinity; malt with defined buffering capacity
Apply: mineral additions, acid additions, or acidulated malt to achieve target mash pH
Yield: mash environment at 5.2–5.4 where amylase enzymes operate at peak efficiency;
       clean extraction with minimal tannin and harsh character
```

## Interactions
- **water** — bicarbonate in water is the primary pH challenge; must be countered with calcium or acid
- **malt** — malt provides buffering through its protein and phosphate content; dark malts lower pH
- **temperature** — pH readings are temperature-dependent; measurements should be corrected to room temperature
- **yeast** — fermentation pH drop is normal and expected; yeast creates its own optimal acid environment

## Failure Modes
- **High mash pH (>5.6)** — harsh, tannic extraction; reduced enzyme efficiency; alkaline finish in beer
- **Low mash pH (<5.0)** — over-acidic; sour, harsh wort; possible yeast inhibition at extreme values
- **Unmeasured pH** — the most common source of batch-to-batch inconsistency for brewers who "don't bother checking"
- **Acidifying too late** — pH adjustment works best before mashing; corrections mid-mash are less effective

## Composes Into
- **mash** — pH is a prerequisite condition for effective mashing
- **water-treatment-system** — the system responsible for achieving target pH through mineral and acid additions
- **water-adjustment** — the technique of modifying water to hit target pH for a given recipe

## uncode.it Analog
**state** — pH is `state`: it is a mutable value with a current reading, a target, and a set of operations (acidify, buffer, measure) that act on it. Like `state` that holds a value which can be read and written, pH is read at each process checkpoint and written (adjusted) when it deviates from target. It is not constant — it changes as grain buffers react with water, as lactic acid is added, as fermentation produces organic acids.
