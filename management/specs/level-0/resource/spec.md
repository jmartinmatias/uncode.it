---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: pair
---

# Resource — L0 Management Primitive

## Primitive
What is available to do work: people, money, time, attention, and tools — always a type and a quantity.

## Role
Resources are what management allocates. Every management decision is ultimately a resource decision — what will we spend on this, who will work on it, when will it get attention. The fundamental scarcity of resources is what makes management necessary at all: if everything were unlimited, there would be no need to prioritize, delegate, or make trade-offs. Resource literacy — knowing exactly what you have, what things cost, and what is irreplaceable — is a core management competence.

## Properties
- **Typed** — every resource has a type (people, money, time, attention, tooling); types are not interchangeable
- **Quantified** — resources have finite amounts; what is not quantified will be assumed unlimited and overdrawn
- **Depletable** — use reduces availability; attention and people are especially fragile under overload
- **Opportunity-costed** — allocating a resource to one use precludes others; the cost is what was not done
- **Non-uniform** — resource quality varies; a senior engineer and a junior engineer are both "people" but not equivalent

## Behavior
```
Given: a set of work to be done and a bounded pool of resources
Apply: explicit allocation of resource types and quantities to specific work
Yield: work proceeds with known constraints; trade-offs are visible; overcommitment is detectable in advance
```

## Interactions
- **constraint** — constraints are often resource constraints; what limits is frequently what is scarce
- **priority** — prioritization is the operation of allocating scarce resources to highest-value work
- **plan** — a plan without resource allocation is a wish list
- **outcome** — outcomes must be achievable within the available resources; an outcome that requires impossible resources is a bad outcome definition

## Failure Modes
- **Hidden resource costs** — allocation happens without accounting for all types; especially attention and context-switching
- **Resource overcommitment** — more work scheduled than resources can execute; everything slips
- **Resource homogenization** — treating all instances of a type as equivalent (all engineers are interchangeable)
- **Ignoring non-money resources** — money is visible and trackable; time and attention are consumed invisibly until crisis

## Composes Into
- **plan** — sequencing of work against allocated resources
- **prioritize** — the operation that decides which work gets scarce resources
- **planning-system** — org-wide resource allocation machinery

## uncode.it Analog
**pair** — Resources are always a pair: a type and a quantity. Just as a pair in computation bundles two things together — and operating on a pair means operating on both elements — managing a resource means tracking both its kind and its amount. Confusing types (spending time when you mean to spend money) or ignoring quantity (treating attention as unlimited) produces predictable failure.
