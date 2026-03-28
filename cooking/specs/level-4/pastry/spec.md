---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: structured data type
---

# Pastry — L4 Cooking Primitive

## Primitive
A flour-fat-liquid baked structure that can be sweet or savory; the pattern of enclosure, layering, and the transformation of raw dough to cooked structure.

## Role
Pastry is the structure pattern. It creates containers (pie shells, tart cases), layers (puff pastry, croissant), and enclosures (en croûte, dumplings). The technique is precise because chemistry determines outcomes: too much gluten development produces toughness; insufficient fat layering produces no flakiness. Pastry is the most science-proximate cooking domain.

## Properties
- **Fat-starch relationship** — fat inhibits gluten; more fat = more tenderness; technique determines whether fat is incorporated (shortcrust) or layered (puff, croissant)
- **Temperature sensitivity** — fat must stay cold during working to prevent gluten development; butter must stay solid for laminated doughs
- **Baking transformation** — water in dough creates steam that puffs layers; starch gelatinizes; proteins set
- **Three types** — shortcrust (rubbed fat), puff (laminated fat), choux (cooked paste)
- **Precision requirement** — ratios and temperature matter more than in other patterns

## Behavior
```
Given: flour + fat + liquid in defined ratios
Apply: combine fat and flour (rubbing or laminating); add liquid; rest; shape; bake
Yield: a baked structure with defined texture (flaky, tender, crispy);
       container or layer structure suitable for fillings
```

## Interactions
- **fat** — the defining variable; type, temperature, and incorporation method determine the pastry type
- **dough** — pastry is a form of dough but with high fat inhibiting gluten development
- **temperature** — cold fat = no gluten development = flaky; warm fat = gluten develops = tough
- **bake** — the final transformation; heat sets structure, steam creates layers or lift
- **rest** — essential gluten relaxation; pastry that hasn't rested shrinks on baking

## Failure Modes
- **Overworked dough** — gluten development makes pastry tough instead of tender
- **Warm fat** — fat absorbs into flour rather than creating layers; no flakiness
- **Not resting** — pastry shrinks during baking; loses shape; bottom crust thickens
- **Wrong fat type** — butter (flavor) vs. lard (flakiness) vs. vegetable shortening (consistent); substitution affects outcome

## Composes Into
- **croissant** — laminated yeasted pastry; the extreme form
- **pie and tart** — shortcrust as container for fillings
- **pâte en croûte** — pastry as enclosure for protein
- **choux** — cooked dough paste; cream puffs, éclairs, gougères

## uncode.it Analog
**structured data type** — Pastry is a structured data type: it has defined fields (flour:fat:liquid ratio, gluten development state, fat temperature) that must all be within valid ranges for the structure to function. Like a typed data structure that enforces invariants, pastry has strict constraints — violate them and the structure fails predictably.
