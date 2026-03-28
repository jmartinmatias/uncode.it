---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: compose
---

# Brett-Aging — L4 Brewing Pattern

## Primitive
The deliberate introduction of Brettanomyces after primary Saccharomyces fermentation is complete, followed by extended aging that allows Brett to develop its characteristic flavor compounds — leather, barnyard, tropical fruit, spice — as a secondary transformation layer on an otherwise finished beer.

## Role
Brett-aging is not mixed-fermentation. `Mixed-fermentation` co-pitches multiple organisms from the start, allowing them to compete and interact throughout the full fermentation arc. Brett-aging sequences them: Saccharomyces runs first, reaches terminal gravity, produces the beer's alcohol and primary flavor foundation — then Brett is introduced into a completed beer and given time to work at its own pace.

The sequencing produces a fundamentally different result. Co-fermented mixed beers develop Brett character interwoven with the primary fermentation; the organisms interact from the beginning. Brett-aged beers have a clean Saccharomyces foundation beneath a Brett character that sits on top of it — learnable and recognizable as a layer. American wild ales, many Farmhouse ales, and certain aged Stouts use this pattern to add complexity to an otherwise clean or relatively clean base.

Brett's flavor development in an aged beer depends on:
- **Substrate availability** — Brett can metabolize residual dextrins that Saccharomyces left behind, attenuating further; calculate expected additional attenuation (typically 2–8 additional gravity points)
- **Oxygen micro-management** — minimal oxygen promotes fruity, tropical Brett character; more oxygen promotes leather and barnyard; barrel aging introduces micro-oxygen naturally
- **Temperature** — Brett activity slows below 60°F; aging at 65–72°F produces faster, more expressive Brett development
- **Time** — Brett character develops and changes over months; the flavor profile at 3 months differs from 6 months and 12 months; tasting at intervals is required

## Properties
- **Brett strains** — B. bruxellensis (barnyard, leather), B. anomalus (fruity, estery), B. claussenii (mild, fruity, low barnyard), B. lambicus (complex, classic lambic character); strain selection determines flavor direction
- **Pitch rate** — Brett is pitched at lower rates than Saccharomyces (0.1–0.3 M cells/mL); over-pitching produces fast, coarse Brett character rather than slow, nuanced development
- **Additional attenuation** — plan for Brett to drop FG an additional 3–8 points below Saccharomyces terminal; bottle conditioning with Brett requires waiting for full attenuation or using non-fermentable priming sugar
- **Contamination risk** — Brett is persistent; barrels, plastics, and wooden equipment once exposed are permanently Brett-positive; use dedicated equipment or glass/stainless only

## Behavior
```
Given: base beer at Saccharomyces terminal gravity, clean flavor profile established
Apply: pitch Brett at low rate (0.1-0.3 M cells/mL) → seal with airlock
       → age at 65-72°F → taste at 4, 8, 12, 16 weeks
       → track gravity to confirm additional attenuation has ceased before packaging
       → package when flavor is at desired development AND gravity stable for 2+ weeks
Yield: finished beer with clean Saccharomyces foundation +
       Brett character layer developed to target expression
```

## Interactions
- **fermentation-profile** — Brett-aging is a second fermentation-profile appended to the primary; it has its own temperature, duration, and completion criteria
- **yeast-harvesting** — Brett cultures can be harvested and maintained like Saccharomyces, though dedicated equipment is required; Brett does not go dormant when refrigerated as reliably as Saccharomyces
- **carbonation-profile** — Brett continues attenuating in sealed bottles; natural conditioning with Brett requires full pre-packaging attenuation or non-fermentable sugar; bottle bombs result from residual fermentables
- **wood-aging** — brett-aging and wood-aging compose naturally; a barrel provides micro-oxygen that promotes Brett character development and contributes oak flavor simultaneously
- **measure** — gravity must be stable (same reading across 2+ weeks) before packaging; Brett attenuation stalls intermittently and can restart

## Failure Modes
- **Bottling before full attenuation** — Brett continues fermenting in sealed bottles; residual fermentables produce CO2; bottles overcarbonate; glass failure risk
- **Over-pitching Brett** — fast, coarse, aggressive Brett character rather than slow, nuanced development; the beauty of Brett-aging is in the gradual accumulation of complexity
- **Equipment contamination** — plastic fermentors, hoses, and wooden equipment exposed to Brett carry the organism permanently; future clean beers fermented in contaminated equipment pick up Brett character uninvited
- **Under-aging** — packaging at 6 weeks when the beer is still raw and sharp; Brett character takes 3–6 months minimum to achieve the integration that distinguishes the style
- **No tasting protocol** — aging without tasting at intervals; unable to know when the Brett character is at peak expression vs. overripe

## Composes Into
- **american-wild-ale** — the American craft interpretation: clean base + Brett-aged complexity; the pattern defines the category
- **saison-brett** — a Saison fermented clean with a characterful saison yeast, then Brett-aged; the two expressive organisms complement rather than obscure each other
- **aged-stout** — Brett adds leather and dried fruit complexity to a high-gravity Stout base; the richness of the Stout supports extended Brett development

## uncode.it Analog
**compose** — Brett-aging is `compose`: it applies two transformation functions sequentially to the same substrate, where the output of the first (Saccharomyces fermentation) is the input to the second (Brett aging), producing a result neither could achieve alone. Like `compose(brett_age, saccharomyces_ferment)(wort)`, the pattern sequences two biological transformations so that the second operates on the fully developed output of the first — not the raw starting material.
