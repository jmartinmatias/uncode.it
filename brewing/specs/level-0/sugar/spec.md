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
- **Fermentability** — percentage of a sugar that yeast can consume; maltose (highly fermentable), dextrins (unfermentable), lactose (unfermentable by Saccharomyces)
- **Simple vs. complex** — glucose ferments fastest; maltose requires a specific permease transport system; larger dextrins are largely unfermentable
- **Adjunct sugars** — corn sugar, cane sugar, honey, maple syrup; each adds fermentables with specific flavor characteristics
- **Unfermentable sugars** — dextrins from high-temperature mash, lactose, oat beta-glucan; contribute body and mouthfeel
- **Gravity contribution** — specific gravity of wort reflects total dissolved sugar concentration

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
