---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: constant
---

# Spec System — L6 Mixology System

## Primitive
Documented recipes with precise measurements; ensures consistency across bartenders and shifts; the single source of truth.

## Role
The spec system is the bar's knowledge management system. Every cocktail on the menu has a spec: the exact ingredients, exact measurements, exact technique, exact glassware, exact garnish. A new bartender can produce a cocktail indistinguishable from the bar's best bartender's version by following the spec. A guest who orders the same drink twice gets the same drink. The spec system is what separates a bar program from individual bartenders' improvisations — it makes the bar's knowledge institutional rather than personal.

## Properties
- **Complete specification** — every cocktail has: ingredient list, measurements, technique, glassware, ice format, garnish
- **Version control** — specs change as menus evolve; date and version tracking prevents confusion
- **Accessibility** — specs posted or accessible at the bar; not in the head of the head bartender only
- **Taste verification** — new specs are taste-tested and approved before going live on the menu
- **Training tool** — new bartenders learn by following specs before improvising

## Behavior
```
Given: a cocktail menu requiring consistent execution across all bartenders
Apply: document every recipe with complete specifications; train staff on specs;
       taste-verify regularly; update as recipes evolve
Yield: consistent cocktails across all bartenders and all shifts; reproducible quality;
       institutional knowledge that survives staff turnover
```

## Interactions
- **ratio** — specs encode ratios; the ratio is what makes the spec reproducible
- **measure** — specs are only as reliable as the measuring discipline that follows them
- **batch-program** — batch specs are the high-volume application of the spec system
- **mise-en-place** — mise en place preparation is guided by what the spec system requires

## Failure Modes
- **Outdated specs** — spec says one thing; menu says another; inconsistency in service
- **Inaccessible specs** — only the head bartender knows the recipes; not a system, just a person
- **Vague specs** — "a splash of this," "season to taste"; not a spec, just notes
- **Not taste-verifying** — publishing a spec without tasting it at scale; theoretical cocktails

## Composes Into
- **batch-program** — the batch spec is the spec system applied to volume preparation
- **menu-design** — the spec system is the operational backbone of the menu
- **training** — specs as the training document for new bar staff

## uncode.it Analog
**constant** — The spec system is the constant system: it defines invariant values (recipe specifications) that all operations reference. Just as a constant can be referenced by any function in a codebase without being recomputed or varied, the spec system defines the canonical cocktail values that any bartender can reference to produce the correct result. Specs are constants; bartenders are the functions that apply them.
