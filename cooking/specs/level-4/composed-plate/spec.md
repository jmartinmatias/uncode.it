---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: compose
---

# Composed-Plate — L4 Cooking Primitive

## Primitive
A deliberate multi-component arrangement on a plate; the fine-dining pattern where plating is the primary organizational principle and visual communication is a design goal.

## Role
The composed plate is cooking as design. Each element is placed with intent: the protein as focal point, the sauce as color and flavor bridge, the vegetable as textural contrast, the garnish as flavor signal. The arrangement communicates the cook's vision. The guest encounters the dish first with their eyes, then their nose, then their palate. Composition designs all three.

## Properties
- **Intentional arrangement** — nothing is placed accidentally; every element has a designated position
- **Visual hierarchy** — primary element (protein or main component) dominates; supporting elements arranged around it
- **Sauce placement** — under, over, alongside, or in a separate pool; each conveys different information
- **Negative space** — unused plate area is not waste; it is visual breathing room
- **Component count** — typically 3-5 distinct elements; more than that risks incoherence; fewer risks simplicity

## Behavior
```
Given: finished components at the correct temperature and seasoning
Apply: place primary element; position sauce; place secondary elements; add garnish
Yield: a plate that communicates the dish's flavor logic visually;
       each component in a deliberate relationship with the others
```

## Interactions
- **plate (operation)** — the operation that implements this pattern
- **sauce** — applied to plate before or after protein; the visual and flavor connector
- **service-timing** — composed plates require all components to be ready simultaneously
- **season** — final seasoning immediately before composition
- **garnish** — the compositional punctuation; provides color, freshness, flavor signal

## Failure Modes
- **Overcrowded plate** — too many components; no visual clarity; flavors fight
- **Poor sauce placement** — sauce under protein obscures; over makes everything soggy
- **Cold components** — insufficient speed in assembly; food arrives cold
- **Missing narrative** — components don't relate to each other visually or flavorfully

## Composes Into
- **tasting menu** — sequence of composed plates; each a chapter in a meal narrative
- **fine dining service** — composed plates as the primary presentation format
- **seasonal showcase** — composed plate designed to highlight a specific ingredient

## uncode.it Analog
**compose** — The composed plate is compose as terminal operation: it assembles the final output by chaining all prior cooking operations into a unified visual and edible result. The dish's entire history — ingredient selection, techniques, timing — is composed into the final arrangement that the guest receives.
