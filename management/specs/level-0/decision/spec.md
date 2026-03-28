---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: select
---

# Decision — L0 Management Primitive

## Primitive
A choice among options with commitment to action; a decision closes possibilities and opens others.

## Role
Decisions are the atomic unit of management action. Every other management operation either produces decisions, enables decisions, or implements decisions. Direction requires the decision to go this way and not others. Delegation requires the decision to give this person this authority. Development requires decisions about what to prioritize for this person. The quality of an organization's decisions — their speed, their accuracy, and their commitment — is a primary determinant of organizational performance.

## Properties
- **Irreversible by degree** — decisions vary in reversibility; good decision process accounts for reversibility before committing
- **Option-closing** — to decide is to not-decide all other options; commitment means accepting foreclosed paths
- **Authority-requiring** — only the person with authority to make a decision can make it binding
- **Information-dependent** — decision quality is bounded by the quality of information it was based on
- **Timeliness** — a good decision made late may be worse than an acceptable decision made on time

## Behavior
```
Given: a situation with multiple possible paths and a person with authority to choose
Apply: evaluation of options against desired outcomes and available information; commitment to one path
Yield: forward motion; clarity for people who need to act; closure of the question
```

## Interactions
- **authority** — authority determines who can make which decisions binding
- **information** — information is the input to decision; better information enables better decisions
- **outcome** — decisions should be evaluated against their effect on desired outcomes
- **decision-matrix** — the structure that makes decision authority legible across the organization

## Failure Modes
- **Decision avoidance** — refusing to commit; gathering more information past the point of diminishing returns
- **Decision by committee** — diffusing accountability until nobody owns the choice
- **Reversibility confusion** — treating reversible decisions with the same overhead as irreversible ones; slows everything
- **Commitment failure** — decision is made but not actually committed to; people relitigate it continuously

## Composes Into
- **decide** — the operation of executing the decision primitive in a specific situation
- **decision-matrix** — the structure that maps decision rights across an organization
- **planning-system** — planning produces a cascade of decisions about what to do and when

## uncode.it Analog
**select** — Decision is the select primitive: it evaluates a set of options and returns one. Just as select in computation takes a condition and branches to exactly one path, a management decision takes a situation and commits to exactly one course of action. The quality of the select is determined by how well it evaluates conditions — and whether it commits cleanly rather than running both branches simultaneously.
