---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: memoize
---

# Pantry-System — L6 Cooking Primitive

## Primitive
Inventory management + restocking logic + waste minimization; the system that converts cooking from event-driven to continuous.

## Role
The pantry system makes cooking sustainable and spontaneous. A well-maintained pantry means a cook can always make something good without a specific shopping trip. It provides the infrastructure for weeknight improvisation. A poorly managed pantry means waste (expired ingredients), surprise shortfalls, and expensive last-minute substitutions.

## Properties
- **Inventory awareness** — knowing what is on hand; quantities; states of freshness
- **Rotation** — FIFO (first in, first out); older items used before newer
- **Core vs. variable** — core pantry (oils, acids, salt, spices, dried pasta, grains) always maintained; variable pantry changes with season and plan
- **Threshold stocking** — restock before running out, not after
- **Waste tracking** — noticing what expires unused; adjusting quantities accordingly

## Behavior
```
Given: cooking needs over time; available storage; a restocking practice
Apply: maintain stock of core ingredients at usable levels; rotate; track usage
Yield: a kitchen state where any planned or impromptu meal is feasible;
       no emergency shopping trips; no waste from expiration
```

## Interactions
- **mise-en-place-system** — mise en place relies on pantry contents being available
- **scaling-system** — pantry must scale with cooking volume
- **dietary-adaptation** — pantry must support dietary requirements of the household
- **waste** — the cost of poor pantry management; avoided by active tracking
- **season** — pantry contents change with seasonal availability and meal patterns

## Failure Modes
- **Pantry blindness** — not knowing what's there; buying duplicates; missing expiries
- **Hoarding without rotation** — back of pantry graveyard; items expire, never used
- **No threshold** — running out of core items without warning; cooking disrupted
- **Wrong scale** — pantry stocked for 4 people when 2 people cook; half of everything expires

## Composes Into
- **sustainable home cooking** — the pantry system is what makes weeknight cooking possible
- **restaurant larder system** — the professional equivalent; systematized at scale
- **fermentation pantry** — miso, vinegars, fermented sauces; all pantry items requiring rotation

## uncode.it Analog
**memoize** — The pantry system is the memoize primitive: it caches the results of shopping and preparation (stocked ingredients) so that each meal doesn't require a trip to acquire everything from scratch. Like memoize that makes previously computed results available immediately, the pantry makes previously acquired ingredients available without repeated acquisition.
