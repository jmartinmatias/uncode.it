---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: interface
---

# Menu Design — L6 Mixology System

## Primitive
Cocktail list organized by spirit, style, or occasion; guides guests and communicates bar identity.

## Role
The menu is the bar's communication interface. It tells the guest what the bar cares about, what it is capable of, what season it is in, and what kind of experience it is offering before a single cocktail is made. A menu organized by spirit type says "we're here to help you explore spirits." A menu organized by occasion says "we're here for your experience." A menu with one page says "we do a few things excellently." A menu with twenty pages says "we do many things and you can't rely on any of them." Menu design is cocktail program design made visible.

## Properties
- **Organization** — by spirit (gin, rum, whisky), by style (refreshing, spirit-forward, adventurous), by occasion, or by season
- **Length** — fewer items = higher quality per item; more items = more choice but more complexity for operations
- **Narrative** — each cocktail's name and brief description communicates the experience before ordering
- **Seasonal rotation** — seasonal menus signal freshness and creativity; builds repeat visit incentive
- **Balance** — diverse flavor profiles, accessible and adventurous options, non-alcoholic options

## Behavior
```
Given: a bar program with a defined identity, spec system, and batch capabilities
Apply: select cocktails that represent the bar's identity; organize accessibly;
       write descriptions that communicate without jargon; test for operational feasibility
Yield: menu that is both a guide and a statement; guests can orient quickly;
       bartenders can execute every item; the bar's identity is communicated at a glance
```

## Interactions
- **spec-system** — each menu item is backed by a documented spec
- **batch-program** — high-volume menu items are identified for batching
- **hospitality** — menu design is hospitality design; it should reduce friction for guests
- **costing-system** — every menu item must be costed; menu design and financial viability are inseparable

## Failure Modes
- **Too long** — guests overwhelmed; decision paralysis; operations strained by too many SKUs
- **No non-alcoholic options** — exclusionary; misses the growing NA market
- **Untestable items** — menu cocktails that are too complex for consistent execution at volume
- **No rotation** — static menus signal a bar that isn't paying attention

## Composes Into
- **inventory-system** — menu determines what inventory must be maintained
- **batch-program** — menu identifies batch candidates
- **hospitality** — the menu as the first hospitality touchpoint

## uncode.it Analog
**interface** — Menu design is the interface definition: it specifies what the bar offers to the outside world — the public API of the bar program. Just as an interface defines the contract between a module and its consumers without revealing implementation details, the menu defines what guests can order without exposing the spec system, batch program, or operational complexity behind each item. The interface should be clear, navigable, and accurately represent what the implementation can deliver.
