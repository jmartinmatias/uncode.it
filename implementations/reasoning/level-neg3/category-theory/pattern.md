---
reviewed: 2026-03-27
---

# Category Theory — Reasoning Pattern

## Pattern
Reason about structure and composition independently of content — identify what things are by how they relate and compose, not by what they're made of.

## Structure
```
Given: [a collection of objects + relationships between them (morphisms)]
Apply: [reason about composition of relationships, equivalences, and structure-preserving transformations]
Yield: [structural insights that apply universally — independent of the specific objects involved]
```

## When to Use
- When you want to understand the deep structure of a system, not just its surface behavior
- When the same pattern appears in multiple domains and you want to capture it once
- When you need to prove that a transformation preserves important properties (functors)
- When reasoning about how systems can be translated between domains while preserving structure

## How It Works
1. Identify the objects: the things in your domain (types, systems, concepts — their internal details are irrelevant)
2. Identify the morphisms: the relationships or transformations between objects — what can be mapped to what
3. Check composition: for every pair of composable morphisms `f: A → B` and `g: B → C`, confirm `g ∘ f: A → C` is well-defined and associative
4. Verify identity: confirm every object has an identity morphism that composes neutrally with all other morphisms
5. When two domains have the same structure, define a functor: a mapping that preserves objects, morphisms, and composition across the boundary
6. Use natural transformations to compare functors — proving that two translation strategies are equivalent in structure

## Core Concepts
- **Object**: A thing in the domain. Not defined by its internal structure — only by its relationships to other objects.
- **Morphism (arrow)**: A relationship or transformation between two objects. `f: A → B` means "there is a way to go from A to B."
- **Composition**: If `f: A → B` and `g: B → C`, then `g ∘ f: A → C`. Composition must be associative: `h ∘ (g ∘ f) = (h ∘ g) ∘ f`.
- **Identity morphism**: For every object A, there is a morphism `id_A: A → A` that composes neutrally. `f ∘ id_A = f` and `id_B ∘ f = f`.
- **Functor**: A structure-preserving map between categories. If categories A and B have the same shape of relationships, a functor translates between them while preserving composition.
- **Natural transformation**: A morphism between functors — a way to translate between two different ways of mapping between categories.

## Example
A software architecture has: data models, transformations between them (serializers, validators, converters), and compositions of transformations (pipelines). This is a category: objects are data types, morphisms are transformations, composition is function composition. A functor maps this to another category: the async version of the same architecture, where each transformation becomes a promise-returning transformation. The functor preserves the shape — if `serialize ∘ validate` works, then `async_serialize ∘ async_validate` works the same way, in the async category. Category theory reveals that the async and sync versions are structurally identical, just in different categories.

## Failure Modes
- Object fixation: spending time on what objects are internally rather than how they relate — the whole point of category theory is to ignore internal structure
- Missing identity: defining a category without identity morphisms makes composition ill-defined
- Non-associativity: a "composition" that isn't associative is not a category — it's something else
- Over-abstraction: using category theory to describe a system simple enough to understand directly

## Composes With
- **lambda-calculus**: The category of types and functions (where objects are types and morphisms are functions) gives lambda calculus its categorical semantics
- **set-theory**: Sets and total functions form a category (Set) — category theory generalizes beyond this specific case
- **compose**: The compose primitive implements categorical composition for functions
- **identity**: The identity function is the identity morphism in the category of functions

## Spec Reference
Spec file: `specs/level-neg3/category-theory/LAWS.md`

The spec (`LAWS.md`) defines formal categorical laws verified against L0 (`identity`, `compose`) and L1 (`map`, `pipe`). This pattern expresses those laws behaviorally:

| Spec Law | Pattern Expression |
|---|---|
| Left identity (`compose(identity, f) ≡ f`) | Covered under "Identity morphism" in Core Concepts |
| Right identity (`compose(f, identity) ≡ f`) | Covered under "Identity morphism" in Core Concepts |
| Associativity (`compose(f, compose(g, h)) ≡ ...`) | Listed in Core Concepts under "Composition" |
| Functor — preserves identity (`map(identity) ≡ identity`) | Covered under "Functor" in Core Concepts |
| Functor — preserves composition (`map(compose(f,g)) ≡ compose(map(f), map(g))`) | Covered under "Functor" in Core Concepts |
| Pipe ≡ reversed compose (`pipe(f,g)(x) ≡ compose(g,f)(x)`) | Not explicitly called out in the pattern |
| Endofunctor (map stays in same category, preserves size/order) | Not covered in the pattern |

**Gaps:**
- The spec's "Pipe ≡ Reversed Compose" law is not surfaced anywhere in the pattern — this is the most practically useful law for code-level reasoning.
- Endofunctor semantics (map stays within the same category, preserves cardinality) are omitted from the pattern.
- The spec is verified against specific L0/L1 primitives; the pattern's "Composes With" section names them but doesn't make the law-to-primitive binding traceable.
- No failure mode covers the case where a claimed "functor" does not actually preserve composition — a common error when wiring async/sync pipelines.

## Antidote
**set-theory** — When category theory's level of abstraction obscures rather than clarifies, return to set theory's concrete membership and containment model, which is easier to reason about for specific, bounded problems.
