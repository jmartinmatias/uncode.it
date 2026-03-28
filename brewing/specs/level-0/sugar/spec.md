---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: resource
---

# Sugar — L0 Brewing Primitive

## Primitive
Fermentable carbohydrates that serve as yeast's primary fuel; determine alcohol content, body, and the balance between dryness and residual sweetness.

## Role
Sugar is what yeast consumes to produce beer. In most brewing, sugar comes from malt starch converted to maltose, glucose, and other fermentable sugars during the mash. But sugar can also be added directly — simple sugars like corn sugar or Belgian candi sugar thin the body while boosting alcohol; unfermentable lactose adds sweetness without alcohol; honey adds both fermentables and flavor. The ratio of fermentable to unfermentable sugars determines how dry or sweet the finished beer will be. Starting gravity measures total dissolved sugar; terminal gravity reveals how much remains after fermentation.

## Properties
- **Fermentability** — percentage of a sugar that yeast can consume; maltose (highly fermentable); dextrins (unfermentable by brewer's yeast; contribute body); lactose (unfermentable by Saccharomyces; fermentable by some wild yeasts and Kluyveromyces)
- **Sugar fermentation sequence** — yeast preferentially metabolizes sugars in order: glucose first (fastest uptake), then fructose, then sucrose (hydrolyzed to glucose+fructose by invertase), then maltose (requires maltose permease), then maltotriose (slowest; some strains cannot fully metabolize it); the sequence matters for ester production timing
- **Simple vs. complex** — monosaccharides (glucose, fructose) ferment without enzyme assistance; disaccharides (maltose, sucrose) require transport proteins or extracellular enzymes; polysaccharides (dextrins, starch) are largely unfermentable by brewer's yeast
- **Osmotic stress** — high sugar concentrations above 1.080–1.090 OG create osmotic pressure that inhibits yeast; the cell must work against a concentration gradient; exacerbated by under-pitching and inadequate yeast nutrition; produces fusel alcohols and stalled fermentation
- **Adjunct sugars** — corn sugar/dextrose (clean; rapid; 100% fermentable; commonly used for priming); cane sugar/sucrose (clean after invertase hydrolysis; slightly more character than dextrose at high rates); Belgian candi sugar (dark varieties add caramel and dried fruit flavor; the defining adjunct in Belgian strong ales); honey (40–45% fermentable by weight; contributes varietal aroma; ferments fully to a very dry result)
- **Unfermentable sugars** — dextrins from high-temperature mash contribute body and mouthfeel without increasing alcohol; lactose adds sweetness (used in milk stouts and sweet IPAs); oat beta-glucans contribute viscous mouthfeel in high-oat grain bills
- **Caramelization** — non-enzymatic sugar transformation at >160°C; produces caramel, toffee, and slightly bitter notes; distinct from Maillard reaction (which requires amino acids); occurs in crystal malt production and in high-temperature kettle additions (candi syrup production)
- **Gravity contribution** — specific gravity of wort reflects total dissolved sugar concentration; the relationship is linear; 1 PPG (point per pound per gallon) of extract raises SG by 0.001 per pound per gallon

## Behavior
```
Given: defined quantity of fermentable and unfermentable sugars in wort
Apply: yeast fermentation
Yield: alcohol proportional to fermentable sugar consumed; residual body
       from unfermentable fraction; measured by terminal gravity
```

## Interactions
- **yeast** — yeast consumes fermentable sugars; different strains have different fermentation profiles
- **malt** — primary source of brewing sugars through enzymatic starch conversion
- **gravity** — the measurement that quantifies total sugar content in wort
- **attenuation** — the measure of how much sugar was consumed
- **adjunct** — supplemental sugar sources beyond malted grain

## Failure Modes
- **Stuck fermentation** — fermentable sugars remain; beer too sweet and low alcohol
- **Over-attenuation** — too dry; expected body absent; thin, watery finish
- **Simple sugar lightening** — excessive corn sugar addition produces thin, harsh character in high-adjunct lagers
- **Nutrient deficiency with pure sugar fermentations** — yeast stalls without nitrogen and micronutrients present in malt wort

## Composes Into
- **gravity** — the measurement of sugar concentration
- **attenuation** — the degree of sugar consumption
- **ferment** — the biological process that transforms sugar into alcohol

## uncode.it Analog
**resource** — Sugar is the `resource` primitive: finite and consumable. Like a `resource` that is allocated and depleted through use, fermentable sugar is consumed by yeast over the course of fermentation. The starting quantity determines the upper bound of what fermentation can produce; what remains after is exactly what yeast left unconsumed.
