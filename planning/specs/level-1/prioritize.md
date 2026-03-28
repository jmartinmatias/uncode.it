---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: compare + select
---

# Prioritize — L1 Planning Primitive

## Primitive
Rank goals and actions by importance when resources cannot cover everything; the operation that converts a list of wants into an ordered list of commitments.

## Role
Prioritize is the operation that applies the priority atom to a set of items and produces a ranked ordering. It is the most politically difficult planning operation because it makes trade-offs explicit. Every prioritization decision says: "we are choosing this, therefore we are not choosing that." Organizations that cannot prioritize execute everything at low quality, miss deadlines on everything, and have no clear direction. Prioritization is the planning operation that most directly reflects strategic intent.

## Properties
- **Completeness** — every item in the set must receive a priority; partial prioritization leaves tie-breaking implicit and therefore arbitrary
- **Criteria clarity** — prioritization must be done against explicit criteria; without stated criteria, it is political maneuvering disguised as planning
- **Relative ordering** — prioritization produces an ordering, not absolute values; rank 1 vs rank 2 matters, not the absolute score
- **Stability** — priorities should not change without a reason; frequent reprioritization creates chaos and signals decision-making dysfunction
- **Enforceability** — prioritization that is stated but not enforced through resource allocation is theater

## Behavior
```
Given: a set of goals or actions with limited resources to pursue all of them
Apply: rank ordering by value × urgency × strategic alignment, with explicit trade-off acknowledgment
Yield: an ordered list where resources are allocated top-down until capacity is exhausted
```

## Interactions
- **priority** — Prioritize operationalizes the priority atom; priority is the atom, Prioritize is the operation
- **backlog** — the output of Prioritize is an ordered backlog
- **resource** — Prioritize determines the order in which resources are allocated
- **defer** — lower-priority items are deferred when capacity is insufficient; Prioritize determines what gets deferred
- **cancel** — items below the resource capacity line are eventually cancelled; Prioritize determines which

## Failure Modes
- **Priority inflation** — everything prioritized as P1; the operation has not actually been performed
- **Value-free prioritization** — prioritizing by vocal stakeholders rather than actual value
- **Urgency-importance confusion** — prioritizing urgent but unimportant work over important but non-urgent work; the Eisenhower failure
- **Priority theater** — stated priorities that differ from resource allocation; revealed priorities are what actually matters
- **One-time prioritization** — prioritizing once and never updating; context changes but priorities don't

## Composes Into
- **backlog** — the priority-ordered queue of future work is the direct product of Prioritize
- **portfolio-planning** — Prioritize applied at the portfolio level across multiple projects
- **OKRs** — key results that are prioritized are the ones that determine what gets worked on
- **adaptive-planning** — requires frequent re-prioritization as conditions change

## uncode.it Analog
**compare + select** — Prioritize is `compare` followed by `select`: compare items by value, then select the highest-ranked ones up to capacity. Just as `sort(list, comparator)` followed by `take(n)` selects the top n items by the comparison function, Prioritize applies an explicit criterion to rank all items and selects which receive resources. The comparator — the criteria used — is the strategic theory of the organization made explicit.
