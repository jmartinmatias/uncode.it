---
reviewed: 2026-03-27
---

# Boolean Algebra — Reasoning Pattern

## Pattern
Reduce any claim to true or false, then combine claims using AND, OR, and NOT to derive logical conclusions from premises.

## Structure
```
Given: [one or more claims, each evaluable as true or false]
Apply: [combine with AND (both must hold), OR (at least one must hold), NOT (invert)]
Yield: [a derived claim that is true or false based on the logical combination of its parts]
```

## When to Use
- When a decision has binary conditions that must all be satisfied (AND gate)
- When multiple paths lead to the same outcome and any one is sufficient (OR gate)
- When you need to reason about what must NOT be true (NOT gate)
- As the foundation for guard conditions, validation logic, and any reasoning that involves conditions

## How It Works
1. Identify each discrete claim in the problem and assign it a truth value (true or false)
2. Determine how the claims combine: must all hold (AND), must at least one hold (OR), must one be absent (NOT)
3. Build the composite expression using the appropriate connectives
4. Evaluate: propagate truth values through the expression using the operation rules
5. Where the composite is false, De Morgan's laws reveal the equivalent failure conditions in a more readable form
6. Simplify using algebraic laws (idempotence, double negation, distribution) to reduce complexity before acting

## Core Operations
- **AND (∧)**: Both A and B must be true. One false makes the whole false. Used for required conditions.
- **OR (∨)**: At least one of A or B must be true. One true makes the whole true. Used for alternatives.
- **NOT (¬)**: Inverts the truth value. True becomes false; false becomes true. Used for exclusions and negations.
- **XOR (⊕)**: Exactly one of A or B, not both. Used for mutually exclusive choices.
- **Implication (A → B)**: If A is true, then B must be true. False only when A is true and B is false.

## Laws (Useful for Simplification)
- **De Morgan's**: ¬(A ∧ B) = ¬A ∨ ¬B — "not (both A and B)" = "not A, or not B"
- **De Morgan's**: ¬(A ∨ B) = ¬A ∧ ¬B — "not (A or B)" = "not A, and not B"
- **Double negation**: ¬¬A = A
- **Idempotence**: A ∧ A = A, A ∨ A = A

## Example
Evaluating whether to deploy a software release. Condition: (tests pass) AND (review approved) AND NOT (active incident). If tests fail: false. If no review: false. If active incident: false (because NOT active incident is false). All three must hold. De Morgan's reveals the failure modes: "do not deploy when tests fail OR review not approved OR active incident." Equivalent formulation, sometimes clearer for communicating what blocks a deployment.

## Failure Modes
- Treating claims as boolean when they are actually gradients (use a scoring model instead)
- Missing conditions in an AND chain — a forgotten required condition makes the gate leaky
- OR gates that should be XOR — when alternatives are mutually exclusive, OR allows impossible combinations
- Negation creep — deeply nested NOTs make logic hard to read; apply De Morgan's to simplify

## Composes With
- **set-theory**: Boolean operations are the abstract form; set operations (∩, ∪, complement) are the concrete form over collections
- **guard**: Guard implements an AND gate — all conditions must pass for the operation to proceed
- **filter**: Filter applies a boolean test to each element in a collection
- **and / or / not**: The L0 primitives are direct implementations of boolean algebra's core operations

## Spec Reference
Spec file: `specs/level-neg3/boolean-algebra/LAWS.md`

The spec (`LAWS.md`) defines the formal algebraic laws that this pattern expresses behaviorally:

| Spec Law | Pattern Expression |
|---|---|
| Identity (`and(a, true) ≡ a`, `or(a, false) ≡ a`) | Covered in Core Operations; identity elements are implicit in AND/OR behavior |
| Annihilation (`and(a, false) ≡ false`, `or(a, true) ≡ true`) | Covered in Core Operations (short-circuit behavior) |
| Idempotence | Listed under Laws (Useful for Simplification) |
| Complement (`and(a, not(a)) ≡ false`) | Covered under NOT and De Morgan's |
| Double Negation (`not(not(a)) ≡ a`) | Listed under Laws |
| Commutativity | Implicit in AND/OR descriptions; not explicitly called out |
| Associativity | Not explicitly called out in the pattern |
| Distributivity | Not explicitly called out in the pattern |
| De Morgan's Laws | Listed under Laws |
| Absorption (`and(a, or(a, b)) ≡ a`) | Not covered in the pattern |

**Gaps:**
- The spec defines 5 groups of laws (Identity, Annihilation, Idempotence, Complement, Commutativity, Associativity, Distributivity, De Morgan's, Absorption) but the pattern only surfaces De Morgan's, Double Negation, and Idempotence as named laws.
- Absorption law is not mentioned in the pattern at all.
- Commutativity, Associativity, and Distributivity are missing from the pattern's Laws section — these are the laws most useful for algebraic simplification in reasoning tasks.
- The spec is verified against Level 0 primitives (`not`, `and`, `or`); the pattern's "Composes With" section references these but does not make the L0 binding explicit.

## Antidote
**result** — When boolean true/false isn't sufficient and you need to know *why* something is false, upgrade to Result, which carries the reason for failure alongside the verdict.
