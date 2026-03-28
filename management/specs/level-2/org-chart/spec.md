---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: dependency_graph
---

# Org Chart — L2 Management Primitive

## Primitive
The formal topology of authority, reporting relationships, and responsibility that maps who is accountable to whom across the organization.

## Role
The org chart is the organization's formal dependency graph — it describes which units report to which managers, the shape of authority hierarchy, and the nominal topology of information flow. It does not describe how work actually flows (which is often very different), what the informal authority structure looks like, or who the real decision-makers are. But it is the formal structure against which people navigate decisions, escalations, and accountability. When org chart and informal reality diverge significantly, management dysfunction follows.

## Properties
- **Formal** — represents the official authority and reporting structure, not the informal reality
- **Hierarchical** — nodes have parents; the graph is typically a tree or near-tree
- **Role-based** — nodes represent roles, not individuals; individuals occupy roles (people leave; roles persist)
- **Static-between-reorganizations** — should not change frequently; org changes are disruptive
- **Context-limiting** — shows authority topology, not collaboration topology; complemented by other structures

## Behavior
```
Given: an organization with multiple people, teams, and functions
Apply: explicit mapping of reporting relationships, authority scope, and accountability hierarchy
Yield: people can navigate decisions, escalations, and accountability without constant negotiation; authority is legible
```

## Interactions
- **authority** — org chart is the formal map of authority scope at each level
- **decision-matrix** — org chart shows who reports to whom; decision matrix shows who decides what
- **role-definition** — role definitions fill the content of each node in the org chart
- **org-design** — the process of deliberately changing the org chart in response to strategic needs

## Failure Modes
- **Chart-reality divergence** — formal org chart and actual operating structure are different; people navigate by informal map
- **Reorganization overuse** — org chart changed too frequently; teams cannot build stable relationships or identity
- **Single-path thinking** — org chart mistaken for the only legitimate coordination structure; cross-functional work suffers
- **Vanity structure** — org designed to reward people rather than to enable work; form follows politics not function

## Composes Into
- **org-design** (implicit) — deliberate management of the org chart's shape
- **planning-system** — org structure determines how planning is coordinated across teams
- **performance-management-system** — reporting structure determines who evaluates whom

## uncode.it Analog
**dependency graph** — The org chart is a dependency graph: it shows which nodes depend on which other nodes for authority, resources, and accountability. Just as a dependency graph in software describes which modules depend on which other modules, the org chart describes which roles depend on which other roles for direction and accountability. Cycles in a dependency graph (two nodes that mutually depend on each other) create deadlocks — and they do in org charts too.
