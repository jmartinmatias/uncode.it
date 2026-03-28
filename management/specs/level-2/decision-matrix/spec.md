---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: guard
---

# Decision Matrix — L2 Management Primitive

## Primitive
An explicit mapping of who decides what, at what level, under what conditions — making the authority topology of decision-making visible and navigable.

## Role
The decision matrix answers the question that causes the most organizational friction: who decides this? When decision authority is implicit, organizations waste enormous energy on political negotiation over every non-routine decision. When it is explicit, people can act with confidence, escalate appropriately, and spend their energy on the quality of decisions rather than the ownership of them. The decision matrix is the governance layer that makes authority operational rather than theoretical.

## Properties
- **Explicit** — written down and shared; not just in the manager's head
- **Complete** — covers the decision types that actually arise, not just the obvious ones
- **Levels-aware** — different decisions are appropriate at different organizational levels; the matrix reflects this
- **Escalation-integrated** — defines both who decides and what happens when the defined decision-maker cannot be reached
- **Maintained** — updated when roles, scope, or organizational structure changes

## Behavior
```
Given: an organization with multiple decision types and multiple potential decision-makers
Apply: explicit mapping of each decision type to the role and level that owns it, with escalation paths for exceptions
Yield: decisions are made at the right level, at appropriate speed; political negotiation over ownership is reduced
```

## Interactions
- **authority** — the decision matrix makes authority operational by specifying it for each decision type
- **escalation-path** — the matrix defines who decides; the escalation path defines what happens when they can't
- **org-chart** — org chart shows reporting relationships; decision matrix shows decision-making relationships
- **matrix-management** — in matrix structures the decision matrix is especially important; dual reporting creates authority ambiguity

## Failure Modes
- **Matrix-as-fiction** — matrix exists but actual decisions happen differently; gaps between formal and informal authority
- **Incomplete coverage** — important decision types missing; the ones that are not covered create the most conflict
- **Over-specification** — every micro-decision formally assigned; excessive overhead; people stop using it
- **Stale matrix** — org changes but matrix is not updated; people operate on outdated authority maps

## Composes Into
- **org-chart** — org chart and decision matrix together describe the full governance structure
- **planning-system** — planning requires clear decision rights to function; the matrix enables planning to proceed
- **matrix-management** — the pattern where dual reporting lines make an explicit decision matrix essential

## uncode.it Analog
**guard + select topology** — A decision matrix is a guard combined with a routing topology: it tests what type of decision is being made (guard) and routes it to the appropriate decision-maker (select). The topology is the graph of which decision types map to which roles. When the guard cannot route (ambiguous decision type or unavailable decision-maker), the escalation path handles the exception.
