# Transcender — Reasoning Pattern

## Pattern
Analyze any knowledge domain from the outside to discover which structures within it are universal patterns found everywhere, and use this to decompose unfamiliar domains into learnable layers automatically.

## Structure
```
Given: [a knowledge domain described by its concepts, relationships, constraints, and examples]
Apply: [identify universal patterns (composition, recursion, emergence), compute complexity, decompose into layers]
Yield: [a structural map of the domain that reveals its deep architecture, regardless of surface content]
```

## When to Use
- When facing a completely unfamiliar domain and you need a systematic way to learn it
- When you suspect a domain's complexity is an artifact of its presentation rather than its true structure
- When you want to know which parts of a domain are atomic (must be learned directly) and which are composed from simpler parts
- When you need to design a curriculum or learning path for a complex domain

## How It Works
1. Describe the domain — name its concepts, how they relate, what constrains them, and give examples
2. Classify each concept's complexity: atomic (irreducible), compound (composed from atomics), or emergent (arising from interactions)
3. Identify universal patterns — composition, recursion, abstraction, emergence — and measure how strongly each appears
4. Decompose the domain into layers where each layer only depends on layers below it
5. Suggest the minimum number of layers needed and assign concepts to their natural layer based on dependency structure

## Example
The domain is "cooking." Concepts: heat, ingredient, knife-cut, sauce, stock, braise, menu-planning, flavor-pairing, mise-en-place. The transcender analyzes: heat and ingredient are atomic (layer 0) — they can't be decomposed further. Knife-cut and sauce are compound (layer 1) — they combine atomics. Braise and stock are higher compounds (layer 2) — they compose from layer-1 concepts. Flavor-pairing and menu-planning are emergent (layer 3) — they arise from understanding the interactions between lower layers, not from any single technique. Universal patterns detected: composition is strong (everything builds from ingredients + technique), hierarchy is strong (clear layering), emergence is moderate (flavor pairing requires intuition beyond rules). Suggested layers: 4. This structural map lets someone learn cooking in the right order — and reveals that "mise en place" is actually a meta-pattern (organizing your atomics before composing) that transcends cooking itself.

## Failure Modes
- Forced universality — declaring that every domain exhibits the same patterns because you're looking for them
- Over-decomposition — splitting concepts so finely that the decomposition obscures rather than clarifies
- Layer rigidity — assuming clean layers when the domain actually has circular dependencies
- Missing emergence — treating emergent phenomena as "just" compositions when they have genuinely novel properties

## Composes With
- **synthesizer**: Feed transcender's structural analysis into cross-domain synthesis
- **philosopher**: Use philosophical questioning to validate the transcender's decomposition
- **genesis**: Apply the transcender's layered structure to spawn new reasoning systems for the domain

## Antidote
**identity** — When transcending a domain's surface to find universal structure leads to over-abstraction, return to the domain on its own terms. Sometimes a sauce is just a sauce, and trying to see it as a "compound composition of atomic primitives" loses what makes it a sauce.
