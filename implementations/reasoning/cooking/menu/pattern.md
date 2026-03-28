---
reviewed: 2026-03-28
---

# Menu — Reasoning Pattern

## Pattern
Menu composition is `compose` — combine multiple recipes (functions) so their outputs feed a coherent dining experience. Dishes must balance each other across flavor, texture, richness, and timing.

## Structure
```
Given: occasion + constraints (dietary, budget, season, skill, time) + target experience
Apply: compose(starter, main, side, dessert); check no duplication of profile or texture; verify narrative arc
Yield: balanced menu with no redundancy, logical progression, feasible execution
      OR the constraint that makes coherent composition impossible
```

## When to Use
- When planning a dinner party, holiday meal, or tasting menu
- When a single dish decision affects what else can be served
- When balancing dietary restrictions across multiple guests with multiple courses
- When designing a restaurant menu or catering spread

## How It Works
1. Define the occasion and constraints — these are the non-negotiables that guard the design space
2. Choose the anchor dish (usually the main) first
3. Build outward: select each additional course to contrast the anchor, not mirror it
4. Check each pair for flavor profile duplication, texture repetition, and richness stacking
5. Verify the meal has a narrative arc: a progression from lighter to richer, or a building intensity
6. Check that the cook can execute all dishes simultaneously within their bandwidth

## Example
Anchor: braised short rib (rich, umami-heavy, soft texture). Starter: burrata with roasted peppers (lighter, acid-forward, creamy but fresh — contrasts richness without competing). Side: crispy roasted potatoes (textural contrast to the soft braise). Dessert: lemon tart (bright, acidic, light — cleanses the palate after the richness). The meal arcs from fresh → rich → bright. Every dish was chosen to balance the previous, not replicate it.

## Failure Modes
- All dishes competing at the same intensity — three rich, heavy courses exhaust the palate
- Ignoring the cook's bandwidth — four dishes that all need last-minute attention cannot all be executed well alone
- Seasonal incoherence — strawberry dessert in winter after a winter-spiced main breaks the experience
- No textural contrast across the meal — soft, soft, soft, soft has no engagement variation

## Composes With
- **compose** — menu is the cooking-domain instantiation of compose: combining recipes into a coherent whole
- **timing** — menu structure determines the timing plan for execution
- **flavor-profile** — each dish's profile is checked against the others for balance and contrast

## Antidote
**recipe** — if menu composition fails due to constraints or complexity, simplify to a single perfectly executed dish; one great dish beats a poorly coordinated four-course.
