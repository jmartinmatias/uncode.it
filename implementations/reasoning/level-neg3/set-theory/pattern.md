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

## How It Works
1. Define the sets: give each group a name and a membership criterion
2. Ask the membership question (∈) for any element whose classification is in doubt
3. Derive relationships: is one set contained in another (⊆)? Are they equal?
4. Combine or separate sets using union (∪), intersection (∩), difference (\), or complement
5. Use the derived set as input to the next reasoning step — sets compose naturally
6. Verify using set laws (De Morgan's, distributivity) to confirm the derivation holds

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

## Spec Reference
Spec file: `specs/level-neg3/set-theory/LAWS.md`

The spec (`LAWS.md`) defines formal set-theoretic laws verified against L1 primitives (`filter`, `map`, `reduce`, `merge`). This pattern expresses those laws behaviorally:

| Spec Law | Pattern Expression |
|---|---|
| Filter as intersection (`filter(A, and(p,q)) ≡ filter(filter(A,p),q)`) | Covered implicitly via Intersection in Core Operations; not stated as a filter law |
| Filter as union via merge | Not covered in the pattern |
| Filter as complement (`filter(A, not(p)) ≡ A \ filter(A,p)`) | Covered via Difference and Complement in Core Operations |
| Filter identity (`filter(A, ()=>true) ≡ A`) | Not explicitly called out in the pattern |
| Filter idempotence (`filter(filter(A,p),p) ≡ filter(A,p)`) | Not covered in the pattern |
| Map — cardinality preservation (`|map(f,A)| = |A|`) | Not covered in the pattern |
| Map — identity law (`map(identity,A) ≡ A`) | Not covered in the pattern |
| Map — composition law (`map(compose(f,g),A) ≡ map(g,map(f,A))`) | Not covered in the pattern |
| Reduce — empty set base case (`reduce(f,init,∅) ≡ init`) | Not covered in the pattern |
| Merge — cardinality (`|merge(A,B)| = |A|+|B|`) | Not covered in the pattern |
| Merge — identity (`merge(A,∅) ≡ A`) | Not covered in the pattern |

**Gaps:**
- The spec is entirely grounded in L1 primitive behavior (`filter`, `map`, `reduce`, `merge`), but the pattern's Core Operations only describe abstract set operations (∈, ⊆, ∪, ∩, \, complement) — the primitive-level laws are almost entirely absent.
- Filter idempotence, filter-as-intersection, and map/reduce laws are significant omissions: these are the laws that make set-theory reasoning composable with actual code.
- The pattern's "Composes With" references `filter` but does not state any of the formal filter laws from the spec.
- Merge's identity and cardinality laws are not reflected anywhere in the pattern.

## Antidote
**category-theory** — When set theory's flat membership model can't capture the structure of relationships between elements, category theory adds morphisms and composition to express how things relate, not just what they are.
