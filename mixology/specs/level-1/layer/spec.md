---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: compose
---

# Layer — L1 Mixology Primitive

## Primitive
Float one liquid on top of another by carefully pouring over a spoon; the density-based composition operation.

## Role
Layering exploits the fact that liquids of different densities do not immediately mix when carefully combined. By pouring a lighter liquid over the back of a spoon held at the liquid surface, you can create visually distinct bands of different spirits, liqueurs, or modifiers. The pousse-café is the extreme expression; the cream float on an Irish Coffee is the most practical. Layering also serves a flavor function — the first sip is rich cream, then the coffee-spirit beneath, creating a sequential flavor experience.

## Properties
- **Density hierarchy** — heavier liquids (higher sugar, higher density) sink; lighter liquids (lower sugar, higher alcohol) float
- **Density reference** — syrup > cream > coffee liqueur > spirits > citrus juice > cream/milk > sparkling wine
- **Pour technique** — bar spoon inverted against inner glass wall at liquid surface; slow, controlled pour
- **Stability** — layers are physically metastable; temperature changes, agitation, or time cause mixing
- **Visual purpose** — layers create visual appeal that sets guest expectations before first sip

## Behavior
```
Given: two or more liquids with measurable density difference
Apply: pour lighter liquid over back of bar spoon held at liquid surface; pour slowly
Yield: visually distinct layer floating above denser liquid; stable until disturbed;
       sequential flavor profile on first sip through the layers
```

## Interactions
- **fat** — cream floats reliably above most spirits and liqueurs due to lower density
- **sugar** — high-sugar syrups and liqueurs sink; determines layering order
- **temperature** — warm liquids mix faster; cold service helps maintain layer stability
- **serve immediately** — layers are temporary; serve before thermal and diffusion mixing occurs

## Failure Modes
- **Pouring too fast** — turbulence breaks the layer on contact; liquids mix immediately
- **Wrong density order** — trying to float a heavy liqueur over a lighter spirit; gravity wins
- **Not using the spoon** — direct pour always breaks the layer
- **Serving too slowly** — diffusion and convection gradually mix layers; what looked layered becomes murky

## Composes Into
- **tropical-family** — floating dark rum on top of a tiki cocktail; the classic technique
- **Irish Coffee** — cream float over hot coffee cocktail
- **pousse-café** — extreme multi-layer spectacle using precise density hierarchy

## uncode.it Analog
**compose** — Layer is the compose operation: it takes two or more distinct functions (liquids) and combines them sequentially while preserving their distinct identities. Just as compose(f, g) produces a pipeline where f and g remain conceptually separate even when applied together, layering produces a drink where the components are combined but remain spatially distinct — their individual characters experienced in sequence rather than merged into a homogeneous blend.
