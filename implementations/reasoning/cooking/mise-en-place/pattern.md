---
reviewed: 2026-03-28
---

# Mise-en-Place — Reasoning Pattern

## Pattern
Mise en place is `split` — decompose the full recipe into independent prep tasks that can be done simultaneously or in advance. The French principle "everything in its place before you begin" is applied splitting applied to cooking.

## Structure
```
Given: recipe + available prep time + number of hands
Apply: split(recipe, into=independent_prep_tasks); identify tasks with no dependencies; parallelize
Yield: organized set of prepped components ready for assembly
      OR the blocking dependency that must be resolved first
```

## When to Use
- Before starting any recipe that has multiple components
- When cooking with multiple people to parallelize work
- When prepping dishes in advance of a dinner party
- When a recipe has components that can be made the day before

## How It Works
1. Read the full recipe and list every prep action (chop, measure, marinate, toast, reduce)
2. Build a dependency graph: which tasks depend on the output of other tasks?
3. Identify independent tasks — those with no dependencies on other unfinished tasks
4. Assign independent tasks to parallel streams (time or people)
5. Identify tasks that can be done in advance and note their shelf life
6. Execute parallelized prep; only start cooking once all components are ready

## Example
Pasta carbonara: independent prep tasks are (1) grate pecorino, (2) separate egg yolks, (3) slice guanciale, (4) boil salted water. Tasks 1-3 have no dependencies on each other — all can run in parallel. Task 4 takes longest — start it first. Only after all are complete does the actual cooking (render guanciale, cook pasta, combine) begin. The mise en place took 15 minutes; the actual cooking took 8 minutes.

## Failure Modes
- Splitting tasks that aren't truly independent (chopping onions while the pan caramelizes them — same pan, same cook)
- Prep that degrades when done too early (sliced avocado oxidizes, dressed salad wilts)
- Not identifying what can be done the day before (braises improve overnight; fresh herbs deteriorate)
- Over-decomposing simple recipes where linear execution is faster than setting up parallel tracks

## Composes With
- **split** — mise-en-place is the cooking-domain instantiation of split
- **join** — the split prep components join back together in the recipe pipeline
- **pipe** — assembled components flow into the sequential recipe pipeline

## Antidote
**recipe** — if decomposition creates more overhead than the recipe is worth, just follow the recipe linearly without pre-splitting.
