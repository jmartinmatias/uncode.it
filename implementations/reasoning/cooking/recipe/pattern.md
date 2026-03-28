---
reviewed: 2026-03-28
---

# Recipe — Reasoning Pattern

## Pattern
A recipe is a `pipe` — sequential steps where the output of each step becomes input to the next. Cooking a dish is reasoning through a transformation pipeline from ingredients to plate.

## Structure
```
Given: dish goal + available ingredients + constraints
Apply: pipe(mise-en-place → prep → cook → finish → plate); each step transforms the previous output
Yield: completed dish — or the step where the pipeline failed with reason
```

## When to Use
- When executing any multi-step cooking process where order matters
- When debugging a dish that went wrong (trace which step in the pipeline failed)
- When teaching a cooking process to make it repeatable
- When estimating how long a dish will take (sum the pipeline steps)

## How It Works
1. Define the dish goal (what you're trying to produce)
2. List the pipeline steps in order: mise-en-place, prep, cook, finish, plate
3. Execute each step, passing its output to the next
4. At each step, verify the intermediate result before continuing
5. If any step produces an unrecoverable result, stop — the pipeline is broken

## Example
Roast chicken: Start with a whole chicken and vegetables. Step 1 (mise-en-place): gather and prep all components. Step 2 (prep): truss the chicken, season, prepare vegetables. Step 3 (cook): roast at 425°F until internal temp hits 165°F. Step 4 (finish): rest 10 minutes — skipping this step sends juices to the cutting board, not the meat. Step 5 (plate): carve and arrange. Each step's output is the input to the next; resting produces the juicy chicken that plating requires.

## Failure Modes
- Reversing steps (adding salt before tasting, plating before resting)
- Skipping steps that create invisible dependencies (rest time produces the juiciness plating relies on)
- Unrecoverable steps — overcooked pasta can't be un-overcooked; the pipeline terminates here
- Treating the recipe as a suggestion rather than a sequence with real dependencies

## Composes With
- **pipe** — recipe is the cooking-domain instantiation of pipe
- **timeout** — oven timer is a hard deadline on the cook step
- **guard** — temperature checks validate each step's output before proceeding
- **try-catch** — if a step fails, attempt recovery before abandoning the pipeline

## Antidote
**mise-en-place** — if the full recipe pipeline overwhelms, decompose it into parallel prep tasks first before attempting sequential execution.
