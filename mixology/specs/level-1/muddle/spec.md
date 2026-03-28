---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Muddle — L1 Mixology Primitive

## Primitive
Crush ingredients (fruit, herbs) to release flavor compounds; the physical extraction operation.

## Role
Muddling is controlled destruction. It applies enough physical pressure to rupture cell walls in fruit or herbs to release their juice, oils, and aromatic compounds — without grinding the ingredient into pulp or extracting bitter compounds from seeds and stems. The difference between a Mojito with fresh mint muddled correctly and one muddled too aggressively is the difference between a bright, aromatic drink and a bitter, grassy one.

## Properties
- **Force calibration** — gentle for herbs (press and twist; rupture cells without grinding); firmer for citrus wedges (extract juice)
- **Surface** — flat muddler for herbs; teeth muddler for fruit; wrong tool produces wrong extraction
- **Target compounds** — aromatic oils from mint; juice from lime wedges; flavor from sugar-herb maceration
- **Avoid** — seeds (bitter), stems (bitter-grassy), over-pulped fruit (cloudy and pulpy texture)
- **Timing** — muddle immediately before use; extracted compounds begin oxidizing and degrading quickly

## Behavior
```
Given: fresh herbs or fruit in the bottom of a shaker or glass
Apply: muddler with controlled pressure; press and twist for herbs; firm press for fruit
Yield: cell walls ruptured; juice and aromatic oils released into the vessel;
       flavor compounds available for combination with other ingredients
```

## Interactions
- **aromatic** — muddling releases aromatic oils from herbs; the primary mint aromatic extraction
- **acid** — muddled lime wedges release juice; muddle in the glass or shaker before adding other acid
- **sugar** — muddling herbs with sugar creates oleo-saccharum-style extraction; oils bind to sugar
- **shake/stir** — muddled ingredients are typically then combined and shaken with other ingredients

## Failure Modes
- **Over-muddling mint** — extracts chlorophyll and bitter compounds from stems; the Mojito becomes grassy-bitter
- **Under-muddling fruit** — insufficient juice extraction; cocktail is under-juiced
- **Muddling in the wrong vessel** — muddling in a serving glass with no yield protection; seeds and debris in the final drink
- **Using a flat muddler on citrus** — insufficient force to extract juice; use a teeth muddler or press for fruit

## Composes Into
- **Mojito** — mint muddled with sugar and lime; the canonical muddle application
- **Old Fashioned** — sugar cube and bitters muddled as the traditional technique
- **oleo-saccharum** — controlled muddling of citrus peel with sugar

## uncode.it Analog
**apply** — Muddle is the apply primitive as physical transformation: it applies mechanical force (the transformation function) to the ingredient (the argument), rupturing cell structure to produce a new state (released juice and oils). The force is the function; the ingredient is the input; the extracted compounds are the output. Without application of force, nothing is released; the mint remains whole and the flavor compounds stay locked inside.
