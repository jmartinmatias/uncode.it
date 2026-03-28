---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: map
---

# Scaling-System — L6 Cooking Primitive

## Primitive
Feeding 4 → 40 → 400 while maintaining ratios and technique fidelity; the system for applying cooking knowledge at any volume.

## Role
Scaling is not simply multiplying. Most linear ingredients scale linearly; leavening, salt, and spices do not. Cooking time for large volumes changes. Pans must be sized appropriately — a recipe scaled 10x cannot be cooked in the original pan. The scaling system addresses the non-linearities that make naive multiplication fail.

## Properties
- **Linear ingredients** — proteins, vegetables, grains: scale linearly by mass
- **Non-linear ingredients** — salt, sugar, leavening, spice: scale at reduced rate; generally 60-75% of linear
- **Cooking time non-linearity** — doubled batch does not take twice as long; but batch size per pan is limited
- **Equipment constraints** — available vessels limit batch size; multiple batches vs. one large batch
- **Service logistics** — 400 portions require different delivery logistics than 4

## Behavior
```
Given: a recipe developed for N portions; a target of M portions
Apply: multiply linear ingredients by M/N; apply non-linear adjustment for salt/spice/leavening;
       recalculate cooking times; verify equipment can handle volume
Yield: quantities for M portions that maintain the flavor and texture of the original N-portion recipe
```

## Interactions
- **ratio** — ratios are preserved through scaling; scaling adjusts quantities but not ratios
- **measure** — accurate measurement becomes more critical at large scale; small errors compound
- **mise-en-place-system** — mise en place at scale requires more space, time, and organization
- **service-timing** — timing becomes more complex at scale; multiple batches need coordination
- **pantry-system** — pantry must contain sufficient ingredients for scaled recipe

## Failure Modes
- **Linear salt scaling** — over-salted large batch; all non-linear ingredients over-scaled
- **One large batch** — attempting to cook 10x recipe in equipment designed for 1x
- **Ignoring cooking time changes** — larger volumes retain heat longer; cooking time not adjusted
- **Insufficient mise en place time** — scaled prep takes proportionally more time; not accounted for

## Composes Into
- **catering and event cooking** — the primary professional scaling context
- **batch cooking** — household scaling for meal prep
- **restaurant recipe development** — scaling from development portions to service portions

## uncode.it Analog
**map** — Scaling is the map primitive: it applies the scaling transformation to each ingredient in the recipe, handling the linear and non-linear cases appropriately. Like map that transforms each element while preserving the structure, scaling transforms each quantity while preserving the dish's ratios and flavor identity.
