---
reviewed: 2026-03-27
---

# Set Theory — Reasoning Pattern

## Pattern
Organize any domain into collections of distinct elements, then reason about membership, overlap, and containment between those collections.

## Structure
```
Given: [a domain of elements + classification criteria]
Apply: [group elements into sets by shared properties; reason about their relationships]
Yield: [membership decisions, overlaps (intersection), unions, and exclusions (difference)]
```

## When to Use
- When you need to classify: "does this belong to this group?"
- When you need to find what two groups have in common (intersection)
- When you need to combine two groups into one (union)
- When you need to isolate what's unique to one group vs another (difference)
- As the foundation for any reasoning that involves categories, collections, or classification

## Core Operations
- **Membership (∈)**: Is this element in this set? The most primitive question in classification.
- **Subset (⊆)**: Does every element of A also belong to B? Used to establish hierarchy and containment.
- **Union (A ∪ B)**: Everything that belongs to A, or B, or both. Used for combining categories.
- **Intersection (A ∩ B)**: Everything that belongs to both A and B. Used to find common ground.
- **Difference (A \ B)**: Everything in A that is not in B. Used to isolate what makes one category distinct.
- **Complement (Aᶜ)**: Everything that is NOT in A, relative to the universe of discourse.

## Example
A product team evaluates feature requests. Universe: all submitted requests. Set A: requests from enterprise customers. Set B: requests related to reporting. A ∩ B: enterprise reporting requests — the highest-priority intersection. A \ B: enterprise requests unrelated to reporting — second tier. Bᶜ ∩ enterprise: nothing new (same as A \ B). The set-theoretic analysis reveals priority tiers without subjective ranking.

## Failure Modes
- Undefined universe: reasoning about sets without establishing what the domain contains leads to paradoxes
- Fuzzy membership: treating set membership as a spectrum when the primitive requires a binary answer (use a different model for graded membership)
- Empty set blindness: the empty set is valid — "no elements match" is a legitimate result, not a failure
- Conflating union with synthesis: A ∪ B just combines elements; it does not create new meaning from the combination (that's join)

## Composes With
- **boolean-algebra**: Set operations (union, intersection, complement) are the concrete realization of boolean operations (OR, AND, NOT)
- **filter**: Filter applies set membership to a collection — it keeps elements that belong to a defined set
- **identity**: The identity element for union is the empty set (∅); for intersection, it's the universal set
- **lambda-calculus**: Set comprehension (defining sets by a property) is a lambda applied to a membership test

## Antidote
**category-theory** — When set theory's flat membership model can't capture the structure of relationships between elements, category theory adds morphisms and composition to express how things relate, not just what they are.
