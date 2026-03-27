---
reviewed: 2026-03-28
---

# Level -3 Reasoning Map

Maps each spec primitive to its reasoning pattern and proof files across all implementation languages.

Level -3 contains the mathematical foundations that all higher-level primitives depend on.
These primitives have no code implementations — they are expressed as reasoning patterns and verified
as algebraic proofs.

---

## boolean-algebra

| Artifact | Path |
|---|---|
| Spec (laws) | `specs/level-neg3/boolean-algebra/LAWS.md` |
| Reasoning pattern | `implementations/reasoning/level-neg3/boolean-algebra/pattern.md` |
| Python proof | `implementations/reasoning/level-neg3/boolean_algebra_proof.py` |
| Go proof test | `implementations/reasoning/level-neg3/boolean_algebra_proof_test.go` |
| TypeScript proof | `implementations/reasoning/level-neg3/boolean-algebra.proof.ts` |

**Spec primitives covered:** `not`, `and`, `or` (L0)

**Laws mapped to pattern sections:**
- Identity, Annihilation, Idempotence, Complement, Double Negation → Core Operations + Laws
- Commutativity, Associativity, Distributivity, Absorption → gap (not in pattern)
- De Morgan's → Laws (Useful for Simplification)

---

## category-theory

| Artifact | Path |
|---|---|
| Spec (laws) | `specs/level-neg3/category-theory/LAWS.md` |
| Reasoning pattern | `implementations/reasoning/level-neg3/category-theory/pattern.md` |
| Python proof | `implementations/reasoning/level-neg3/category_theory_proof.py` |
| Go proof test | `implementations/reasoning/level-neg3/category_theory_proof_test.go` |
| TypeScript proof | `implementations/reasoning/level-neg3/category-theory.proof.ts` |

**Spec primitives covered:** `identity`, `compose` (L0); `map`, `pipe` (L1)

**Laws mapped to pattern sections:**
- Identity morphisms (left + right) → Core Concepts: Identity morphism
- Associativity → Core Concepts: Composition
- Functor laws (identity + composition preservation) → Core Concepts: Functor
- Pipe ≡ reversed compose → gap (not in pattern)
- Endofunctor semantics → gap (not in pattern)

---

## lambda-calculus

| Artifact | Path |
|---|---|
| Spec (laws) | `specs/level-neg3/lambda-calculus/LAWS.md` |
| Reasoning pattern | `implementations/reasoning/level-neg3/lambda-calculus/pattern.md` |
| Python proof | `implementations/reasoning/level-neg3/lambda_calculus_proof.py` |
| Go proof test | `implementations/reasoning/level-neg3/lambda_calculus_proof_test.go` |
| TypeScript proof | `implementations/reasoning/level-neg3/lambda-calculus.proof.ts` |

**Spec primitives covered:** `apply`, `compose`, `curry`, `partial`, `identity` (L0)

**Laws mapped to pattern sections:**
- Alpha equivalence → Core Operations: Alpha equivalence
- Beta reduction → Core Operations: Beta reduction
- Curry-Howard correspondence → Core Operations: Currying
- Composition associativity → Composes With: compose
- Eta conversion → gap (not in pattern)
- Church-Rosser / confluence → gap (only implied via failure mode)
- Fixed point principle → gap (not in pattern)

---

## set-theory

| Artifact | Path |
|---|---|
| Spec (laws) | `specs/level-neg3/set-theory/LAWS.md` |
| Reasoning pattern | `implementations/reasoning/level-neg3/set-theory/pattern.md` |
| Python proof | `implementations/reasoning/level-neg3/set_theory_proof.py` |
| Go proof test | `implementations/reasoning/level-neg3/set_theory_proof_test.go` |
| TypeScript proof | `implementations/reasoning/level-neg3/set-theory.proof.ts` |

**Spec primitives covered:** `filter`, `map`, `reduce`, `merge` (L1)

**Laws mapped to pattern sections:**
- Filter as complement → Core Operations: Complement + Difference
- Filter identity (universal / empty set) → Core Operations: implicit
- Merge as union → Core Operations: Union
- Filter-as-intersection law → gap (not in pattern)
- Filter idempotence → gap (not in pattern)
- Map cardinality + identity + composition laws → gap (not in pattern)
- Reduce base case (empty set) → gap (not in pattern)
- Merge identity + cardinality → gap (not in pattern)

---

## Cross-Primitive Relationships

| From | To | Relationship |
|---|---|---|
| boolean-algebra | set-theory | Set operations (∪, ∩, complement) are the concrete realization of boolean (OR, AND, NOT) |
| boolean-algebra | lambda-calculus | Boolean expressions are lambda terms; predicates are lambdas returning bool |
| category-theory | lambda-calculus | The category of types+functions gives lambda calculus its categorical semantics |
| category-theory | set-theory | Sets + total functions form the category **Set**; category theory generalizes beyond it |
| lambda-calculus | set-theory | Set comprehension `{x | P(x)}` is a lambda predicate applied to membership |

---

## Gap Summary

The following spec laws have no corresponding coverage in any pattern:

| Primitive | Missing Laws |
|---|---|
| boolean-algebra | Commutativity, Associativity, Distributivity, Absorption |
| category-theory | Pipe ≡ reversed compose, Endofunctor semantics |
| lambda-calculus | Eta conversion, Church-Rosser confluence, Fixed point principle |
| set-theory | Filter-as-intersection, Filter idempotence, Map laws (cardinality/identity/composition), Reduce empty base case, Merge identity + cardinality |
