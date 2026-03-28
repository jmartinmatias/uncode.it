# unbrew.it — Universal Brewing Primitive Library

unbrew.it is a universal library of brewing primitives. Where uncooking.it maps heat-driven culinary transformation and unmix.it maps liquid combination, unbrew.it maps biological transformation — the ancient craft of converting sugars into fermented beverages through living organisms and patient time.

This is not a recipe book. It is a knowledge system.

## What unbrew.it is

Every beer ever brewed — from a Sumerian barley beer 5,000 years ago to a biotransformation NEIPA dry-hopped with Citra and Mosaic at 19°C — is a composition of a small set of universal primitives. Water, malt, hops, yeast. Mill, mash, lauter, boil, ferment, condition, package. Balance, attenuation, terroir, patience.

unbrew.it names and specifies those primitives precisely. Each one has a definition, properties, failure modes, and a set of things it composes into. Together, 85 primitives at 10 levels describe the complete space of brewing reasoning from atom to philosophy.

## The fundamental difference from cooking

Brewing is not cooking. The primary tool in cooking is heat — a physical agent the cook controls, applies, and removes. The primary tool in brewing is biology — living yeast and bacteria that the brewer influences but cannot fully command. The brewer sets conditions: temperature, nutrients, sanitation, timing. Then the organisms do the work. This is why patience is not a virtue in brewing — it is a technique. You cannot hurry fermentation any more than you can hurry a seed into a tree. Time is an ingredient.

This also means brewing is distinguished from mixology (combining existing liquids) and from cooking (heat-driven transformation). Brewing is biological transformation: yeast and bacteria converting sugars into alcohol, CO2, and flavor compounds over time. Time and biology are the primary tools.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. Water, malt, hops, yeast, and the forces that shape them. |
| L1 | Operations | 13 | What you DO in brewing. The physical and biological actions in sequence. |
| L2 | Structures | 10 | Things that emerge from operations. Wort, recipe, IBU, attenuation. |
| L3 | Techniques | 10 | Systematic methods with defined contracts and characteristic results. |
| L4 | Brewing Patterns | 8 | Recurring design problems and their systematic solutions. |
| L5 | Beer/Beverage Families | 7 | The fundamental categories of fermented beverage. |
| L6 | Brewery Systems | 7 | Integrated systems that coordinate multiple operations. |
| L7 | Style/Tradition Frameworks | 7 | Coherent brewing worldviews. Each a consistent system of values and constraints. |
| L8 | Evolution Patterns | 6 | How brewing practices change, innovate, and rediscover themselves over time. |
| L9 | Philosophies | 5 | The meta-level. Why brewing exists and what it means. |

**Total: 85 primitives.**

## All composition is primitive composition

Fermentation is `loop` (yeast cycles until sugars exhausted). Dry-hopping is `tap` on the aroma channel. Lautering is `filter`. A recipe is `pipe` from grain to glass. Oxygen is `result` — `Ok` at pitch, `Err` during conditioning. IBU is `compare` with OG. The glass as intention is `result` as philosophy: the test is always whether what ends up in someone's hand is `Ok`.

Every brewing decision traces to a primitive. The brewer who understands this has a framework for reasoning about any brewing problem, diagnosing any failure, and designing any beer.

## Relationship to uncode.it

uncode.it and unbrew.it are analogous in structure but independent in content. They share an architecture — levels, specs, cross-references — but operate on different ontological domains. One maps computation; the other maps brewing.

The analogy is genuine, not superficial. Both domains involve:
- Atoms that are irreducible (water / nothing; yeast / apply)
- Transformations that compose (fermentation / function application)
- Emergent structures that have properties their parts lack (wort / state)
- Failure modes that are terminal (contamination / result Err)
- Philosophies that ask why any of it matters

Every brewing primitive carries an `uncode_analog` field pointing to its closest uncode.it counterpart. This cross-reference is the intellectual core: it reveals that brewing and computational reasoning are two instantiations of the same underlying logic.

## The cross-reference system

Each spec contains:

```
## uncode.it Analog
**{primitive name}** — {explanation of the structural parallel}
```

Some analogies are direct (ferment → loop; time → defer; lauter → filter). Others are more revealing: oxygen as `result` (the same substance is Ok or Err depending entirely on when it appears); yeast as `apply` (the universal transformation function); IBU as `compare` (meaningless without the malt OG to compare against).

## How to use this library

**Load a level:** Start at L0 for foundational understanding. Start at L3 for technique reference. Start at L7 for tradition and philosophy.

**Invoke a primitive:** Each spec defines exact inputs, transformations, and outputs in a `Behavior` block. Use this to reason about what a primitive does in a specific brewing context.

**Compose up:** Every spec lists what it composes into. Follow the chain from atom to philosophy to understand how water and malt become gueuze.

**Diagnose:** Every spec lists failure modes. Match a problem to a primitive; find the level at which the failure occurred.

**Cross-reference:** Use the uncode.it analog to import a familiar computational concept into brewing reasoning — or to discover what a brewing primitive reveals about its computational counterpart.

## The fundamental claim

All brewing is composition of universal primitives. A lager is the composition of water + malt + hops + lager yeast, processed through mill + mash + boil + ferment + condition at cold temperature. A gueuze is spontaneous-fermented wort aged in barrels for years, blended across vintages, bottled conditioned. Both are compositions of the same primitives at different settings.

The primitives do not explain what makes beer delicious. They explain the structure within which deliciousness is possible — and within which the brewer can reason, diagnose, design, and improve.

And yeast has the final word.
