---
reviewed: 2026-03-28
---

# Substitute — Reasoning Pattern

## Pattern
Substitution is `fallback` — try the primary ingredient; if unavailable, try the first alternative; if unavailable, try the next; fail gracefully if none work and the dish's intent cannot be preserved.

## Structure
```
Given: recipe + missing ingredient + available pantry
Apply: fallback(primary, [alt1, alt2, ...], each_checked_against=flavor_role_in_dish)
Yield: modified recipe with substitute + note on how it changes the dish
      OR Err("no adequate substitute — dish intent lost")
```

## When to Use
- When a key ingredient is unavailable at the store or time of cooking
- When adapting a recipe for dietary restrictions
- When cooking with what's already in the pantry
- When building a substitute chain before starting (so mid-cook discovery doesn't block the pipeline)

## How It Works
1. Identify the ingredient's role in the dish: fat, acid, sweetness, umami, texture, structure
2. Define the fallback chain ordered by how well each substitute fulfills that role
3. Check each candidate against the pantry
4. Select the first available candidate that preserves the dish's core intent
5. Note how the chosen substitute shifts the dish and whether other quantities need adjustment
6. If no candidate preserves the core intent, return Err — substitution failed

## Example
A vinaigrette calls for sherry vinegar but you have none. Identify the role: acid + mild sweetness. Fallback chain: sherry vinegar → red wine vinegar → apple cider vinegar → lemon juice. Red wine vinegar is available — it's sharper, less sweet, but preserves the acid role. Use slightly less and add a small pinch of sugar to compensate for lost sweetness. Dish intent preserved, with a note.

## Failure Modes
- Substituting without understanding the ingredient's role — butter adds both fat AND flavor; replacing with oil loses the flavor; replacing with applesauce loses both
- Assuming all substitutes are equivalent — they're not, and the substitution note matters
- Not adjusting other quantities after substituting (a substitute with higher water content changes texture)
- Skipping the failure case — some dishes have no adequate substitute and should not be attempted

## Composes With
- **fallback** — substitute is the cooking-domain instantiation of fallback
- **result** — return Ok(modified_recipe) or Err("no substitute preserves dish intent")
- **flavor-profile** — understand what the ingredient contributes before choosing a substitute

## Antidote
**technique** — sometimes changing the cooking technique removes the need for the ingredient entirely, rather than searching for a substitute.
