---
reviewed: 2026-03-28
---

# Technique — Reasoning Pattern

## Pattern
Technique is `apply` — take a framework (cooking method) and apply it to a specific situation (ingredients + context). Each technique has a behavioral contract: it specifies heat level, medium, time, motion, and target endpoint.

## Structure
```
Given: ingredients + desired transformation (texture, flavor, structure) + available equipment
Apply: apply(technique, to=ingredients); technique contract specifies heat, medium, time, motion, endpoint
Yield: transformed ingredient with specified properties — or Err("technique prerequisites not met")
```

## When to Use
- When choosing between cooking methods for a specific ingredient
- When an ingredient isn't transforming as expected (is the technique right for this ingredient?)
- When adapting a recipe to different equipment (no cast iron → no sear → alternative technique needed)
- When troubleshooting texture failures (mushy vegetables, tough meat, gummy pasta)

## How It Works
1. Define the desired transformation: tender, crispy, caramelized, emulsified, set, etc.
2. Select the technique whose contract matches the desired transformation
3. Verify prerequisites: correct pan, correct heat level, correct fat or liquid, correct ingredient state
4. Execute the technique, using sensory cues (color, smell, sound, feel) as endpoint indicators — not time alone
5. If prerequisites aren't met, return Err — applying the wrong technique or to the wrong setup produces the wrong result

## Example
Goal: caramelized onions with deep sweetness and jammy texture. Technique: low-and-slow sauté. Contract: medium-low heat, fat medium, constant gentle motion, target = deep brown color and collapsed texture, time = 45 minutes minimum. A common mistake is applying high heat to "speed it up" — this burns rather than caramelizes. The technique's contract requires patience; violating it produces a different (wrong) result.

## Failure Modes
- Applying technique without verifying prerequisites — braising tough cuts yields tender; braising tender cuts yields mushy
- Using time as a proxy for doneness instead of sensory cues — the same technique takes different times on different stoves
- Wrong equipment for the technique — non-stick pan prevents Maillard reaction; no Maillard = no sear
- Applying the same technique to fundamentally different ingredients without checking the contract applies

## Composes With
- **apply** — technique is the cooking-domain instantiation of apply: framework applied to a specific situation
- **guard** — verify prerequisites (equipment, heat, ingredient state) before applying the technique
- **result** — technique either fulfills its contract or fails with a specific reason

## Antidote
**substitute** — if a technique fails due to missing equipment, substitute a different technique that achieves the same transformation with available tools.
