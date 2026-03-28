---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: structured data type
---

# Dough — L2 Cooking Primitive

## Primitive
A hydrated protein-starch matrix that is elastic, plastic, and shapeable; the foundational structure of bread, pasta, pastry, and all baked forms.

## Role
Dough is the most versatile structure in cooking. It has memory (springs back), extensibility (can be stretched), and plasticity (holds new shapes). These properties emerge from gluten — the protein network formed when glutenin and gliadin are hydrated and worked. Without dough, the entire domain of baked and pasta dishes would not exist.

## Properties
- **Elasticity** — springs back when stretched; tension that holds shape during shaping
- **Extensibility** — can be stretched without tearing; required for sheeting and laminating
- **Plasticity** — holds a new shape after being deformed; required for molding and shaping
- **Hydration percentage** — defines character from stiff pasta (45%) to very wet bread (85%+)
- **Gluten development state** — under-developed (crumbly), developed (elastic), over-developed (tough)

## Behavior
```
Given: flour (protein + starch) and water in a defined ratio
Apply: hydration + mixing/kneading to develop the protein matrix
Yield: a cohesive, shapeable matrix that holds its form;
       elastic enough to trap fermentation gases; extensible enough to be rolled
```

## Interactions
- **hydrate** — water addition is the initiating operation that creates dough from flour
- **ferment** — yeast fermentation produces CO2 that leavens dough; dough must trap these gases
- **fat** — fat in dough (pastry, brioche) inhibits gluten development; creates tenderness
- **salt** — strengthens gluten; controls fermentation rate; essential for flavor
- **rest** — after mixing, resting allows full hydration and gluten relaxation

## Failure Modes
- **Under-developed gluten** — dough tears; cannot stretch; bread won't hold gas
- **Over-developed gluten** — dough is tough and elastic; resistant to shaping; bread has dense crumb
- **Wrong hydration** — too dry for intended application; too wet to shape
- **Insufficient rest** — gluten springs back aggressively during shaping; final shape distorted

## Composes Into
- **bread** — leavened fermented dough baked to structure
- **pasta** — unleavened stiff dough, sheeted and cut
- **pastry** — fat-enriched dough; flaky or tender depending on fat incorporation
- **croissant** — laminated yeasted dough; the pinnacle of dough complexity

## uncode.it Analog
**structured data type** — Dough is a structured data type: a complex composite with defined fields (hydration, gluten development, fermentation state) that must all be in valid ranges for the structure to function. Like a typed data structure that enforces constraints, dough has invariants — if hydration or gluten development is out of range, the structure fails.
