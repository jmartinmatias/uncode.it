---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: merge
---

# Soup — L4 Cooking Primitive

## Primitive
Ingredients in liquid, served with liquid; the most flexible and forgiving dish pattern in cooking.

## Role
Soup is the universal dish pattern. Every cuisine has multiple soups. The pattern accepts any ingredients, any liquid, any temperature (hot, cold), any consistency (broth to thick cream). It forgives excess because you can always add more liquid. It uses everything because a soup accepts imperfect cuts and near-end ingredients. It is the pattern of resourcefulness and comfort.

## Properties
- **Liquid component** — the defining feature; soup is served in and with its liquid
- **Flexibility** — any protein, any vegetable, any grain, any culture
- **Scalability** — trivially scaled from one portion to industrial quantity
- **Temperature range** — hot (most soups), cold (gazpacho, vichyssoise), room temperature
- **Consistency range** — thin broth (pho, consommé), hearty (minestrone), puréed (bisque), thick (chowder)

## Behavior
```
Given: a liquid base + ingredients with compatible flavor profiles
Apply: cook ingredients in liquid with appropriate technique and time
Yield: a dish with liquid component and solid/dissolved components in balance;
       served in a bowl; the liquid is not incidental — it is integral
```

## Interactions
- **stock** — most soups begin with or include stock as the liquid base
- **mirepoix** — aromatic base for most Western soups
- **braise** — some soups are essentially braises with additional liquid
- **reduce** — thick soups often puréed and reduced for consistency
- **season** — soup seasoning must account for the liquid volume

## Failure Modes
- **Underseasoned liquid** — the liquid is bland; carries everything but contributes nothing
- **No textural contrast** — everything dissolved or soft; soup lacks interest
- **Over-reduction** — too much liquid evaporated; becomes a stew or paste
- **Imbalanced components** — too much liquid relative to solids; watery; or too many solids; dry

## Composes Into
- **pho** — the L5 canonical soup example
- **miso-soup** — the minimal soup
- **ramen** — complex broth + noodle soup system
- **bisque** — shellfish-based puréed cream soup

## uncode.it Analog
**merge** — Soup is the merge pattern: it combines multiple ingredients into a unified dish where the liquid medium integrates all components. Like merge that produces a coherent whole from separate inputs while preserving each contribution, soup's liquid medium carries all ingredient flavors in a unified experience.
