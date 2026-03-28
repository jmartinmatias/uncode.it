---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: result
---

# Custard — L4 Cooking Primitive

## Primitive
An egg-set creamy structure; a dish that exists at the boundary between liquid and solid, defined by precise temperature control.

## Role
Custard is precision personified. It is defined by a narrow window: egg proteins set at 70-85°C depending on dilution with cream and sugar. Below that, the custard is liquid soup; above it, scrambled eggs. The technique — gentle heat, constant attention, and knowing when to stop — encodes the most fundamental skill of delicate cooking.

## Properties
- **Egg protein matrix** — egg proteins crosslink on heating; they form the structure
- **Setting window** — yolks begin setting at 70°C; complete set at 85°C; crack or weep above that
- **Dilution effect** — cream and sugar raise the setting temperature and produce a softer set
- **Two forms** — stirred (crème anglaise, pastry cream: fluid); baked/set (crème brûlée, flan: solid)
- **Temperature is the technique** — no other variable matters as much as temperature control

## Behavior
```
Given: eggs (or yolks) + cream/milk + sugar + flavoring
Apply: gentle heat while stirring (stirred) or bake in water bath (set)
Yield: a thickened, smooth, creamy mixture;
       liquid if stirred custard; set solid if baked;
       silky texture; no egg curds visible
```

## Interactions
- **heat** — the setting agent; must be precisely controlled
- **temperature** — the critical variable; constant monitoring required
- **fat** — cream's fat content determines richness and sets temperature
- **water bath (bain-marie)** — insulates baked custard from direct oven heat; prevents overcooking
- **gel** — baked custard is a form of gel; egg protein crosslinking creates the set

## Failure Modes
- **Scrambled eggs** — heat too high; proteins crosslink aggressively; lumpy, grainy result
- **Curdling** — stirred custard overheated; protein masses separate from liquid
- **Not setting** — insufficient egg or too much cream; remains liquid
- **Weeping (syneresis)** — overcooked set custard; proteins contract and squeeze out liquid

## Composes Into
- **crème brûlée** — baked custard with caramelized sugar top
- **crème anglaise** — stirred custard sauce; the base of many desserts
- **ice cream base** — churned stirred custard
- **quiche** — savory custard baked in pastry

## uncode.it Analog
**result** — Custard is the result pattern: it hovers between Ok (set correctly) and Err (scrambled eggs), and the entire technique is about navigating to the Ok state and stopping before crossing into Err. Every moment of cooking is a step toward the successful value or toward unrecoverable failure.
