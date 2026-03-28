# unmix.it — Universal Mixology Primitive Library

unmix.it is a universal library of mixology primitives. Just as uncode.it maps computational operations and uncooking.it maps culinary operations, unmix.it maps the atomic units of combining liquids into intentional drinks — from the ratio of a daiquiri to the philosophy of hospitality.

This is not a cocktail recipe book. It is a knowledge system.

## What unmix.it is

Every cocktail ever made is a composition of a small set of universal primitives. A sour is `ratio(spirit:acid:sweet, 2:¾:¾)`. A Martini is `filter(stir(spirit, vermouth), ice)`. A Negroni is `merge(equal(spirit, sweet-vermouth, bitter))`. Garnish is `tap` on the aromatic channel.

unmix.it names and specifies those primitives precisely. Each one has a definition, properties, failure modes, and a set of things it composes into. Together, 85 primitives at 10 levels describe the complete space of mixological reasoning.

## What makes mixology different

Mixology differs from cooking in one irreversible way: you cannot fix a bad cocktail after it's served. A chef can taste mid-cook and adjust. A bartender has seconds. The cocktail is shaken, strained, and in the guest's hand. There is no retry.

This is why mise en place, precise technique, and specification systems are not optional in the bar — they are the profession. The inability to iterate in real-time means the work must be right before service begins. Every cocktail is a commitment made before it is made.

A second difference: mixology's primary transformation is cold combination, not heat-driven change. Where cooking uses heat as the universal transformer, mixology uses dilution, balance, and technique to combine ingredients that retain their fundamental character. The spirit in a Martini is still gin; the gin in a braise has transformed into something else. Mixology respects its ingredients in a specific way: it combines them, not transforms them.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. Everything in the glass is made of these. |
| L1 | Operations | 13 | What you DO to ingredients. Direct physical and technical actions. |
| L2 | Structures | 10 | Things that emerge from combining atoms through operations. |
| L3 | Techniques | 10 | Systematic methods that predictably transform and combine. Each has a contract. |
| L4 | Cocktail Patterns | 8 | Recognizable structural templates that work across spirits and occasions. |
| L5 | Classic Families | 7 | Named, canonical cocktail families. Tested by generations of consumption. |
| L6 | Bar Systems | 7 | How cocktails are produced at scale. Multi-component operational problems. |
| L7 | Flavor/Style Frameworks | 7 | Coherent cocktail worldviews. Each a consistent system of principles. |
| L8 | Evolution Patterns | 6 | How cocktail culture changes, adapts, and innovates. |
| L9 | Philosophies | 5 | The meta-level. Why mixology exists and what it means. |

**Total: 85 primitives.**

## Relationship to uncode.it

uncode.it and unmix.it are analogous in structure but independent in content. They share an architecture — levels, specs, cross-references — but operate on different ontological domains. One maps computation; the other maps the craft of combining spirits and flavors.

The analogy is genuine, not superficial. Both domains involve:
- Atoms that are irreducible (spirit / identity; ice / timeout)
- Operations that combine and transform (shake / apply; strain / filter)
- Emergent structures with properties their parts lack (sour / triple; foam / foam)
- Failure modes that are terminal (stale citrus / result Err; over-dilution / wrong output type)
- Philosophies that ask why any of it matters

Every mixology primitive carries an `uncode_analog` field pointing to its closest uncode.it counterpart. This cross-reference is not decoration — it reveals that mixological and computational reasoning are two instantiations of the same underlying logic.

## The cross-reference system

Each spec contains:

```
## uncode.it Analog
**{primitive name}** — {explanation of the structural parallel}
```

Some analogies are direct (shake → apply; strain → filter; infuse → retry). Others are more revealing: ice as `timeout` (controls the rate of transformation over time), bitter as `tap` (fires a signal that reveals and connects without dominating), ratio as `constant` (the invariant that all other decisions reference), and the drink-is-the-memory as `emitter` (a signal that continues to run in the drinker's experience long after the drink is gone).

## How to use this library

**Load a level:** Start at L0 for foundational understanding. Start at L4 for recipe design. Start at L9 for philosophy and meaning.

**Invoke a primitive:** Each spec defines exact inputs, transformations, and outputs in a `Behavior` block. Use this to reason about what a primitive does in a specific cocktail context.

**Compose up:** Every spec lists what it composes into. Follow the chain from atom to philosophy to understand how water + sugar + acid + spirit becomes hospitality and memory.

**Cross-reference:** Use the uncode.it analog to import a familiar computational concept into mixological reasoning — or to discover what a mixological primitive reveals about its computational counterpart.

## The fundamental claim

All mixology is composition of universal primitives. The daiquiri is `ratio(spirit:acid:sweet, 2:¾:¾)` applied to rum + lime + simple syrup, executed with `shake` and `strain`. A Martini is `stir(gin, dry_vermouth)` then `filter(ice)` then `tap(lemon_peel)`. A punch is `batch(spirit + oleo_saccharum + acid + water + spice)` served over block ice.

The primitives do not explain what makes a cocktail delicious. They explain the structure within which deliciousness is possible. A bartender who understands the primitives can reason about any cocktail — diagnose any imbalance, adapt any recipe, create within any constraint — because they understand not just what the recipe says but why it works.

The daiquiri works because it is a perfect instantiation of the sour structure. The Negroni works because it is a perfect equal-weight triple. The Old Fashioned works because it is the identity function applied to whisky, returning the spirit more perfectly expressed. When you see the structure, you understand the drink.
