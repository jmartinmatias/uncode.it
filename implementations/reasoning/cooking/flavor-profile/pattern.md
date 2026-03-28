---
reviewed: 2026-03-28
---

# Flavor-Profile — Reasoning Pattern

## Pattern
Flavor profiling is `reduce` — fold the ingredient list into a coherent flavor description. Understanding what a dish will taste like before you cook it, by accumulating each ingredient's contribution into a complete flavor narrative.

## Structure
```
Given: ingredient list + cooking techniques
Apply: reduce(ingredients, fn=extract_flavor_contribution, init=blank_profile)
Yield: flavor profile (dominant notes, supporting notes, gaps, potential conflicts)
```

## When to Use
- Before cooking an unfamiliar recipe to anticipate the result
- When deciding whether a substitution is valid (does the substitute fill the same role?)
- When troubleshooting a dish that isn't working — find the gap in the profile
- When creating a new dish — profile the combination before committing to cook it

## How It Works
1. For each ingredient, extract its primary flavor contribution: sweet, salt, acid, fat, bitter, umami, heat, aromatic
2. Weight contributions by quantity — a pinch of spice contributes less than a cup of cream
3. Apply technique transformations: roasting adds Maillard depth and sweetness; reducing concentrates; acid added early mellows, acid added late is bright
4. Accumulate into a profile: identify dominant notes, supporting notes, and aromatics
5. Identify gaps (no acid → dish will be flat), conflicts (too many competing aromatics), or imbalance (all richness, no brightness)

## Example
Beef stew ingredient list: beef (umami, fat), onion + carrot + celery (sweet, aromatic), tomato paste (umami, acid, sweet), red wine (acid, tannin, fruit), beef stock (umami), thyme + bay (aromatic). Reduce: dominant notes are umami and richness; supporting notes are sweetness and aromatics; acid from wine will mellow with long cooking. Gap identified: no brightness at finish — profile needs an acid hit at the end (vinegar splash or fresh herb). Profile informs the recipe before cooking begins.

## Failure Modes
- Treating all ingredients as equivalent contributions regardless of quantity
- Ignoring how technique transforms flavor (raw garlic ≠ roasted garlic — same ingredient, different profile contribution)
- Missing gaps — a profile with no acid will produce a flat dish even if everything else is right
- Missing conflicts — competing strong aromatics (star anise + tarragon + rosemary) produce muddy results

## Composes With
- **reduce** — flavor-profile is the cooking-domain instantiation of reduce over an ingredient list
- **map** — each ingredient is first mapped to its flavor contribution before reduction
- **substitute** — flavor-profile drives which substitutes are valid (must fill the same role)

## Antidote
**season** — when profiling reveals an imbalance, season corrects it at cook time through iterative adjustment.
