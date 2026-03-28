# uncooking.it — Universal Cooking Primitive Library

uncooking.it is a universal library of cooking primitives. Just as uncode.it maps universal computational operations, uncooking.it maps universal culinary operations — the atomic concepts, techniques, and patterns from which all cooking knowledge is assembled.

This is not a recipe book. It is a knowledge system.

## What uncooking.it is

Every dish ever cooked is a composition of a small set of universal primitives. Bread and ramen and hollandaise and mole — different ingredients, different histories, different cultures — but the same underlying operations: heat applied over time, fat carrying flavor, acid balancing richness, structure emerging from chemistry.

uncooking.it names and specifies those primitives precisely. Each one has a definition, properties, failure modes, and a set of things it composes into. Together, 91 primitives at 10 levels describe the complete space of culinary reasoning.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. Nothing in cooking exists without these. |
| L1 | Operations | 14 | What you DO to ingredients. Direct physical actions. |
| L2 | Structures | 10 | Things that emerge from operations. Properties the ingredients alone don't have. |
| L3 | Techniques | 12 | Systematic methods that predictably transform ingredients. Each has a contract. |
| L4 | Dish Patterns | 10 | Recognizable structural templates that work across many cuisines. |
| L5 | Complete Dishes | 8 | Named, fully specified dishes. Canonical implementations of patterns. |
| L6 | Meal Systems | 7 | How dishes coordinate into a meal. Multi-agent cooking problems. |
| L7 | Cuisine Identities | 7 | Coherent culinary worldviews. Each a consistent system of principles. |
| L8 | Evolution Patterns | 6 | How cuisines change, adapt, and innovate over time. |
| L9 | Philosophies | 5 | The meta-level. Why cooking exists and what it means. |

**Total: 91 primitives.**

## Relationship to uncode.it

uncode.it and uncooking.it are **analogous in structure but independent in content**. They share an architecture — levels, specs, cross-references — but operate on different ontological domains. One maps computation; the other maps cooking.

The analogy is genuine, not superficial. Both domains involve:
- Atoms that are irreducible (ingredient / identity)
- Transformations that compose (technique / function application)
- Emergent structures that have properties their parts lack (emulsion / pair)
- Failure modes that are terminal (burnt sugar / result Err)
- Philosophies that ask why any of it matters

Every cooking primitive carries an `uncode_analog` field pointing to its closest uncode.it counterpart. This cross-reference is not decoration — it is the intellectual core of the project. It reveals that culinary and computational reasoning are two instantiations of the same underlying logic.

## The cross-reference system

Each spec contains:

```
## uncode.it Analog
**{primitive name}** — {explanation of the structural parallel}
```

Some analogies are direct (heat → apply; time → defer; loss → result Err). Others are more revealing: salt as `tap` (reveals what's already there without adding foreign flavor), fat as `constant` (always present, always contributing without dominating), acid as `not` (inverts richness, creates contrast).

## How to use this library

**Load a level:** Start at L0 for foundational understanding. Start at L3 for technique reference. Start at L7 for cuisine identity.

**Invoke a primitive:** Each spec defines exact inputs, transformations, and outputs in a `Behavior` block. Use this to reason about what a primitive does in a specific context.

**Compose up:** Every spec lists what it composes into. Follow the chain from atom to philosophy to understand how simple operations become cultural meaning.

**Cross-reference:** Use the uncode.it analog to import a familiar computational concept into culinary reasoning — or to discover what a culinary primitive reveals about its computational counterpart.

## The fundamental claim

All cooking is composition of universal primitives. The Maillard reaction is `change` applied when `temperature` crosses a threshold. A sauce is `reduce` applied to `stock`. A cuisine identity is a consistent configuration of L0–L6 primitives maintained over time. A cooking philosophy is the claim that this composition is worth doing at all, and why.

The primitives do not explain what makes food delicious. They explain the structure within which deliciousness is possible.
